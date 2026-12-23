"""Kleinere Befunde des Reviews (2.268.0): je Befund ein Fall, der mit der früheren Fassung scheiterte."""

from __future__ import annotations

import asyncio
import gzip
import re
import time
from datetime import datetime, timedelta
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed, async_mock_service

from custom_components.device_panel import activity, ai_assessment, backup, battery_library, charge, devicelog, devices, favicon, labels, panel_files, push_icon, quiet, recipient_groups, storage_util, summary, system_stats
from custom_components.device_panel.const import (
    CONF_BATTERY_FIELDS, CONF_ROUTINES_PAUSE, CONF_ROUTINES_PAUSE_UNTIL, DATA_AVAILABILITY, DATA_BATTERY, DATA_CHARGE, DATA_HEALTHCHECK, DATA_MAGIC, DATA_NEW, DATA_PROTOCOL, DATA_RECIPIENT_GROUPS,
    DATA_ROUTINES, DATA_SUMMARY, DOMAIN, PANEL_STATIC_URL_PATH,
)
from custom_components.device_panel.labels import safe_error
from custom_components.device_panel.update_queue import get_queue

from .test_magic import _rule, _sensor
from .test_magic_actions import _fire_rule, _tap
from .test_outage_notify import _device, _entity, _options, setup  # noqa: F401, F811  (Fixture "setup")
from .test_routines import _raw, _switch, _zurich  # noqa: F401, F811
from .test_update_queue import _plain, _update


def _entry(hass: HomeAssistant) -> Any:
    return hass.config_entries.async_entries(DOMAIN)[0]


def _codes(hass: HomeAssistant) -> list[str]:
    return [e.get("code", "") for e in activity.get(hass).entries]


# --- Geheimnisse und Rechte -------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "secret", "keep"),
    [
        ("HTTPSConnectionPool(host='nas.local', port=5001): Max retries exceeded with url: /webapi/entry.cgi?token=GEHEIM (Caused by X)", "GEHEIM", "nas.local"),
        ("Cannot connect to https://anna:GEHEIM@nas.local:5001/a/GEHEIM?x=1#y ssl:default", "GEHEIM", "https://nas.local:5001"),
        ("404, message='Not Found', url='https://api.example.com/bot123:GEHEIM/send'", "GEHEIM", "api.example.com"),
        ("Dienst nicht gefunden", "GEHEIM", "Dienst nicht gefunden"),
    ],
)
def test_error_texts_carry_no_secrets(text: str, secret: str, keep: str) -> None:
    out = safe_error(ValueError(text))
    assert secret not in out and keep in out


def test_safe_error_is_fast_and_never_empty() -> None:
    begin = time.monotonic()
    safe_error(ValueError("http://" + "a" * 200_000 + " " + "x@" * 100_000))
    assert time.monotonic() - begin < 1
    assert safe_error(TimeoutError()) == "TimeoutError"


async def test_failed_push_is_logged_without_the_token(hass: HomeAssistant, setup) -> None:  # noqa: F811
    from custom_components.device_panel import push

    async def fail(_call: Any) -> None:
        raise OSError("Max retries exceeded with url: /send?token=GEHEIM")

    hass.services.async_register("notify", "nas", fail)
    outcome: dict[str, Any] = {}
    assert await push.async_push(hass, "notify.nas", "Titel", "Text", outcome=outcome) is False
    assert "GEHEIM" not in outcome["err"] and "Max retries" in outcome["err"]


async def test_error_sensor_never_shows_titles(hass: HomeAssistant, setup) -> None:  # noqa: F811
    activity.record(hass, "error", "push", "push_failed", "notify.geheimes_handy", target="notify.geheimes_handy", title="Geheim")
    errors = (await summary.async_summary(hass))["errors"]
    assert errors["count"] == 1 and errors["last_category"] == "push"
    assert "geheim" not in errors["last"] and "push" in errors["last"]


