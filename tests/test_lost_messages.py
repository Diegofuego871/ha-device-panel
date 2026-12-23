"""Meldungen, die bis 2.267.2 verloren gingen oder falsch kamen (Befunde aus dem Review, behoben in 2.268.0)."""

from __future__ import annotations

import re
import time
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from homeassistant.core import CoreState, HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed, async_mock_service

from custom_components.device_panel import battery_guard, magic, quiet
from custom_components.device_panel.battery_history import battery_entity
from custom_components.device_panel.const import DATA_AVAILABILITY, DATA_CHARGE, DATA_DEVICE_SETTINGS, DATA_HEALTHCHECK, DATA_MAGIC, DATA_OUTAGE, DATA_QUIET, DATA_ROUTINES, DOMAIN, MAGIC_ACTION_PREFIX
from custom_components.device_panel.devices import async_set_device_settings, battery, device_settings
from custom_components.device_panel.monitor_pause import async_set_pause

from .test_magic import _rule, _sensor
from .test_outage_notify import _device, _entity, _options, _persistent, _tick, setup  # noqa: F401  (Fixture "setup")


async def _wait(hass: HomeAssistant, freezer, seconds: float) -> None:
    freezer.tick(timedelta(seconds=seconds))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


def _titles(calls: list[Any]) -> list[str]:
    return [c.data["title"] for c in calls]


# -- Ausfälle ------------------------------------------------------------------------------


