"""Ausfall bei Stille (2.252.0, Issue #9): Merkliste der letzten Meldungen, vier Ebenen, Ausfall und Rückkehr, Neustart von Home Assistant."""

from __future__ import annotations

import time
from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.device_panel import backup, options_api
from custom_components.device_panel.const import DATA_AVAILABILITY, DATA_OUTAGE, DATA_SILENCE, DOMAIN
from custom_components.device_panel.devices import async_list_devices, async_set_device_settings, device_settings, liveness_report
from custom_components.device_panel.silence import SilenceWatch

from .test_outage_notify import _device, _entity, _options, _tick, setup  # noqa: F401  (Fixture "setup")

ATTRS: dict[str, Any] = {"unit_of_measurement": "°C"}


def _report(hass: HomeAssistant, entity_id: str, value: str = "21") -> None:
    """Derselbe Wert erneut gemeldet: last_changed bleibt, last_reported steigt (wie ein Sensor in einem ruhigen Raum)."""
    hass.states.async_set(entity_id, value, ATTRS)


async def _listed(hass: HomeAssistant, device_id: str) -> dict[str, Any]:
    result = await async_list_devices(hass, hass.data[DATA_AVAILABILITY])
    return next(d for d in result["devices"] if d["id"] == device_id)


async def _ws(client, msg_id: int, **msg: Any) -> dict[str, Any]:
    await client.send_json({"id": msg_id, **msg})
    return await client.receive_json()