async def test_push_action_expires(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    switched = async_mock_service(hass, "switch", "turn_on")
    off = async_mock_service(hass, "switch", "turn_off")
    _calls, rule, _routine, _dev, _temp = await _fire_rule(hass, freezer)
    magic = hass.data[DATA_MAGIC]
    _tap(hass, rule, 0)
    await hass.async_block_till_done()
    assert len(switched) + len(off) == 1
    # Älter als sieben Tage: nichts mehr
    magic.runtime(rule["id"])["last_fired"] = time.time() - 8 * 86400
    _tap(hass, rule, 0)
    await hass.async_block_till_done()
    assert len(switched) + len(off) == 1 and "magic_action_expired" in _codes(hass)
    # Eine Testmeldung trägt dieselben Knöpfe, sie gelten
    await magic.async_test({k: v for k, v in magic.rules()[0].items() if k != "created"})
    _tap(hass, rule, 0)
    await hass.async_block_till_done()
    assert len(switched) + len(off) == 2


def test_groups_from_a_file_never_contain_each_other() -> None:
    names = ["Eins", "Zwei", "Drei"]
    raw = [{"id": f"{i:016x}", "name": n, "members": ["notify.handy", *(f"notify.{o.lower()}" for o in names if o != n)]} for i, n in enumerate(names)]
    assert [g["members"] for g in recipient_groups.valid_groups(raw)] == [["notify.handy"]] * 3


async def test_favicon_request_without_login_and_without_shared_cookies(hass: HomeAssistant) -> None:
    seen: list[tuple[str, Any]] = []

    def make(_hass: HomeAssistant, **kwargs: Any) -> Any:
        def get(url: str, **_kw: Any) -> Any:
            seen.append((url, kwargs.get("cookie_jar")))
            raise TimeoutError

        return SimpleNamespace(get=get, detach=lambda: None)

    with patch.object(favicon, "async_create_clientsession", make), pytest.raises(favicon.FaviconError):
        await favicon.async_fetch_favicon(hass, "https://anna:geheim@192.168.1.5/")
    assert seen and all("geheim" not in url and type(jar).__name__ == "DummyCookieJar" for url, jar in seen)


async def test_old_icon_names_are_removed(hass: HomeAssistant, tmp_path) -> None:
    (tmp_path / "hue.png").write_bytes(b"x")
    keep = tmp_path / f"hue-{'a' * 24}.png"
    keep.write_bytes(b"x")
    push_icon.remove_plain(tmp_path)
    assert list(tmp_path.iterdir()) == [keep]
    first = await push_icon.async_secret(hass)
    assert first == await push_icon.async_secret(hass) and re.fullmatch(r"[0-9a-f]{64}", first)


# --- Einrichten --------------------------------------------------------------------------


async def test_failed_setup_stops_what_already_runs(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="Device Panel")
    entry.add_to_hass(hass)
    with patch("custom_components.device_panel.StatusWatch.async_start", side_effect=RuntimeError("kaputt")):
        assert not await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR
    for key in (DATA_AVAILABILITY, DATA_CHARGE, DATA_ROUTINES, DATA_MAGIC, DATA_NEW):
        assert key not in hass.data
    # Der nächste Versuch beginnt von vorn und gelingt
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED and DATA_AVAILABILITY in hass.data and DATA_SUMMARY in hass.data


async def test_options_dialog_clears_the_old_end_of_the_pause(hass: HomeAssistant, setup) -> None:  # noqa: F811
    await _options(hass, **{CONF_ROUTINES_PAUSE_UNTIL: int(time.time()) - 5})
    entry = _entry(hass)
    flow = hass.config_entries.options
    result = await flow.async_init(entry.entry_id)
    await flow.async_configure(result["flow_id"], {CONF_ROUTINES_PAUSE: True})
    assert entry.options[CONF_ROUTINES_PAUSE] is True and entry.options[CONF_ROUTINES_PAUSE_UNTIL] == 0
    # Ohne Wechsel bleibt ein geltendes "bis" stehen
    until = int(time.time()) + 3600
    await _options(hass, **{CONF_ROUTINES_PAUSE: True, CONF_ROUTINES_PAUSE_UNTIL: until})
    result = await flow.async_init(entry.entry_id)
    await flow.async_configure(result["flow_id"], {CONF_ROUTINES_PAUSE: True})
    assert entry.options[CONF_ROUTINES_PAUSE_UNTIL] == until


# --- Zeit und Meldungen --------------------------------------------------------------------


async def test_quiet_window_in_the_doubled_hour(hass: HomeAssistant, _zurich) -> None:  # noqa: F811
    """Ende 02:30 in der Nacht auf den 25.10.2026: nur das erste 02:30 zählt."""
    days = [{"on": True, "from": "22:00", "to": "02:30"} for _ in range(7)]
    zone = dt_util.get_default_time_zone()
    first, second = (datetime(2026, 10, 25, 2, 10, tzinfo=zone, fold=f) for f in (0, 1))
    assert quiet.window_end(days, first) is not None
    assert quiet.window_end(days, second) is None


async def test_new_devices_survive_a_restart(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    calls = async_mock_service(hass, "notify", "handy")
    await _options(hass, notify_service="notify.handy", notify_new=True, status_notify=False)
    _entity(hass, _device(hass, "Neuling"), "light", "l", "on")
    await hass.async_block_till_done()
    assert hass.data[DATA_NEW]._pending
    assert await hass.config_entries.async_reload(_entry(hass).entry_id)
    await hass.async_block_till_done()
    freezer.tick(timedelta(hours=2))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert [c for c in calls if "Neuling" in str(c.data)]


async def test_group_reports_that_nobody_was_reached(hass: HomeAssistant, setup) -> None:  # noqa: F811
    groups = hass.data[DATA_RECIPIENT_GROUPS]
    async_mock_service(hass, "notify", "anna")
    await groups.async_add("Familie", ["notify.anna"])
    await hass.services.async_call("notify", "familie", {"message": "x"}, blocking=True)
    hass.services.async_remove("notify", "anna")
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call("notify", "familie", {"message": "x"}, blocking=True)


async def test_group_service_works_after_a_restore_with_another_id(hass: HomeAssistant, setup) -> None:  # noqa: F811
    groups = hass.data[DATA_RECIPIENT_GROUPS]
    calls = async_mock_service(hass, "notify", "anna")
    await groups.async_add("Familie", ["notify.anna"])
    await groups.async_set_items([{"id": "f" * 16, "name": "Familie", "members": ["notify.anna"]}])
    await hass.services.async_call("notify", "familie", {"message": "x"}, blocking=True)
    assert len(calls) == 1


# --- Routinen, Updates, Ladungen --------------------------------------------------------------


async def test_routine_keeps_the_state_of_the_remaining_target(hass: HomeAssistant, setup) -> None:  # noqa: F811
    first, second = _device(hass, "Eins"), _device(hass, "Zwei")
    a, b = _switch(hass, first), _switch(hass, second)
    manager = hass.data[DATA_ROUTINES]
    more = [{"device_id": second.id, "entity_id": b, "action": "off"}]
    saved = await manager.async_save_routine(_raw(first, a, kind="repeat", repeat="daily", time="13:00", delay_s=None, more=more))
    seen: list[list[str]] = []
    real = manager._prune_targets
    with patch.object(manager, "_prune_targets", lambda routine, before=None: (seen.append([t["entity_id"] for t in ([before] if before else []) + (before or routine)["more"]]), real(routine, before))[1]):
        dr.async_get(hass).async_remove_device(first.id)
        await hass.async_block_till_done()
    assert manager.get(saved["id"])["entity_id"] == b and seen == [[a, b]]


async def test_update_queue_stops_with_the_integration(hass: HomeAssistant, setup) -> None:  # noqa: F811
    installs: list[Any] = []
    gate = asyncio.Event()

    async def install(call: Any) -> None:
        installs.append(call)
        await gate.wait()
        raise RuntimeError("abgebrochen")

    hass.services.async_register("update", "install", install)
    one, two = (_update(hass, _device(hass, n), "shelly") for n in ("Eins", "Zwei"))
    queue = get_queue(hass)
    ctx = Context(user_id="abc")
    queue.enqueue([one, two], False, context=ctx)
    await asyncio.sleep(0)
    await asyncio.sleep(0)
    assert len(installs) == 1 and installs[0].context is ctx
    assert await hass.config_entries.async_unload(_entry(hass).entry_id)
    gate.set()
    await hass.async_block_till_done()
    assert len(installs) == 1


async def test_update_installed_elsewhere_counts_as_done(hass: HomeAssistant, setup) -> None:  # noqa: F811
    installs = async_mock_service(hass, "update", "install")
    one = _plain(hass, "hacs", "a_update")
    two = _plain(hass, "hacs", "b_update")
    queue = get_queue(hass)
    queue.enqueue([one, two], False)
    await hass.async_block_till_done()
    assert len(installs) == 1
    waiting = next(i for i in queue.items.values() if i["status"] == "waiting")
    hass.states.async_set(waiting["entity_id"], "off", {"supported_features": 13, "installed_version": "1.1", "latest_version": "1.1"})
    running = next(i for i in queue.items.values() if i["status"] == "running")
    queue._end(running, "done")
    await hass.async_block_till_done()
    assert waiting["status"] == "done" and len(installs) == 1


async def test_charge_history_of_removed_devices_goes_after_a_while(hass: HomeAssistant, setup) -> None:  # noqa: F811
    notifier = hass.data[DATA_CHARGE]
    now = time.time()
    notifier._charges = {"alt": [{"start": 1.0, "end": now - charge.CHARGES_ORPHAN_S - 10}], "neu": [{"start": 1.0, "end": now - 60}], "leer": []}
    await notifier.async_rebuild()
    assert set(notifier._charges) == {"neu"}


# --- Sicherung ---------------------------------------------------------------------------------


def _file(section: str, version: str = "2.268.0", **body: Any) -> dict[str, Any]:
    return {"format": backup.FORMAT, "format_version": backup.FORMAT_VERSION, "integration_version": version, "sections": {section: body}}


async def test_expired_pause_is_not_restored(hass: HomeAssistant, setup) -> None:  # noqa: F811
    lamp = _device(hass, "Lampe")
    _entity(hass, lamp, "light", "l", "on")
    for until, count in ((time.time() - 60, 0), (time.time() + 3600, 1)):
        report = await backup.async_import(hass, _file("devices", settings={lamp.id: {"monitor_pause": {"mode": "date", "until": until}}}), None, dry_run=True)
        rep = report["sections"]["devices"]
        assert rep["changed"] == count
        assert [s["reason"] for s in rep["skipped"]] == ([] if count else ["expired"])


async def test_restore_writes_the_device_file_once(hass: HomeAssistant, setup) -> None:  # noqa: F811
    lamps = [_device(hass, f"Lampe {i}") for i in range(5)]
    with patch.object(devices, "_async_save_devices", AsyncMock()) as single, patch.object(backup, "_async_save_devices", AsyncMock()) as final:
        await backup.async_import(hass, _file("devices", settings={d.id: {"flaky": 4} for d in lamps}, types={d.id: "light" for d in lamps}), None, dry_run=False)
    assert single.await_count == 0 and final.await_count == 1
    assert all(devices.device_settings(hass)["flaky"][d.id] == 4 for d in lamps)


async def test_undo_clears_what_a_user_did_not_have(hass: HomeAssistant, setup) -> None:  # noqa: F811
    from custom_components.device_panel.compat import user_store

    ben = await hass.auth.async_create_user("Ben", group_ids=["system-users"])
    before = await backup.async_export(hass, ["users"])
    assert before["sections"]["users"]["items"][ben.id]["keys"] == {}
    await backup.async_import(hass, _file("users", items={ben.id: {"name": "Ben", "keys": {"device_panel_favorites": {"ids": ["x"]}}}}), None, dry_run=False)
    assert (await user_store(hass, ben.id)).data.get("device_panel_favorites")
    await backup.async_import(hass, before, None, dry_run=False, replace=True)
    assert not (await user_store(hass, ben.id)).data.get("device_panel_favorites")


@pytest.mark.parametrize(("version", "expected"), [("2.265.1", ["area", "battery_type"]), ("2.266.0", ["area"]), ("unlesbar", ["area"]), (None, ["area"])])
async def test_battery_type_in_the_message_after_an_old_backup(hass: HomeAssistant, setup, version: Any, expected: list[str]) -> None:  # noqa: F811
    await backup.async_import(hass, _file("monitor", version, options={CONF_BATTERY_FIELDS: ["area"]}), None, dry_run=False)
    assert _entry(hass).options[CONF_BATTERY_FIELDS] == expected


async def test_preview_names_everything_a_file_does(hass: HomeAssistant, setup) -> None:  # noqa: F811
    first, second = _device(hass, "Eins"), _device(hass, "Zwei")
    a, b = _switch(hass, first), _switch(hass, second)
    temp = _sensor(hass, first, "temp", "14", "temperature", "°C")
    routine = {**_raw(first, a, name="Tür auf", kind="repeat", repeat="daily", time="13:00", delay_s=None, more=[{"device_id": second.id, "entity_id": b, "action": "off"}]), "id": "a1b2c3d4e5f6"}
    rule = {**_rule(first, temp, push_actions=[{"title": "Ja", "kind": "routine", "routine_id": "a1b2c3d4e5f6"}]), "id": "b1b2c3d4e5f6"}
    data = _file("routines", items=[routine])
    data["sections"] |= {
        "magic": {"items": [rule]},
        "monitor": {
            "healthchecks": [{"id": "h1", "name": "Fremd", "url": "https://fremd.example.com/ping/GEHEIM", "interval": 60, "cases": []}],
            "recipient_groups": [{"id": "a" * 16, "name": "Alle", "members": ["notify.anna", "notify.fremd"]}],
        },
    }
    sections = (await backup.async_import(hass, data, None, dry_run=True))["sections"]
    assert not [s for rep in sections.values() for s in rep["skipped"]]
    detail = {name: " ".join(c.get("detail", "") for c in rep["changes"]) for name, rep in sections.items()}
    assert a in detail["routines"] and b in detail["routines"]
    assert "Tür auf" in detail["magic"]
    assert "fremd.example.com" in detail["monitor"] and "GEHEIM" not in detail["monitor"] and "notify.fremd" in detail["monitor"]


# --- Leistung ----------------------------------------------------------------------------------


async def test_the_curve_alone_does_not_make_a_new_state(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    coordinator = hass.data[DATA_SUMMARY]
    pulses = iter([[1, 0], [0, 1], [2, 2]])
    base = await summary.async_summary(hass)

    async def fake(*_a: Any, **_k: Any) -> dict[str, Any]:
        return {**base, "availability": {**base["availability"], "pulse": next(pulses)}}

    coordinator.data = None
    with patch.object(summary, "async_summary", fake):
        await coordinator.async_refresh()
        await coordinator.async_refresh()
        assert coordinator.data["availability"]["pulse"] == [1, 0]
        freezer.tick(summary.PULSE_KEEP_S + 1)
        await coordinator.async_refresh()
        assert coordinator.data["availability"]["pulse"] == [2, 2]


async def test_device_log_is_built_once_for_a_search(hass: HomeAssistant, setup) -> None:  # noqa: F811
    lamp = _device(hass, "Lampe")
    activity.record(hass, "info", "outage", "outage_sent", "Lampe", lamp.id, time="12:00", entities="light.x")
    now = time.time() + 1
    built: list[int] = []
    real = devicelog._build_scope
    with patch.object(devicelog, "_build_scope", lambda *a: (built.append(1), real(*a))[1]):
        for i, text in enumerate(("", "l", "la")):
            devicelog.query(hass, None, since=now - 86400 + i / 10, until=now + i / 10, text=text)
        assert len(built) == 1
        # Ein neuer Eintrag ist sofort da
        activity.record(hass, "info", "outage", "outage_sent", "Lampe", lamp.id, time="12:00", entities="light.x")
        assert devicelog.query(hass, None, since=now - 86400, until=now + 5)["all"] >= 2 and len(built) == 2
    hass.data[devicelog.DATA_SCOPE]["at"] -= devicelog.SCOPE_KEEP_S + 1
    devicelog.forget_old(hass)
    assert devicelog.DATA_SCOPE not in hass.data


async def test_busy_protocol_is_written_in_time(hass: HomeAssistant, setup) -> None:  # noqa: F811
    store = hass.data[DATA_PROTOCOL]
    with patch.object(storage_util.Store, "async_delay_save") as delay:
        for i in range(10):
            store.add("m1", {"at": time.time() + i, "k": "fired"})
        assert len([c for c in delay.call_args_list if c.args[0].__name__ == "_collect"]) == 1


async def test_health_check_calls_are_not_written_each_time(hass: HomeAssistant, setup) -> None:  # noqa: F811
    assert hass.data[DATA_HEALTHCHECK]._saver._delay >= 600


async def test_old_battery_library_is_renewed_in_the_background(hass: HomeAssistant, setup) -> None:  # noqa: F811
    library = battery_library.BatteryLibrary(hass)
    library.count = 5
    library.fetched = time.time() - battery_library.REFRESH_S - 1
    with patch.object(library, "enabled", return_value=True), patch.object(library, "async_refresh", AsyncMock()) as refresh:
        await library.async_ensure_loaded()
        await library._task
        assert refresh.await_count == 1
        library.fetched = time.time()
        await library.async_ensure_loaded()
        assert refresh.await_count == 1


async def test_many_devices_in_one_command(hass: HomeAssistant, setup, hass_ws_client) -> None:  # noqa: F811
    """Einrichtungsassistent: ein Befehl für alle Geräte, zuerst geprüft, einmal geschrieben und einmal nachgeführt."""
    lamps = [_device(hass, f"Lampe {i}") for i in range(3)]
    client = await hass_ws_client(hass)
    watch = hass.data[DATA_BATTERY]
    items = [{"device_id": d.id, "notify": False, "battery": "off"} for d in lamps] + [{"device_id": "weg", "notify": False}]
    with patch.object(devices, "_async_save_devices", AsyncMock()) as single, patch.object(watch, "async_check", AsyncMock()) as check:
        await client.send_json_auto_id({"type": f"{DOMAIN}/set_devices_settings", "items": items})
        answer = await client.receive_json()
    assert answer["success"] and answer["result"] == {"saved": 3}
    assert single.await_count == 0 and check.await_count == 1
    assert devices.device_settings(hass)["notify_off"] >= {d.id for d in lamps}
    # Ein ungültiger Wert: gar nichts gespeichert
    bad = [{"device_id": lamps[0].id, "notify": True}, {"device_id": lamps[1].id, "offline": 60, "notify_delay": 5}]
    await client.send_json_auto_id({"type": f"{DOMAIN}/set_devices_settings", "items": bad})
    assert not (await client.receive_json())["success"]
    assert lamps[0].id in devices.device_settings(hass)["notify_off"]


def test_panel_files_are_served_compressed(tmp_path) -> None:
    source, cache = tmp_path / "panel", tmp_path / "cache"
    source.mkdir()
    (source / "a.js").write_text("console.log(1);" * 200)
    (source / "bild.png").write_bytes(b"png")
    first = panel_files.prepare(source, cache)
    assert first.parent == cache and (first / "a.js").read_bytes() == (source / "a.js").read_bytes()
    assert gzip.decompress((first / "a.js.gz").read_bytes()) == (source / "a.js").read_bytes() and not (first / "bild.png.gz").exists()
    assert panel_files.prepare(source, cache) == first
    # Neue Fassung: eigener Ordner, der alte ist weg (eine alte .gz neben einer neuen Datei kann es nicht geben)
    (source / "a.js").write_text("neu")
    second = panel_files.prepare(source, cache)
    assert second != first and not first.exists() and gzip.decompress((second / "a.js.gz").read_bytes()) == b"neu"
    # Kein Schreibrecht: die Originale
    with patch.object(panel_files.tempfile, "mkdtemp", side_effect=OSError("voll")):
        (source / "a.js").write_text("neuer")
        assert panel_files.prepare(source, cache) == source
    # Entfernt und ohne Neustart wieder eingerichtet: derselbe Ordner, wieder komprimiert
    panel_files.restore(source, cache / "weg")
    assert (cache / "weg" / "a.js").read_text() == "neuer" and (cache / "weg" / "a.js.gz").is_file()


async def test_panel_is_delivered_with_gzip(hass: HomeAssistant, setup, hass_client_no_auth) -> None:  # noqa: F811
    client = await hass_client_no_auth()
    packed = await client.get(f"{PANEL_STATIC_URL_PATH}/strings.js", headers={"Accept-Encoding": "gzip"})
    assert packed.status == 200 and packed.headers["Content-Encoding"] == "gzip" and "javascript" in packed.headers["Content-Type"]
    assert "STRINGS" in await packed.text()
    plain = await client.get(f"{PANEL_STATIC_URL_PATH}/strings.js", headers={"Accept-Encoding": "identity"})
    assert "Content-Encoding" not in plain.headers and "STRINGS" in await plain.text()


def test_long_texts_do_not_block() -> None:
    begin = time.monotonic()
    assert ai_assessment.split_answer("# Titel" + " " * 64_000 + "x\nText")[0] == ""
    assert ai_assessment.split_answer("## **Titel** \nText") == ("Titel", "Text")
    assert labels.strip_address(" " * 16_000 + "x")
    assert labels.strip_address("Küche (AA:BB:CC:00:01:F1)") == "Küche"
    assert time.monotonic() - begin < 1


async def test_sensor_just_enabled_counts_as_loading(hass: HomeAssistant) -> None:
    """Seit HA 2026.11 schreibt Home Assistant beim Einschalten sofort "unavailable" (restored); das ist noch kein Zustand der Integration."""
    hass.states.async_set("sensor.neu", "unavailable", {"restored": True})
    hass.states.async_set("sensor.weg", "unavailable")
    assert system_stats._state(hass, "sensor.neu") is None and system_stats._state(hass, "sensor.weg") is not None