async def test_return_during_a_reload_is_noticed(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    """Kommt ein Gerät zurück, während die Integration neu lädt: "wieder online", und der nächste Ausfall wird wieder gemeldet."""
    calls = async_mock_service(hass, "notify", "handy")
    device = _device(hass, "Lampe")
    entity = _entity(hass, device, "light", "l", "on")
    await _options(hass, notify_service="notify.handy", notify_outage=True, notify_online=True, notify_delay=2, outage_persistent=True)
    setup.evaluate()
    hass.states.async_set(entity, "unavailable")
    await _tick(hass, setup, freezer, 3)
    assert _titles(calls) == ["🔴 Offline: Lampe"] and _persistent(hass)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    await hass.config_entries.async_unload(entry.entry_id)
    freezer.tick(timedelta(minutes=60))
    hass.states.async_set(entity, "on")
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    log = hass.data[DATA_AVAILABILITY]
    await _tick(hass, log, freezer, 5)
    assert hass.data[DATA_OUTAGE].offline == {} and not _persistent(hass)
    assert len(calls) == 2 and "Lampe" in _titles(calls)[1]
    log._started -= 3600  # Anlaufphase überspringen
    hass.states.async_set(entity, "unavailable")
    await _tick(hass, log, freezer, 3)
    assert _titles(calls)[2:] == ["🔴 Offline: Lampe"]


async def test_first_setup_reports_no_old_outages(hass: HomeAssistant) -> None:
    """Beim ersten Einrichten (ohne eigenen Stand) werden Geräte, die schon fehlen, nicht als neuer Ausfall gemeldet."""
    calls = async_mock_service(hass, "notify", "handy")
    device = _device(hass, "Alt")
    _entity(hass, device, "light", "l", "unavailable")
    entry = MockConfigEntry(domain=DOMAIN, title="Device Panel", options={"status_notify": False, "notify_service": "notify.handy", "notify_outage": True, "startup_grace": 0})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert calls == []


async def test_pause_until_a_date_is_no_outage(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    """Ausgefallen, pausiert bis zu einem Datum, danach noch weg: zwei Ausfälle, die Pause zählt nicht, und der neue wird gemeldet."""
    calls = async_mock_service(hass, "notify", "handy")
    device = _device(hass, "Pumpe")
    entity = _entity(hass, device, "light", "l", "on")
    await _options(hass, notify_service="notify.handy", notify_outage=True, notify_delay=2)
    setup.evaluate()
    freezer.tick(timedelta(hours=2))
    setup.evaluate()
    hass.states.async_set(entity, "unavailable")
    await _tick(hass, setup, freezer, 3)
    assert len(calls) == 1
    await async_set_pause(hass, device.id, {"mode": "date", "until": time.time() + 30 * 86400})
    setup.evaluate()
    await _tick(hass, setup, freezer, 31 * 24 * 60)
    setup.evaluate()
    for _ in range(3):
        await _tick(hass, setup, freezer, 5)
    history = setup.history(device.id, "90d")
    assert max(end - start for start, end in history["outages"]) < 2 * 3600
    assert _titles(calls) == ["🔴 Offline: Pumpe"] * 2
    # Die Trennung übersteht das Laden der Datei
    events = [list(e) for e in setup.events(device.id)]
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.data[DATA_AVAILABILITY].events(device.id)[: len(events)] == events


async def test_pause_until_online_survives_a_restart(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    """"Pausieren bis wieder online" bei einem Gerät, das noch läuft: Der Start von Home Assistant gilt nicht als "war weg"."""
    device = _device(hass, "Pumpe")
    entity = _entity(hass, device, "light", "l", "on")
    await async_set_pause(hass, device.id, {"mode": "online"})
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    await hass.config_entries.async_unload(entry.entry_id)
    hass.set_state(CoreState.starting)
    hass.states.async_set(entity, "unavailable", {"restored": True})
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    hass.set_state(CoreState.running)
    await _wait(hass, freezer, 60)
    hass.states.async_set(entity, "on")
    for _ in range(6):
        await _wait(hass, freezer, 60)
    assert hass.data[DATA_DEVICE_SETTINGS]["monitor_pause"][device.id]["seen_off"] is False
    # Später wirklich weg und wieder da: die Pause endet wie vorgesehen
    await _wait(hass, freezer, 3600)
    hass.states.async_set(entity, "unavailable")
    await _wait(hass, freezer, 61)
    hass.states.async_set(entity, "on")
    for _ in range(4):
        await _wait(hass, freezer, 61)
    assert device.id not in hass.data[DATA_DEVICE_SETTINGS]["monitor_pause"]


# -- Ruhezeit --------------------------------------------------------------------------------


def _held(target: str) -> dict[str, Any]:
    item = {"topic": "outage", "target": target, "title": "Offline: X", "message": "m", "data": {"tag": "t"}, "at": time.time() - 60, "quiet": {"label": "X", "since": time.time() - 60}, "devices": []}
    return {"version": 1, "key": f"{DOMAIN}.quiet", "data": {"items": [item]}}


async def test_held_messages_wait_for_the_phone_at_the_start(hass: HomeAssistant, hass_storage: dict[str, Any], freezer) -> None:
    """Zurückgehaltene Meldungen gehen erst hinaus, wenn Home Assistant läuft und der Dienst des Handys da ist."""
    hass_storage[f"{DOMAIN}.quiet"] = _held("notify.handy")
    hass.set_state(CoreState.starting)
    entry = MockConfigEntry(domain=DOMAIN, title="Device Panel", options={"status_notify": False, "quiet_enabled": False})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert len(hass.data[DATA_QUIET].items) == 1
    hass.set_state(CoreState.running)
    hass.bus.async_fire("homeassistant_started")
    await hass.async_block_till_done()
    assert len(hass.data[DATA_QUIET].items) == 1  # der Dienst fehlt noch
    calls = async_mock_service(hass, "notify", "handy")
    await _wait(hass, freezer, 61)
    assert len(calls) == 1 and not hass.data[DATA_QUIET].items


async def test_held_message_for_a_missing_target_is_dropped_later(hass: HomeAssistant, hass_storage: dict[str, Any], freezer) -> None:
    """Ein Ziel, das es nicht mehr gibt, hält die Meldung nicht für immer fest."""
    hass_storage[f"{DOMAIN}.quiet"] = _held("notify.weg")
    entry = MockConfigEntry(domain=DOMAIN, title="Device Panel", options={"status_notify": False, "quiet_enabled": False})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert len(hass.data[DATA_QUIET].items) == 1
    for _ in range(12):
        await _wait(hass, freezer, 61)
    assert hass.data[DATA_QUIET].items == []


async def test_held_message_reaches_an_own_group(hass: HomeAssistant, hass_storage: dict[str, Any]) -> None:
    calls = async_mock_service(hass, "notify", "anna")
    hass_storage[f"{DOMAIN}.recipient_groups"] = {"version": 1, "key": "x", "data": {"groups": [{"id": "0123456789abcdef", "name": "Familie", "members": ["notify.anna"]}]}}
    hass_storage[f"{DOMAIN}.quiet"] = _held("notify.familie")
    entry = MockConfigEntry(domain=DOMAIN, title="Device Panel", options={"status_notify": False})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert len(calls) == 1 and not hass.data[DATA_QUIET].items


def _item(topic: str, tag: str, label: str, devices: list[str]) -> dict[str, Any]:
    return {"topic": topic, "title": label, "data": {"tag": tag}, "quiet": {"label": label, "since": time.time() if topic == "outage" else None}, "devices": devices}


async def test_summary_compares_devices_not_tags(hass: HomeAssistant) -> None:
    hass.config.language = "de"
    group = _item("outage", "incident_hue", "Hue (3)", ["a", "b", "c"])
    back = [_item("online", f"device_{x}", x.upper(), [x]) for x in "abc"]
    _title, text = quiet.build_summary(hass, [group, *back])
    assert "Noch offen" not in text and "Hue (3)" in text and "Wieder online" not in text
    # Ein Teil ist zurück: die offenen zählen, die zurückgekehrten stehen einzeln
    _title, text = quiet.build_summary(hass, [group, *back[:2]])
    assert re.search(r"Noch offen: Hue \(1\)", text) and "A, B" in text
    # Dasselbe Gerät fällt danach nochmals aus: es ist offen und steht nicht auch als zurück
    _title, text = quiet.build_summary(hass, [_item("outage", "device_a", "A", ["a"]), back[0], _item("outage", "device_a", "A", ["a"])])
    assert "Noch offen: A" in text and text.count("A") == 1


# -- Magic Push ------------------------------------------------------------------------------


def _tap(hass: HomeAssistant, rule: dict[str, Any], index: int) -> None:
    hass.bus.async_fire("mobile_app_notification_action", {"action": f"{MAGIC_ACTION_PREFIX}{rule['id']}_{index}"})


async def test_acknowledge_does_not_stop_the_reset(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    calls = async_mock_service(hass, "notify", "handy")
    await _options(hass, notify_service="notify.handy")
    device = _device(hass, "Tür")
    entity = _sensor(hass, device, "door", "off", "door", domain="binary_sensor")
    manager = hass.data[DATA_MAGIC]
    rule = await manager.async_save_rule(_rule(device, entity, kind="is", value="on", for_s=0, reset_for_s=300, recover=True, recover_message="zu", message="offen", push_actions=[{"title": "ok", "kind": "done"}]))
    hass.states.async_set(entity, "on", {"device_class": "door"})
    await _wait(hass, freezer, 5)
    hass.states.async_set(entity, "off", {"device_class": "door"})
    await _wait(hass, freezer, 60)
    _tap(hass, rule, 0)
    await hass.async_block_till_done()
    await _wait(hass, freezer, 600)
    hass.states.async_set(entity, "on", {"device_class": "door"})
    await _wait(hass, freezer, 5)
    assert _titles(calls) == ["offen", "zu", "offen"]


async def test_changes_remind_again_after_an_acknowledge(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    calls = async_mock_service(hass, "notify", "handy")
    await _options(hass, notify_service="notify.handy")
    device = _device(hass, "Tür")
    entity = _sensor(hass, device, "door", "off", "door", domain="binary_sensor")
    actions = [{"title": "ok", "kind": "done"}, {"title": "r", "kind": "remind", "after": "15m"}]
    rule = await hass.data[DATA_MAGIC].async_save_rule(_rule(device, entity, kind="change", value=None, for_s=0, message="Wechsel", push_actions=actions))
    hass.states.async_set(entity, "on")
    await _wait(hass, freezer, 5)
    _tap(hass, rule, 0)
    await hass.async_block_till_done()
    hass.states.async_set(entity, "off")
    await _wait(hass, freezer, 5)
    assert len(calls) == 2
    _tap(hass, rule, 1)
    await hass.async_block_till_done()
    await _wait(hass, freezer, 1000)
    assert _titles(calls)[2:] == ["⏰ Wechsel"]


async def test_reminder_due_during_a_restart_is_sent(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    calls = async_mock_service(hass, "notify", "handy")
    await _options(hass, notify_service="notify.handy")
    device = _device(hass, "Kühlschrank")
    entity = _sensor(hass, device, "t", "11", "temperature", "°C")
    manager = hass.data[DATA_MAGIC]
    rule = await manager.async_save_rule(_rule(device, entity, for_s=0, push_actions=[{"title": "r", "kind": "remind", "after": "15m"}]))
    await hass.async_block_till_done()
    _tap(hass, rule, 0)
    await hass.async_block_till_done()
    await manager.async_stop()
    freezer.tick(1200)
    state = hass.states.get(entity)
    hass.states.async_remove(entity)
    hass.set_state(CoreState.starting)
    fresh = magic.MagicPush(hass)
    await fresh.async_start()
    hass.data[DATA_MAGIC] = fresh
    await _wait(hass, freezer, 5)
    hass.states.async_set(entity, "11", state.attributes)
    await hass.async_block_till_done()
    assert len(calls) == 1
    hass.set_state(CoreState.running)
    hass.bus.async_fire("homeassistant_started")
    await hass.async_block_till_done()
    await _wait(hass, freezer, 5)
    assert len(calls) == 2 and _titles(calls)[1].startswith("⏰")


async def test_condition_met_while_starting_is_reported_after_the_start(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    await _options(hass, notify_service="notify.handy")
    device = _device(hass, "Tür")
    entity = _sensor(hass, device, "door", "off", "door", domain="binary_sensor")
    manager = hass.data[DATA_MAGIC]
    await manager.async_save_rule(_rule(device, entity, kind="is", value="on", for_s=0, message="offen"))
    await manager.async_stop()
    hass.set_state(CoreState.starting)
    fresh = magic.MagicPush(hass)
    await fresh.async_start()
    hass.data[DATA_MAGIC] = fresh
    hass.states.async_set(entity, "on", {"device_class": "door"})
    await hass.async_block_till_done()
    calls = async_mock_service(hass, "notify", "handy")  # die Companion-App meldet ihren Dienst erst jetzt an
    hass.set_state(CoreState.running)
    hass.bus.async_fire("homeassistant_started")
    await hass.async_block_till_done()
    assert _titles(calls) == ["offen"]


# -- Umbenannte Entitäten ----------------------------------------------------------------------


async def test_renamed_entities_are_followed(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    from .test_routine_trigger import _is, _tree, _trig
    from .test_routines import _switch

    calls = async_mock_service(hass, "notify", "handy")
    on = async_mock_service(hass, "switch", "turn_on")
    await _options(hass, notify_service="notify.handy")
    device = _device(hass, "Tür")
    entity = _sensor(hass, device, "door", "off", "door", domain="binary_sensor")
    plug_device = _device(hass, "Stecker")
    plug = _switch(hass, plug_device)
    rule = await hass.data[DATA_MAGIC].async_save_rule(_rule(device, entity, kind="is", value="on", for_s=0, message="offen"))
    routine = await hass.data[DATA_ROUTINES].async_save_routine(_trig(plug_device, plug, conditions=_tree(_is(entity)), pause_s=10))
    await async_set_device_settings(hass, device.id, liveness_exclude=[entity])
    new, new_plug = "binary_sensor.haustuer_neu", "switch.stecker_neu"
    er.async_get(hass).async_update_entity(entity, new_entity_id=new)
    er.async_get(hass).async_update_entity(plug, new_entity_id=new_plug)
    hass.states.async_remove(entity)
    hass.states.async_set(new, "off", {"device_class": "door"})
    hass.states.async_set(new_plug, "off")
    await hass.async_block_till_done()
    assert device_settings(hass)["liveness_exclude"][device.id] == [new]
    assert hass.data[DATA_MAGIC].get(rule["id"])["entity_id"] == new
    assert hass.data[DATA_ROUTINES].get(routine["id"])["entity_id"] == new_plug
    hass.states.async_set(new, "on", {"device_class": "door"})
    await _wait(hass, freezer, 2)
    assert _titles(calls) == ["offen"]
    assert [c.data["entity_id"] for c in on] == [new_plug]


# -- Batterie, Laden, Updates ----------------------------------------------------------------


async def test_lowest_of_several_batteries_counts(hass: HomeAssistant, setup) -> None:  # noqa: F811
    device = _device(hass, "Kopfhörer")
    left = _entity(hass, device, "sensor", "l", "3", original_device_class="battery")
    _entity(hass, device, "sensor", "r", "80", original_device_class="battery")
    entries = er.async_entries_for_device(er.async_get(hass), device.id)
    assert battery(hass, entries, 15) == {"level": 3, "low": True} and battery_entity(hass, entries) == left
    hass.states.async_set(left, "90")
    assert battery(hass, entries, 15) == {"level": 80, "low": False} and battery_entity(hass, entries) != left


async def test_charging_keeps_watching_the_same_battery(hass: HomeAssistant, setup) -> None:  # noqa: F811
    """Wird der andere Sensor tiefer, bleibt das Laden bei seinem: ein Wechsel sähe wie ein Abfall oder Anstieg aus."""
    device = _device(hass, "Kopfhörer")
    left = _entity(hass, device, "sensor", "l", "30", original_device_class="battery")
    right = _entity(hass, device, "sensor", "r", "80", original_device_class="battery")
    charge = hass.data[DATA_CHARGE]
    await charge.async_rebuild()
    assert left in charge._entities and right not in charge._entities
    hass.states.async_set(left, "90")
    await charge.async_rebuild()
    assert left in charge._entities and right not in charge._entities


async def test_charging_is_watched_again_after_a_pause(hass: HomeAssistant, setup) -> None:  # noqa: F811
    device = _device(hass, "Roboter")
    entity = _entity(hass, device, "sensor", "b", "40", original_device_class="battery")
    await async_set_pause(hass, device.id, {"mode": "online"})
    await hass.config_entries.async_reload(hass.config_entries.async_entries(DOMAIN)[0].entry_id)
    await hass.async_block_till_done()
    assert entity not in hass.data[DATA_CHARGE]._entities
    await async_set_pause(hass, device.id, None)
    await hass.async_block_till_done()
    assert entity in hass.data[DATA_CHARGE]._entities


@pytest.mark.battery_guard
@pytest.mark.parametrize("minutes", [60, 6])
async def test_glitch_after_a_steady_level_is_held(hass: HomeAssistant, minutes: int) -> None:
    """Meldet ein Sensor stundenlang denselben Stand, ist ein Sturz auf 2 % genauso unglaubwürdig wie nach sechs Minuten."""
    guard, start = battery_guard.BatteryGuard(hass), time.time()
    steady = State("sensor.k", "76", last_reported=dt_util.utc_from_timestamp(start), last_updated=dt_util.utc_from_timestamp(start))
    assert guard.level("sensor.k", steady, start) == 76
    # Home Assistant führt bei gleichem Wert nur "last_reported" nach
    steady.last_reported = dt_util.utc_from_timestamp(start + minutes * 60)
    glitch = State("sensor.k", "2", last_updated=dt_util.utc_from_timestamp(start + minutes * 60 + 60))
    assert guard.level("sensor.k", glitch, start + minutes * 60 + 60) == 76


@pytest.mark.battery_guard
async def test_rare_reports_still_allow_a_big_drop(hass: HomeAssistant) -> None:
    """Ein Sensor, der wirklich nur alle paar Stunden meldet, darf viel verlieren."""
    guard, start = battery_guard.BatteryGuard(hass), time.time()
    guard.level("sensor.k", State("sensor.k", "76", last_updated=dt_util.utc_from_timestamp(start)), start)
    later = start + 6 * 3600
    assert guard.level("sensor.k", State("sensor.k", "30", last_updated=dt_util.utc_from_timestamp(later)), later) == 30


async def test_update_is_not_reported_twice_after_unavailable(hass: HomeAssistant, freezer) -> None:
    from .test_updates import _setup as updates_setup
    from .test_updates import _update

    calls = async_mock_service(hass, "notify", "handy")
    await hass.config.async_set_time_zone("UTC")
    freezer.move_to("2026-06-01 06:59:00+00:00")
    await updates_setup(hass, notify_service="notify.handy", notify_updates=True, updates_mode="daily", updates_time="09:00", updates_repeat="never")
    entity = _update(hass, "lampe", "test", "Lampe", "1", "2")
    attrs = hass.states.get(entity).attributes

    async def day(at: str) -> int:
        freezer.move_to(at)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        return len(calls)

    assert await day("2026-06-01 09:00:01+00:00") == 1
    hass.states.async_set(entity, "unavailable")
    assert await day("2026-06-02 09:00:01+00:00") == 1
    hass.states.async_set(entity, "on", attrs)
    assert await day("2026-06-03 09:00:01+00:00") == 1
    # Erledigt und später dieselbe Entität mit einem neuen Update: wieder eine Meldung
    hass.states.async_set(entity, "off", attrs)
    assert await day("2026-06-04 09:00:01+00:00") == 1
    hass.states.async_set(entity, "on", attrs)
    assert await day("2026-06-05 09:00:01+00:00") == 2


# -- Entfernen ---------------------------------------------------------------------------------


async def test_removing_deletes_every_file(hass: HomeAssistant, setup, hass_storage: dict[str, Any], aioclient_mock) -> None:  # noqa: F811
    """Jede eigene Ablage verschwindet, auch HealthCheck (geheime Ping-Adressen); ein laufender Aufruf legt sie nicht neu an."""
    found: set[str] = set()
    for path in Path(magic.__file__).parent.glob("*.py"):
        found |= set(re.findall(r'f"\{DOMAIN\}\.([a-z_]+)"', path.read_text()))
    keys = {f"{DOMAIN}.{k}" for k in found - {"timers"}}
    healthcheck = hass.data[DATA_HEALTHCHECK]
    for key in keys:
        hass_storage.setdefault(key, {"version": 1, "minor_version": 1, "key": key, "data": {}})
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert sorted(k for k in hass_storage if k.startswith(f"{DOMAIN}.")) == []
    aioclient_mock.get("https://hc.example/ping", status=200)
    healthcheck._items = [{"id": "abc", "name": "x", "url": "https://hc.example/ping", "suffix": "", "interval": 300, "cases": []}]
    await healthcheck._send(healthcheck._items[0])
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=10))
    await hass.async_block_till_done()
    # Ohne das Protokoll: die Nachbildung von Store.async_remove im Testpaket stoppt seinen Zeitgeber nicht, Home Assistant selbst schon
    assert sorted(k for k in hass_storage if k.startswith(f"{DOMAIN}.") and k != f"{DOMAIN}.debug") == []