async def test_off_by_default_and_last_seen(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    """Ohne Regel (Standard) ändert sich nichts: ein Sensor, der tagelang nichts meldet, bleibt online. Die letzte Meldung wird trotzdem geführt."""
    dev = _device(hass, "Thermometer")
    sensor = _entity(hass, dev, "sensor", "t", "21")
    setup.evaluate()
    first = await _listed(hass, dev.id)
    # Erste Beobachtung: Stand unbekannter Herkunft, darum nur "mindestens"
    assert first["silent_after"] == 0 and first["silent"] is False and first["last_seen"] is not None and first["last_seen_at_least"] is True
    await _tick(hass, setup, freezer, 60 * 24 * 3)
    d = await _listed(hass, dev.id)
    assert d["online"] is True and d["silent"] is False and d["last_seen"] == first["last_seen"]
    # Eine echte Meldung (derselbe Wert): die letzte Meldung rückt nach und ist jetzt sicher
    _report(hass, sensor)
    await _tick(hass, setup, freezer, 1)
    d = await _listed(hass, dev.id)
    assert d["last_seen"] > first["last_seen"] and d["last_seen_at_least"] is False
    # Welche Entität zuletzt gemeldet hat (seit 2.253.0), mit Namen ohne den Gerätenamen davor
    assert d["last_seen_entity"]["entity_id"].startswith("sensor.") and d["last_seen_entity"]["name"] and first["last_seen_entity"] is not None
    # "Nicht verfügbar" ist keine Meldung
    seen = d["last_seen"]
    hass.states.async_set(sensor, "unavailable")
    await _tick(hass, setup, freezer, 1)
    assert (await _listed(hass, dev.id))["last_seen"] == seen


async def test_silent_device_goes_offline_and_comes_back(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    calls = async_mock_service(hass, "notify", "handy")
    alive = _device(hass, "Lebt")
    alive_sensor = _entity(hass, alive, "sensor", "t", "21")
    dead = _device(hass, "Tot")
    dead_sensor = _entity(hass, dead, "sensor", "t", "19")
    await _options(hass, notify_service="notify.handy", notify_outage=True, notify_online=True, silent_after=60)
    setup.evaluate()
    start = time.time()
    # 50 Minuten: das eine Gerät meldet alle 10 Minuten denselben Wert, das andere nie; noch unter der Zeit
    for _ in range(5):
        _report(hass, alive_sensor)
        await _tick(hass, setup, freezer, 10)
    assert (await _listed(hass, dead.id))["online"] is True and calls == []
    for _ in range(2):
        _report(hass, alive_sensor)
        await _tick(hass, setup, freezer, 10)
    d = await _listed(hass, dead.id)
    assert d["online"] is False and d["silent"] is True and d["silent_after"] == 60
    # "Seit" ist die letzte Meldung, nicht der Moment der Erkennung
    assert abs(setup.open_outage(dead.id)[0] - start) < 61
    a = await _listed(hass, alive.id)
    assert a["online"] is True and a["silent"] is False
    assert [c.data["title"] for c in calls] == ["🔴 Offline: Tot"]
    assert "no report since" in calls[0].data["message"]
    assert "(silent)" in liveness_report(hass, dead.id) and "(silent)" not in liveness_report(hass, alive.id)
    # Die Zeit allein beendet den Ausfall nie
    await _tick(hass, setup, freezer, 600)
    tot = lambda: [c.data["title"] for c in calls if "Tot" in c.data["title"]]  # noqa: E731  (das andere Gerät wird in den 10 Stunden ebenfalls still)
    assert (await _listed(hass, dead.id))["online"] is False and tot() == ["🔴 Offline: Tot"]
    # Eine Meldung beendet ihn: Rückkehr zum Zeitpunkt der Meldung, mit der richtigen Dauer (nicht null)
    _report(hass, dead_sensor, "19")
    back_at = time.time()
    await _tick(hass, setup, freezer, 1)
    d = await _listed(hass, dead.id)
    assert d["online"] is True and d["silent"] is False
    events = setup.events(dead.id)
    assert events[-1][1] == 1 and abs(events[-1][0] - back_at) < 1 and events[-1][0] - events[-2][0] > 3600
    # Die Rückkehr wartet bis zu einer Minute auf weitere Geräte derselben Integration (das andere ist noch still)
    await _tick(hass, setup, freezer, 2)
    assert tot() == ["🔴 Offline: Tot", "🟢 Back online: Tot"]
    assert dead.id not in hass.data[DATA_OUTAGE].offline


async def test_unavailable_still_needs_offline_after_and_mixed_entities(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    """Zwei Lebenszeichen: eines still, eines nicht verfügbar. Das Gerät ist erst weg, wenn beide weg sind; für "nicht verfügbar" gilt weiter "Ausgefallen nach"."""
    dev = _device(hass, "Zwei")
    a = _entity(hass, dev, "sensor", "a", "1")
    b = _entity(hass, dev, "sensor", "b", "2")
    await _options(hass, silent_after=30, offline_after=10)
    setup.evaluate()
    # b meldet weiter, a ist still: das Gerät lebt
    for _ in range(5):
        _report(hass, b, "2")
        await _tick(hass, setup, freezer, 10)
    assert (await _listed(hass, dev.id))["online"] is True
    # b wird nicht verfügbar: a ist schon still, für b läuft "Ausgefallen nach" (10 Min.)
    hass.states.async_set(b, "unavailable")
    await _tick(hass, setup, freezer, 5)
    assert (await _listed(hass, dev.id))["online"] is True
    await _tick(hass, setup, freezer, 6)
    d = await _listed(hass, dev.id)
    assert d["online"] is False and d["silent"] is True
    # a meldet wieder: ein Lebenszeichen genügt
    _report(hass, a, "1")
    await _tick(hass, setup, freezer, 1)
    assert (await _listed(hass, dev.id))["online"] is True


async def test_levels_device_integration_global(hass: HomeAssistant, setup, hass_ws_client) -> None:  # noqa: F811
    zig = _device(hass, "Zigbee", domain="zha")
    _entity(hass, zig, "sensor", "t", "1")
    other = _device(hass, "Anderes", domain="shelly")
    _entity(hass, other, "sensor", "t", "1")
    client = await hass_ws_client(hass)
    # Global 120 Min., die Integration zha 12 Stunden
    assert (await _ws(client, 1, type=f"{DOMAIN}/set_options", values={"silent_after": 120, "silent_after_integrations": {"zha": 720}}))["success"]
    z, o = await _listed(hass, zig.id), await _listed(hass, other.id)
    assert z["silent_after"] == 720 and z["silent_default"] == {"minutes": 720, "integration": "zha", "global": 120} and z["silent_setting"] is None
    assert o["silent_after"] == 120 and o["silent_default"] == {"minutes": 120, "integration": None, "global": 120}
    # Die Integration schaltet es für ihre Geräte aus (0), obwohl es global an ist
    assert (await _ws(client, 2, type=f"{DOMAIN}/set_options", values={"silent_after_integrations": {"zha": 0}}))["success"]
    assert (await _listed(hass, zig.id))["silent_after"] == 0
    # Das Gerät geht vor: eigene Zeit, dann aus für dieses Gerät, dann zurück auf die Integration
    assert (await _ws(client, 3, type=f"{DOMAIN}/set_device_settings", device_id=zig.id, silent=30))["success"]
    z = await _listed(hass, zig.id)
    assert z["silent_after"] == 30 and z["silent_setting"] == 30
    assert (await _ws(client, 4, type=f"{DOMAIN}/set_device_settings", device_id=other.id, silent=0))["success"]
    assert (await _listed(hass, other.id))["silent_after"] == 0 and device_settings(hass)["silent"] == {zig.id: 30, other.id: 0}
    overrides = (await _ws(client, 5, type=f"{DOMAIN}/get_options"))["result"]["overrides"]["silent"]
    assert sorted((x["name"], x["value"]) for x in overrides) == [("Anderes", 0), ("Zigbee", 30)]
    assert (await _ws(client, 6, type=f"{DOMAIN}/reset_device_settings", silent=[zig.id]))["result"]["silent"] == 1
    assert (await _ws(client, 7, type=f"{DOMAIN}/set_device_settings", device_id=other.id, silent=None))["success"]
    assert device_settings(hass)["silent"] == {} and (await _listed(hass, zig.id))["silent_after"] == 0
    # Ungültige Werte: unter 10 Minuten, über 12 Monate, keine ganze Zahl
    for bad in (5, 9, 525601, -1, 2.5, "60", True):
        assert not (await _ws(client, 20 + (hash(str(bad)) % 50), type=f"{DOMAIN}/set_options", values={"silent_after": bad}))["success"], bad
    assert not (await _ws(client, 90, type=f"{DOMAIN}/set_options", values={"silent_after_integrations": {"zha": 5}}))["success"]
    assert not (await _ws(client, 91, type=f"{DOMAIN}/set_device_settings", device_id=zig.id, silent=5))["success"]
    assert (await _ws(client, 92, type=f"{DOMAIN}/set_options", values={"silent_after": 525600}))["success"]
    assert (await _ws(client, 93, type=f"{DOMAIN}/get_options"))["result"]["limits"]["silent_after"] == [10, 525600]


def test_several_labels_off_wins_then_longer_time() -> None:
    assert options_api.silent_strictest([("label:a", 60), ("label:b", 0)]) == ("label:b", 0)
    assert options_api.silent_strictest([("label:a", 60), ("label:b", 720)]) == ("label:b", 720)
    opts = {"silent_after": 30, "silent_after_integrations": {"zha": 90}}
    assert options_api.silent_for(opts, "zha") == 90 and options_api.silent_for(opts, "hue") == 30 and options_api.silent_for(opts, "zha", 0) == 0
    # Ungültig gespeichert: aus bzw. keine eigenen Werte
    values = options_api.values_from({"silent_after": 3, "silent_after_integrations": {"zha": "viel"}})
    assert values["silent_after"] == 0 and values["silent_after_integrations"] == {}


async def _restart(hass: HomeAssistant, log, freezer, down_minutes: float) -> SilenceWatch:
    """Neustart von Home Assistant nachstellen: Merkliste schreiben, Stillstand, neu laden; alle Zustände kommen "frisch" zurück und die Anlaufphase beginnt."""
    await hass.data[DATA_SILENCE].async_save()
    freezer.tick(timedelta(minutes=down_minutes))
    for state in hass.states.async_all("sensor"):
        # Die Integration stellt den alten Wert wieder her: last_reported ist "jetzt", obwohl das Gerät nichts gemeldet hat
        hass.states.async_remove(state.entity_id)
        hass.states.async_set(state.entity_id, state.state, dict(state.attributes))
    watch = SilenceWatch(hass)
    await watch.async_load()
    hass.data[DATA_SILENCE] = watch
    log._started = time.time()
    return watch


async def test_silent_outage_survives_a_restart(hass: HomeAssistant, setup, freezer, hass_storage) -> None:  # noqa: F811
    calls = async_mock_service(hass, "notify", "handy")
    dead = _device(hass, "Tot")
    sensor = _entity(hass, dead, "sensor", "t", "19")
    await _options(hass, notify_service="notify.handy", notify_outage=True, notify_online=True, silent_after=60, startup_grace=5)
    setup.evaluate()
    await _tick(hass, setup, freezer, 70)
    assert (await _listed(hass, dead.id))["online"] is False and len(calls) == 1
    seen = (await _listed(hass, dead.id))["last_seen"]
    await _restart(hass, setup, freezer, 30)
    # In der Anlaufphase und danach: weiter ausgefallen, kein "wieder online", keine zweite Ausfall-Meldung; die letzte Meldung bleibt die alte
    for minutes in (1, 3, 3, 30, 600):
        await _tick(hass, setup, freezer, minutes)
        d = await _listed(hass, dead.id)
        assert d["online"] is False and d["silent"] is True and d["last_seen"] == seen, minutes
    assert [c.data["title"] for c in calls] == ["🔴 Offline: Tot"]
    assert not any(e[1] == 1 for e in setup.events(dead.id)[1:])
    # Erst eine echte Meldung nach dem Neustart beendet den Ausfall
    _report(hass, sensor, "19")
    await _tick(hass, setup, freezer, 1)
    assert (await _listed(hass, dead.id))["online"] is True
    assert [c.data["title"] for c in calls] == ["🔴 Offline: Tot", "🟢 Back online: Tot"]


async def test_downtime_of_home_assistant_is_not_silence(hass: HomeAssistant, setup, freezer, hass_storage) -> None:  # noqa: F811
    """Home Assistant war 5 Stunden aus: ein Gerät, das vorher eben noch gemeldet hat, ist danach nicht "still" (es durfte nichts melden)."""
    calls = async_mock_service(hass, "notify", "handy")
    dev = _device(hass, "Thermometer")
    sensor = _entity(hass, dev, "sensor", "t", "21")
    await _options(hass, notify_service="notify.handy", notify_outage=True, silent_after=60, startup_grace=5)
    setup.evaluate()
    _report(hass, sensor)
    await _tick(hass, setup, freezer, 10)
    watch = await _restart(hass, setup, freezer, 300)
    for minutes in (1, 5, 20):
        await _tick(hass, setup, freezer, minutes)
        assert (await _listed(hass, dev.id))["online"] is True, minutes
    assert calls == [] and len(watch._gaps) == 1
    # Ab dem Neustart läuft die Zeit wieder: 10 Min. vorher + 60 Min. Betrieb ohne Meldung
    await _tick(hass, setup, freezer, 40)
    d = await _listed(hass, dev.id)
    assert d["online"] is False and d["silent"] is True
    assert [c.data["title"] for c in calls] == ["🔴 Offline: Thermometer"]


async def test_longer_time_lifts_the_outage_and_rule_off(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    dev = _device(hass, "Thermometer")
    _entity(hass, dev, "sensor", "t", "21")
    await _options(hass, silent_after=60)
    setup.evaluate()
    await _tick(hass, setup, freezer, 90)
    assert (await _listed(hass, dev.id))["online"] is False
    # Längere Zeit gewählt: das Gerät liegt wieder darunter
    await _options(hass, silent_after=600)
    await _tick(hass, setup, freezer, 1)
    assert (await _listed(hass, dev.id))["online"] is True
    await _options(hass, silent_after=60)
    await _tick(hass, setup, freezer, 1)
    assert (await _listed(hass, dev.id))["online"] is False
    # Für das Gerät ausgeschaltet
    await async_set_device_settings(hass, dev.id, silent=0)
    await _tick(hass, setup, freezer, 1)
    assert (await _listed(hass, dev.id))["online"] is True


async def test_backup_roundtrip(hass: HomeAssistant, setup) -> None:  # noqa: F811
    """Sichern, zurücksetzen, wiederherstellen: globale Zeit, Zeit je Integration und Einstellung je Gerät; die Merkliste selbst ist Laufzeit."""
    dev = _device(hass, "Thermometer")
    _entity(hass, dev, "sensor", "t", "21")
    await _options(hass, silent_after=180, silent_after_integrations={"zha": 0, "hue": 1440})
    await async_set_device_settings(hass, dev.id, silent=45)
    assert "silent_after" in backup.section_keys("monitor") and "silent_after_integrations" in backup.section_keys("monitor")
    file = await backup.async_export(hass, ["monitor", "devices"])
    assert "seen" not in str(file) and file["sections"]["monitor"]["options"]["silent_after"] == 180
    await _options(hass, silent_after=0, silent_after_integrations={})
    await async_set_device_settings(hass, dev.id, silent=None)
    report = await backup.async_import(hass, file, None, dry_run=False)
    assert report["totals"]["skipped"] == 0, report
    values = options_api.effective(hass)
    assert values["silent_after"] == 180 and values["silent_after_integrations"] == {"hue": 1440, "zha": 0}
    assert device_settings(hass)["silent"] == {dev.id: 45}
    # Der Standard "aus" (0) liegt unter dem Bereich der Zeit und muss trotzdem wiederherstellbar sein (die meisten Sicherungen enthalten ihn)
    await _options(hass, silent_after=0, silent_after_integrations={})
    off = await backup.async_export(hass, ["monitor"])
    assert off["sections"]["monitor"]["options"]["silent_after"] == 0
    await _options(hass, silent_after=720)
    report = await backup.async_import(hass, off, None, dry_run=False)
    assert report["totals"]["skipped"] == 0, report
    assert options_api.effective(hass)["silent_after"] == 0
