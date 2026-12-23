"""Verfügbarkeitsprotokoll, Gerätetyp, Integrationseintrag und Popup-Befehle mit echtem Home Assistant."""

from __future__ import annotations

import time
from datetime import timedelta
from typing import Any

import pytest
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.util import dt as dt_util

from custom_components.device_panel.availability import (
    STORAGE_KEY,
    AvailabilityLog,
    bridged,
    segments,
    strip,
    summarize,
)
from custom_components.device_panel.const import DATA_AVAILABILITY, DATA_STARTED_AT, DOMAIN
from custom_components.device_panel.devices import async_list_devices


# --- reine Rechnung ----------------------------------------------------------

def test_segments_and_summary() -> None:
    events = [[0, 1], [100, 0], [160, 1], [500, None], [600, 1]]
    segs = segments(events, 50, 700)
    assert segs == [[50, 100, 1], [100, 160, 0], [160, 500, 1], [500, 600, None], [600, 700, 1]]
    s = summarize(segs)
    # 490 s online, 60 s offline; die 100 s ohne Daten zählen nicht mit.
    # Unter 1 Std. Daten kein Anteil: ein kurzer Unterbruch hiesse sonst "50 %".
    assert s == {"pct": None, "outages": 1, "longest": 60, "offline": 60, "covered": 550}
    # Dasselbe zehnfach gestreckt: 5500 s Daten, jetzt mit Anteil.
    big = summarize(segments([[at * 10, st] for at, st in events], 500, 7000))
    assert big["pct"] == 89.1 and big["covered"] == 5500


def test_summary_never_100_with_outage_and_none_without_data() -> None:
    assert summarize([[0, 100000, 1], [100000, 100001, 0]])["pct"] == 99.9
    assert summarize([[0, 10, None]]) is None
    assert summarize(segments([], 0, 10)) is None


def test_outage_through_gap_counts_once() -> None:
    # Ausfall, HA lief 60 s nicht, weiter ausgefallen, dann zurück.
    events = [[0, 1], [100, 0], [200, None], [260, 0], [400, 1]]
    # Balken: die Lücke bleibt sichtbar
    assert segments(events, 0, 500)[2] == [200, 260, None]
    # Zahlen: ein Ausfall von 100 bis 400, nicht zwei
    s = summarize(segments(bridged(events), 0, 500))
    assert (s["outages"], s["longest"], s["offline"]) == (1, 300, 300)
    # Online vor der Lücke: die Lücke bleibt "keine Daten", zwei Abschnitte
    assert bridged([[0, 0], [100, 1], [200, None], [260, 0]]) == [[0, 0], [100, 1], [200, None], [260, 0]]
    # Lücke am Ende (Anlaufphase nach dem Start): bleibt, bis der Ausfall wieder erfasst ist
    assert bridged([[0, 0], [100, None]]) == [[0, 0], [100, None]]
    # Mehrere Neustarts hintereinander
    assert bridged([[0, 0], [10, None], [20, 0], [30, None], [40, 0]]) == [[0, 0], [20, 0], [40, 0]]


async def test_open_outage(hass: HomeAssistant) -> None:
    log = AvailabilityLog(hass)
    cases = {
        "nie": ([], (None, False)),
        "online": ([[0, 1]], (None, True)),
        "gesehen": ([[0, 1], [100, 0]], (100, True)),
        # Über Neustarts: Beginn bleibt der gesehene Wechsel
        "durch": ([[0, 1], [100, 0], [200, None], [260, 0], [300, None], [330, 0]], (100, True)),
        # In der Anlaufphase: Ausfall erst vor der Lücke im Protokoll
        "anlauf": ([[0, 1], [100, 0], [200, None]], (100, True)),
        # Online vor der Lücke, danach ausgefallen: Beginn in der Lücke, unbekannt
        "lücke": ([[0, 1], [200, None], [260, 0]], (260, False)),
        "lücke offen": ([[0, 1], [200, None]], (None, False)),
        # Protokoll beginnt mit dem Ausfall (z. B. gekürzt nach 31 Tagen)
        "anfang": ([[0, 0], [50, None], [60, 0]], (0, False)),
        # Früherer Ausfall, dazwischen online: zählt nur der laufende
        "zweiter": ([[0, 0], [50, 1], [80, 0]], (80, True)),
    }
    for name, (events, _expected) in cases.items():
        log._events[name] = events
    assert {name: log.open_outage(name) for name in cases} == {name: exp for name, (_e, exp) in cases.items()}


def test_strip_marks_outages_and_gaps() -> None:
    segs = [[0, 10, 1], [10, 12, 0], [12, 20, 1], [20, 40, None]]
    assert strip(segs, 0, 40, 4) == [0, 1, 2, 2]


# --- Protokoll mit HA -----------------------------------------------------------

@pytest.fixture
async def setup(hass: HomeAssistant) -> AvailabilityLog:
    entry = MockConfigEntry(domain=DOMAIN, title="Device Panel")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    log: AvailabilityLog = hass.data[DATA_AVAILABILITY]
    # Anlaufphase in den Tests überspringen (eigener Test unten).
    log._started = time.time() - 3600
    return log


def _device(hass: HomeAssistant, name: str, domain: str = "test", **kwargs: Any) -> dr.DeviceEntry:
    source = MockConfigEntry(domain=domain, title=f"{name} Eintrag")
    source.add_to_hass(hass)
    return dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id, identifiers={(domain, name)}, name=name, **kwargs
    )


def _entity(hass: HomeAssistant, device: dr.DeviceEntry, domain: str, key: str, state: str, attrs: dict | None = None, **kwargs: Any) -> str:
    entry = er.async_get(hass).async_get_or_create(domain, "test", f"{device.id}-{key}", device_id=device.id, **kwargs)
    hass.states.async_set(entry.entity_id, state, attrs or {})
    return entry.entity_id


async def test_outage_is_recorded_with_real_start(hass: HomeAssistant, setup: AvailabilityLog, freezer) -> None:
    lamp = _device(hass, "Lampe")
    light = _entity(hass, lamp, "light", "l", "on")
    setup.evaluate()
    start = time.time()
    hass.states.async_set(light, "unavailable")
    freezer.tick(timedelta(minutes=5))
    setup.evaluate()
    events = setup.events(lamp.id)
    assert events[-1][1] == 0
    assert abs(events[-1][0] - start) < 2  # Beginn = echter Wechsel, nicht die Erkennung
    freezer.tick(timedelta(minutes=5))
    hass.states.async_set(light, "on")
    setup.evaluate()
    assert setup.events(lamp.id)[-1][1] == 1
    summary = setup.device_summary(lamp.id, 86400)
    assert summary["outages"] == 1
    assert 590 <= summary["longest"] <= 610  # 5 + 5 Min. bis zur Rückkehr


async def test_short_outage_is_not_recorded(hass: HomeAssistant, setup: AvailabilityLog, freezer) -> None:
    lamp = _device(hass, "Lampe")
    light = _entity(hass, lamp, "light", "l", "on")
    setup.evaluate()
    hass.states.async_set(light, "unavailable")
    freezer.tick(timedelta(seconds=60))
    setup.evaluate()
    hass.states.async_set(light, "on")
    setup.evaluate()
    assert [e[1] for e in setup.events(lamp.id)] == [1]


async def test_startup_grace(hass: HomeAssistant, setup: AvailabilityLog, freezer) -> None:
    setup._started = time.time()
    lamp = _device(hass, "Lampe")
    light = _entity(hass, lamp, "light", "l", "unavailable")
    freezer.tick(timedelta(minutes=3))
    setup.evaluate()
    assert setup.events(lamp.id) == []  # Anlaufphase: noch kein Ausfall
    hass.states.async_set(light, "on")
    setup.evaluate()
    assert [e[1] for e in setup.events(lamp.id)] == [1]


async def test_restart_gap_is_no_data(hass: HomeAssistant, hass_storage: dict[str, Any]) -> None:
    # Nur Geräte, die es noch gibt, bleiben im Protokoll.
    dev = _device(hass, "Lampe")
    now = time.time()
    hass_storage[STORAGE_KEY] = {
        "version": 1, "minor_version": 1, "key": STORAGE_KEY,
        "data": {"heartbeat": now - 600, "devices": {dev.id: [[now - 7200, 1]], "weg": [[now - 7200, 1]]}},
    }
    log = AvailabilityLog(hass)
    await log.async_start()
    assert log.events(dev.id)[:2] == [[now - 7200, 1], [now - 600, None]]
    assert log.events("weg") == []
    await log.async_stop()


async def test_stop_writes_gap(hass: HomeAssistant, hass_storage: dict[str, Any]) -> None:
    log = AvailabilityLog(hass)
    await log.async_start()
    log._events["dev1"] = [[time.time() - 100, 1]]
    await log.async_stop()
    stored = hass_storage[STORAGE_KEY]["data"]
    assert stored["devices"]["dev1"][-1][1] is None
    assert stored["heartbeat"] > 0


async def _restarted(hass: HomeAssistant, hass_storage: dict[str, Any], devices: dict[str, list[list[Any]]]) -> AvailabilityLog:
    """Integration wie nach einem Neustart: Protokoll mit Lebenszeichen vor 5 Min., Anlaufphase läuft."""
    hass_storage[STORAGE_KEY] = {
        "version": 1, "minor_version": 1, "key": STORAGE_KEY,
        "data": {"heartbeat": time.time() - 300, "devices": devices},
    }
    entry = MockConfigEntry(domain=DOMAIN, title="Device Panel")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    hass.data[DATA_STARTED_AT] = dt_util.utcnow()
    return hass.data[DATA_AVAILABILITY]


async def _listed(hass: HomeAssistant, log: AvailabilityLog, device_id: str) -> dict[str, Any]:
    return next(d for d in (await async_list_devices(hass, log))["devices"] if d["id"] == device_id)


async def test_outage_runs_through_restart(hass: HomeAssistant, hass_storage: dict[str, Any], freezer) -> None:
    # Seit 3 Tagen ausgefallen, dann Neustart von HA: last_changed beginnt
    # beim Start, die Dauer darf es nicht.
    lamps = [_device(hass, f"Lampe {i}") for i in range(3)]
    for lamp in lamps:
        _entity(hass, lamp, "light", "l", "unavailable")
    began = time.time() - 3 * 86400
    log = await _restarted(hass, hass_storage, {lamp.id: [[began - 3600, 1], [began, 0]] for lamp in lamps})
    lamp = lamps[0]
    # Erste Minute: unter "Ausgefallen nach", aber kein kurzer Aussetzer und
    # kein Lebenszeichen; nichts im Protokoll, in der Liste weiter ausgefallen
    freezer.tick(timedelta(minutes=1))
    log.evaluate()
    assert [e[1] for e in log.events(lamp.id)] == [1, 0, None]
    data = await _listed(hass, log, lamp.id)
    assert data["online"] is False
    assert abs(dt_util.parse_datetime(data["offline_since"]).timestamp() - began) < 1
    # In der Anlaufphase: noch nicht im Protokoll, die Liste kennt den Beginn
    freezer.tick(timedelta(minutes=2))
    log.evaluate()
    assert [e[1] for e in log.events(lamp.id)] == [1, 0, None]
    data = await _listed(hass, log, lamp.id)
    assert data["online"] is False
    assert abs(dt_util.parse_datetime(data["offline_since"]).timestamp() - began) < 1
    assert data["since_at_least"] is False
    # Nach der Anlaufphase im Protokoll: ein Ausfall, kein Sammelausfall beim Start
    freezer.tick(timedelta(minutes=5))
    log.evaluate()
    assert [e[1] for e in log.events(lamp.id)] == [1, 0, None, 0]
    data = await _listed(hass, log, lamp.id)
    assert abs(dt_util.parse_datetime(data["offline_since"]).timestamp() - began) < 1
    assert data["since_at_least"] is False
    assert data["avail24"]["outages"] == 1
    assert data["avail24"]["longest"] == 86400
    week = log.history(lamp.id, "7d")
    assert week["summary"]["outages"] == 1
    assert week["summary"]["longest"] >= 3 * 86400
    assert [s for _a, _b, s in week["segments"]].count(None) == 2  # Balken: vor dem Protokoll und die Lücke
    # Liste der Unterbrüche: einer über die Lücke, vom Beginn bis jetzt
    assert len(week["outages"]) == 1
    assert abs(week["outages"][0][0] - max(began, week["start"])) < 1 and week["outages"][0][1] == week["end"]
    # Über Mitternacht an jedem Tag einmal, ab dem Tag des Beginns (aus den
    # Daten abgeleitet, nicht aus der Tageszeit des Laufs)
    ends = [day["start"] for day in week["days"][1:]] + [time.time()]
    assert [day["outages"] for day in week["days"]] == [1 if end > began else 0 for end in ends]
    assert (await async_list_devices(hass, log))["incidents"] == []


async def test_old_zero_online_is_removed(hass: HomeAssistant, hass_storage: dict[str, Any]) -> None:
    # Frühere Versionen: "online" ohne Dauer nach jedem Neustart
    dev = _device(hass, "Lampe")
    now = time.time()
    hass_storage[STORAGE_KEY] = {
        "version": 1, "minor_version": 1, "key": STORAGE_KEY,
        "data": {"heartbeat": now - 60, "devices": {dev.id: [[now - 900, 1], [now - 800, 0], [now - 500, None], [now - 400, 1], [now - 400, 0]]}},
    }
    log = AvailabilityLog(hass)
    await log.async_start()
    assert log.events(dev.id) == [[now - 900, 1], [now - 800, 0], [now - 500, None], [now - 400, 0], [now - 60, None]]
    assert log.open_outage(dev.id) == (now - 800, True)
    await log.async_stop()


async def test_offline_after_restart_is_at_least(hass: HomeAssistant, hass_storage: dict[str, Any], freezer) -> None:
    # Online, als HA stoppte, ausgefallen nach dem Start: wann genau, weiss niemand.
    lamps = [_device(hass, f"Lampe {i}") for i in range(3)]
    for lamp in lamps:
        _entity(hass, lamp, "light", "l", "unavailable")
    log = await _restarted(hass, hass_storage, {lamp.id: [[time.time() - 7200, 1]] for lamp in lamps})
    lamp = lamps[0]
    start = time.time()
    freezer.tick(timedelta(minutes=3))
    data = await _listed(hass, log, lamp.id)
    assert abs(dt_util.parse_datetime(data["offline_since"]).timestamp() - start) < 2
    assert data["since_at_least"] is True
    freezer.tick(timedelta(minutes=5))
    log.evaluate()
    data = await _listed(hass, log, lamp.id)
    assert data["since_at_least"] is True
    assert data["avail24"]["outages"] == 1
    # Drei Geräte, die beim Start fehlen: ein echter Sammelausfall
    assert (await async_list_devices(hass, log))["incidents"][0]["count"] == 3


async def test_incident_and_pulse(hass: HomeAssistant, setup: AvailabilityLog, freezer) -> None:
    lights = []
    ids = []
    for i in range(3):
        dev = _device(hass, f"Zigbee {i}", domain="zha")
        ids.append(dev.id)
        lights.append(_entity(hass, dev, "light", "l", "on"))
    setup.evaluate()
    for light in lights:
        hass.states.async_set(light, "unavailable")
    freezer.tick(timedelta(minutes=4))
    setup.evaluate()
    result = await async_list_devices(hass, setup)
    assert result["incidents"][0]["count"] == 3
    assert result["incidents"][0]["integration"] == "zha"
    # Geräte-IDs für den Kopf mit Filter "Bereich" (seit 0.26.0)
    assert result["incidents"][0]["devices"] == sorted(ids)
    assert max(result["pulse"]) == 3
    # Das Panel zählt den Puls pro Bereich aus den Streifen: gleiche Zählung
    strips = [d["avail24"]["strip"] for d in result["devices"] if not d["disabled"]]
    assert result["pulse"] == [sum(1 for s in strips if s[i] == 1) for i in range(len(result["pulse"]))]


async def test_pulse_counts_devices_not_outages(hass: HomeAssistant, setup: AvailabilityLog, freezer) -> None:
    # Ein Gerät, dreimal kurz weg in derselben halben Stunde: im Puls 1 Gerät
    # (Fehler bis 0.25.0: 3), wie im Streifen der Liste.
    dev = _device(hass, "Wackel")
    light = _entity(hass, dev, "light", "l", "on")
    setup.evaluate()
    for _ in range(3):
        hass.states.async_set(light, "unavailable")
        freezer.tick(timedelta(minutes=2))
        setup.evaluate()
        hass.states.async_set(light, "on")
        freezer.tick(timedelta(minutes=1))
        setup.evaluate()
    # Eine halbe Stunde später: die Unterbrüche liegen nicht mehr im letzten Abschnitt.
    freezer.tick(timedelta(minutes=31))
    setup.evaluate()
    result = await async_list_devices(hass, setup)
    data = next(d for d in result["devices"] if d["id"] == dev.id)
    assert data["avail24"]["outages"] == 3
    assert max(result["pulse"]) == 1
    assert result["pulse"] == [1 if v == 1 else 0 for v in data["avail24"]["strip"]]


async def test_pulse_end_shows_state_now(hass: HomeAssistant, setup: AvailabilityLog, freezer) -> None:
    """Kehrt ein Gerät zurück, fällt die Kurve am rechten Rand sofort ab (2.1.0)."""
    dev = _device(hass, "Bewegungsmelder")
    light = _entity(hass, dev, "light", "l", "on")
    setup.evaluate()
    hass.states.async_set(light, "unavailable")
    freezer.tick(timedelta(minutes=40))
    setup.evaluate()
    result = await async_list_devices(hass, setup)
    data = next(d for d in result["devices"] if d["id"] == dev.id)
    assert data["avail24"]["down"] is True
    assert result["pulse"][-2:] == [1, 1]
    # Zurück: der Unterbruch bleibt im vorletzten Abschnitt und im Streifen sichtbar, der rechte Rand ist 0.
    hass.states.async_set(light, "on")
    freezer.tick(timedelta(minutes=1))
    setup.evaluate()
    result = await async_list_devices(hass, setup)
    data = next(d for d in result["devices"] if d["id"] == dev.id)
    assert data["avail24"]["down"] is False
    assert data["avail24"]["strip"][-1] == 1
    assert result["pulse"][-1] == 0
    assert result["pulse"][-2] == 1


async def test_list_has_avail_flaky_type_integration(hass: HomeAssistant, setup: AvailabilityLog, freezer) -> None:
    plug = _device(hass, "Steckdose")
    switch = _entity(hass, plug, "switch", "s", "on", original_device_class="outlet")
    setup.evaluate()
    for _ in range(3):
        hass.states.async_set(switch, "unavailable")
        freezer.tick(timedelta(minutes=3))
        setup.evaluate()
        hass.states.async_set(switch, "on")
        freezer.tick(timedelta(minutes=1))
        setup.evaluate()
    data = {d["name"]: d for d in (await async_list_devices(hass, setup))["devices"]}["Steckdose"]
    assert data["avail24"]["outages"] == 3
    assert len(data["avail24"]["strip"]) == 48
    assert data["flaky"] is True
    assert data["type"] == "outlet"
    assert data["integration"] == {"domain": "test", "title": "Steckdose Eintrag"}


@pytest.mark.parametrize(
    ("entities", "expected"),
    [
        ([("climate", "c", "heat", None), ("sensor", "t", "21", None)], "climate"),
        ([("binary_sensor", "m", "off", "motion"), ("sensor", "lux", "10", None)], "motion"),
        ([("binary_sensor", "w", "off", "window")], "contact"),
        ([("binary_sensor", "s", "off", "smoke")], "safety"),
        ([("switch", "s", "on", None)], "switch"),
        ([("light", "l", "on", None), ("sensor", "p", "5", None)], "light"),
        ([("sensor", "t", "21", None)], "sensor"),
        ([("button", "b", "unknown", None)], "button"),
    ],
)
async def test_device_type(hass: HomeAssistant, setup: AvailabilityLog, entities: list, expected: str) -> None:
    dev = _device(hass, "Gerät")
    for domain, key, state, dclass in entities:
        _entity(hass, dev, domain, key, state, original_device_class=dclass)
    data = {d["name"]: d for d in (await async_list_devices(hass, setup))["devices"]}
    assert data["Gerät"]["type"] == expected


async def test_hub_type(hass: HomeAssistant, setup: AvailabilityLog) -> None:
    hub = _device(hass, "Koordinator", domain="zha")
    _entity(hass, hub, "sensor", "x", "1", entity_category=EntityCategory.DIAGNOSTIC)
    source = MockConfigEntry(domain="zha")
    source.add_to_hass(hass)
    child = dr.async_get(hass).async_get_or_create(config_entry_id=source.entry_id, identifiers={("zha", "kind")}, name="Kind", via_device=("zha", "Koordinator"))
    _entity(hass, child, "light", "l", "on")
    data = {d["name"]: d for d in (await async_list_devices(hass, setup))["devices"]}
    assert data["Koordinator"]["type"] == "hub"
    assert data["Kind"]["via"] == "Koordinator"


async def test_ws_device_and_availability(hass: HomeAssistant, setup: AvailabilityLog, hass_ws_client) -> None:
    dev = _device(hass, "Melder")
    _entity(hass, dev, "binary_sensor", "m", "off", original_device_class="motion", has_entity_name=True)
    _entity(hass, dev, "sensor", "bat", "80", {"unit_of_measurement": "%"}, original_device_class="battery", entity_category=EntityCategory.DIAGNOSTIC)
    setup.evaluate()
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/device", "device_id": dev.id})
    detail = (await client.receive_json())["result"]
    by_id = {e["entity_id"]: e for e in detail["entities"]}
    assert len(by_id) == 2
    assert [e["liveness"] for e in detail["entities"]] == [True, False]  # Diagnose zählt nicht
    assert detail["config_entries"][0]["title"] == "Melder Eintrag"
    assert detail["entities"][0]["name"] == "Melder"  # Hauptentität ohne eigenen Namen
    assert detail["stats"]["24h"]["outages"] == 0

    await client.send_json({"id": 2, "type": f"{DOMAIN}/availability", "device_id": dev.id, "range": "7d"})
    hist = (await client.receive_json())["result"]
    assert len(hist["days"]) == 7
    # Erst Sekunden Daten: kein Anteil, aber die Zahlen.
    assert hist["summary"]["pct"] is None and hist["summary"]["outages"] == 0
    assert hist["end"] - hist["start"] == pytest.approx(7 * 86400)

    await client.send_json({"id": 3, "type": f"{DOMAIN}/device", "device_id": "gibt-es-nicht"})
    assert (await client.receive_json())["error"]["code"] == "not_found"
    await client.send_json({"id": 4, "type": f"{DOMAIN}/availability", "device_id": dev.id, "range": "1y"})
    assert (await client.receive_json())["success"] is False


# --- neue Typen, Typ von Hand, Ausschlüsse -------------------------------------

@pytest.mark.parametrize(
    ("domain", "entities", "expected"),
    [
        ("mobile_app", [("sensor", "bat", "80", "battery"), ("device_tracker", "t", "home", None)], "phone"),
        ("synology_dsm", [("sensor", "cpu", "5", None), ("binary_sensor", "heat", "off", "heat")], "network"),
        ("test", [("valve", "v", "open", None)], "valve"),
        ("test", [("sensor", "p", "120", "power"), ("sensor", "e", "5", "energy"), ("sensor", "t", "20", "temperature")], "energy"),
        ("test", [("sensor", "t", "20", "temperature"), ("sensor", "h", "50", "humidity"), ("sensor", "p", "1", "power")], "sensor"),
    ],
)
async def test_new_device_types(hass: HomeAssistant, setup: AvailabilityLog, domain: str, entities: list, expected: str) -> None:
    dev = _device(hass, "Gerät", domain=domain)
    for edomain, key, state, dclass in entities:
        _entity(hass, dev, edomain, key, state, original_device_class=dclass)
    data = {d["name"]: d for d in (await async_list_devices(hass, setup))["devices"]}
    assert data["Gerät"]["type"] == expected
    assert data["Gerät"]["type_manual"] is False


async def test_type_override(hass: HomeAssistant, setup: AvailabilityLog, hass_ws_client, hass_storage: dict[str, Any]) -> None:
    dev = _device(hass, "Zwischenstecker")
    _entity(hass, dev, "switch", "s", "on")
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/set_device_type", "device_id": dev.id, "device_type": "outlet"})
    assert (await client.receive_json())["success"]
    data = {d["name"]: d for d in (await async_list_devices(hass, setup))["devices"]}["Zwischenstecker"]
    assert (data["type"], data["type_auto"], data["type_manual"]) == ("outlet", "switch", True)
    assert hass_storage[f"{DOMAIN}.devices"]["data"] == {"types": {dev.id: "outlet"}, "battery": {}, "notify_off": [], "connections": {}}
    # Zurück auf die Erkennung
    await client.send_json({"id": 2, "type": f"{DOMAIN}/set_device_type", "device_id": dev.id, "device_type": None})
    assert (await client.receive_json())["success"]
    data = {d["name"]: d for d in (await async_list_devices(hass, setup))["devices"]}["Zwischenstecker"]
    assert (data["type"], data["type_manual"]) == ("switch", False)
    # Ungültiger Typ und unbekanntes Gerät
    await client.send_json({"id": 3, "type": f"{DOMAIN}/set_device_type", "device_id": dev.id, "device_type": "toaster"})
    assert (await client.receive_json())["success"] is False
    await client.send_json({"id": 4, "type": f"{DOMAIN}/set_device_type", "device_id": "gibt-es-nicht", "device_type": "light"})
    assert (await client.receive_json())["error"]["code"] == "not_found"


async def test_catalog_says_why_devices_are_hidden(hass: HomeAssistant, setup: AvailabilityLog, hass_ws_client) -> None:
    """Seit 2.132.0: die Integrationen der Einstellungen nennen, wie viele Geräte ein ausgeblendeter Typ oder eine Einzel-Ausblendung verbirgt."""
    tv = _device(hass, "Wohnzimmer", domain="apple_tv")
    _entity(hass, tv, "media_player", "tv1", "idle")
    tv2 = _device(hass, "Schlafzimmer", domain="apple_tv")
    _entity(hass, tv2, "media_player", "tv2", "idle")
    remote = _device(hass, "Reserve", domain="apple_tv")
    _entity(hass, remote, "switch", "sw", "on")
    lamp = _device(hass, "Lampe", domain="hue")
    _entity(hass, lamp, "light", "l", "on")
    setup.evaluate()
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/set_options", "values": {"exclude_types": ["media"], "exclude_devices": [remote.id]}})
    assert (await client.receive_json())["success"]
    await client.send_json({"id": 2, "type": f"{DOMAIN}/get_options"})
    by = {i["domain"]: i for i in (await client.receive_json())["result"]["catalog"]["integrations"]}
    # Apple TV: drei Geräte, zwei wegen des Typs "media", eines einzeln ausgeblendet; Hue: nichts verborgen
    assert by["apple_tv"]["devices"] == 3 and by["apple_tv"]["hidden_by_type"] == {"media": 2} and by["apple_tv"]["hidden_by_device"] == 1
    assert by["hue"]["hidden_by_type"] == {} and by["hue"]["hidden_by_device"] == 0
    # Eine ausgeschlossene Integration meldet keinen Grund (der Schalter der Integration sagt es schon)
    await client.send_json({"id": 3, "type": f"{DOMAIN}/set_options", "values": {"exclude_integrations": ["apple_tv"]}})
    assert (await client.receive_json())["success"]
    await client.send_json({"id": 4, "type": f"{DOMAIN}/get_options"})
    by = {i["domain"]: i for i in (await client.receive_json())["result"]["catalog"]["integrations"]}
    assert by["apple_tv"]["hidden_by_type"] == {} and by["apple_tv"]["hidden_by_device"] == 0


async def test_exclusions(hass: HomeAssistant, setup: AvailabilityLog, hass_ws_client, freezer) -> None:
    lamp = _device(hass, "Lampe", domain="hue")
    _entity(hass, lamp, "light", "l", "on")
    phone = _device(hass, "Handy", domain="mobile_app")
    _entity(hass, phone, "sensor", "bat", "50", original_device_class="battery")
    plug = _device(hass, "Steckdose")
    _entity(hass, plug, "switch", "s", "on")
    setup.evaluate()
    client = await hass_ws_client(hass)

    # Katalog für die Einstellungen: alle Kandidaten mit Zahl der Geräte
    await client.send_json({"id": 1, "type": f"{DOMAIN}/get_options"})
    result = (await client.receive_json())["result"]
    domains = {i["domain"]: i["devices"] for i in result["catalog"]["integrations"]}
    types = {t["type"]: t["devices"] for t in result["catalog"]["types"]}
    assert domains["hue"] == 1 and domains["mobile_app"] == 1
    assert types["phone"] == 1 and types["light"] == 1 and types["valve"] == 0
    assert result["values"]["exclude_integrations"] == [] and result["values"]["exclude_types"] == []

    await client.send_json({"id": 2, "type": f"{DOMAIN}/set_options", "values": {"exclude_integrations": ["hue"], "exclude_types": ["phone"]}})
    assert (await client.receive_json())["result"] == {"changed": True}
    names = {d["name"] for d in (await async_list_devices(hass, setup))["devices"]}
    assert "Lampe" not in names and "Handy" not in names and "Steckdose" in names

    # Ausgeschlossene werden nicht mehr überwacht: ab jetzt "keine Daten".
    freezer.tick(timedelta(minutes=1))
    setup.evaluate()
    assert setup.events(lamp.id)[-1][1] is None
    assert setup.events(plug.id)[-1][1] == 1
    # Katalog zählt weiterhin alle (sonst liesse sich nichts zurückholen)
    await client.send_json({"id": 3, "type": f"{DOMAIN}/get_options"})
    result = (await client.receive_json())["result"]
    assert {i["domain"] for i in result["catalog"]["integrations"]} >= {"hue", "mobile_app"}
    assert result["values"]["exclude_types"] == ["phone"]

    # Ungültige Werte
    await client.send_json({"id": 4, "type": f"{DOMAIN}/set_options", "values": {"exclude_types": ["toaster"]}})
    assert (await client.receive_json())["error"]["code"] == "invalid_format"
    await client.send_json({"id": 5, "type": f"{DOMAIN}/set_options", "values": {"exclude_integrations": ["Böse Domain"]}})
    assert (await client.receive_json())["error"]["code"] == "invalid_format"


async def test_pulse_and_incidents_only_shown(hass: HomeAssistant, setup: AvailabilityLog, hass_ws_client, freezer) -> None:
    lights = []
    for i in range(3):
        dev = _device(hass, f"Zigbee {i}", domain="zha")
        lights.append(_entity(hass, dev, "light", "l", "on"))
    setup.evaluate()
    for light in lights:
        hass.states.async_set(light, "unavailable")
    freezer.tick(timedelta(minutes=4))
    setup.evaluate()
    assert max((await async_list_devices(hass, setup))["pulse"]) == 3
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/set_options", "values": {"exclude_integrations": ["zha"]}})
    await client.receive_json()
    result = await async_list_devices(hass, setup)
    assert max(result["pulse"]) == 0
    assert result["incidents"] == []


async def _set_options(hass: HomeAssistant, hass_ws_client, values: dict[str, Any]) -> dict[str, Any]:
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/set_options", "values": values})
    msg = await client.receive_json()
    await hass.async_block_till_done()
    return msg


async def test_offline_after_option(hass: HomeAssistant, setup: AvailabilityLog, hass_ws_client, freezer) -> None:
    lamp = _device(hass, "Lampe")
    light = _entity(hass, lamp, "light", "l", "on")
    setup.evaluate()
    assert (await _set_options(hass, hass_ws_client, {"offline_after": 10}))["result"] == {"changed": True}
    hass.states.async_set(light, "unavailable")
    freezer.tick(timedelta(minutes=5))
    setup.evaluate()
    result = await async_list_devices(hass, setup)
    assert result["offline_after"] == 600
    assert result["devices"][0]["online"] is True  # nach 5 von 10 Min. noch online
    assert [e[1] for e in setup.events(lamp.id)] == [1]
    freezer.tick(timedelta(minutes=6))
    setup.evaluate()
    assert (await async_list_devices(hass, setup))["devices"][0]["online"] is False
    assert setup.events(lamp.id)[-1][1] == 0


async def test_offline_after_per_integration(hass: HomeAssistant, setup: AvailabilityLog, hass_ws_client, freezer) -> None:
    """Eigenes "Ausgefallen nach" der Integration geht vor dem globalen Wert."""
    lamp = _device(hass, "Lampe")
    light = _entity(hass, lamp, "light", "l", "on")
    other = _device(hass, "Sensor", domain="zha")
    sensor = _entity(hass, other, "binary_sensor", "s", "on")
    setup.evaluate()
    assert (await _set_options(hass, hass_ws_client, {"offline_after_integrations": {"zha": 60}}))["result"] == {"changed": True}
    hass.states.async_set(light, "unavailable")
    hass.states.async_set(sensor, "unavailable")
    freezer.tick(timedelta(minutes=5))
    setup.evaluate()
    devices = {d["name"]: d for d in (await async_list_devices(hass, setup))["devices"]}
    # Global 2 Min.: Lampe ausgefallen; zha 60 Min.: Sensor noch online
    assert devices["Lampe"]["online"] is False and devices["Lampe"]["offline_after"] == 2
    assert devices["Sensor"]["online"] is True and devices["Sensor"]["offline_after"] == 60
    assert setup.events(lamp.id)[-1][1] == 0
    assert setup.events(other.id)[-1][1] == 1
    freezer.tick(timedelta(minutes=60))
    setup.evaluate()
    assert (await async_list_devices(hass, setup))["devices"][1]["online"] is False
    assert setup.events(other.id)[-1][1] == 0


async def test_unmonitored_integration(hass: HomeAssistant, setup: AvailabilityLog, hass_ws_client, freezer) -> None:
    """"off": sichtbar, aber ohne Status, Ausfälle, Puls und Protokoll."""
    lamp = _device(hass, "Lampe")
    light = _entity(hass, lamp, "light", "l", "on")
    other = _device(hass, "Sensor", domain="zha")
    sensor = _entity(hass, other, "binary_sensor", "s", "on")
    setup.evaluate()
    assert setup.events(other.id)
    assert (await _set_options(hass, hass_ws_client, {"offline_after_integrations": {"zha": "off"}}))["result"] == {"changed": True}
    hass.states.async_set(light, "unavailable")
    hass.states.async_set(sensor, "unavailable")
    freezer.tick(timedelta(minutes=5))
    setup.evaluate()
    result = await async_list_devices(hass, setup)
    devices = {d["name"]: d for d in result["devices"]}
    assert devices["Sensor"]["unmonitored"] is True
    assert devices["Sensor"]["online"] is None and devices["Sensor"]["offline_since"] is None
    assert devices["Sensor"]["offline_after"] is None
    assert devices["Lampe"]["unmonitored"] is False and devices["Lampe"]["online"] is False
    # Nicht mehr überwacht: kein neuer Ausfall im Protokoll, nicht im Puls
    assert setup.events(other.id)[-1][1] != 0
    assert max(result["pulse"]) == 1


async def test_offline_after_per_device(hass: HomeAssistant, setup: AvailabilityLog, hass_ws_client, freezer) -> None:
    """Eigenes "Ausgefallen nach" des Geräts geht vor Integration und global, auch gegen "Nicht überwachen"."""
    lamp = _device(hass, "Lampe")
    light = _entity(hass, lamp, "light", "l", "on")
    other = _device(hass, "Sensor", domain="zha")
    sensor = _entity(hass, other, "binary_sensor", "s", "on")
    third = _device(hass, "Dritter", domain="zha")
    _entity(hass, third, "binary_sensor", "t", "on")
    setup.evaluate()
    await _set_options(hass, hass_ws_client, {"offline_after_integrations": {"zha": "off"}})
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/set_device_settings", "device_id": lamp.id, "offline": 30})
    assert (await client.receive_json())["result"] == {"offline": 30}
    await client.send_json({"id": 2, "type": f"{DOMAIN}/set_device_settings", "device_id": other.id, "offline": 10})
    assert (await client.receive_json())["success"]
    await client.send_json({"id": 3, "type": f"{DOMAIN}/set_device_settings", "device_id": third.id, "offline": "off"})
    assert (await client.receive_json())["success"]
    hass.states.async_set(light, "unavailable")
    hass.states.async_set(sensor, "unavailable")
    freezer.tick(timedelta(minutes=15))
    setup.evaluate()
    devices = {d["name"]: d for d in (await async_list_devices(hass, setup))["devices"]}
    # Lampe: 30 Min. (noch online); Sensor: 10 Min. trotz "off" der Integration (ausgefallen); Dritter: aus
    assert devices["Lampe"]["online"] is True and devices["Lampe"]["offline_after"] == 30 and devices["Lampe"]["offline_setting"] == 30
    assert devices["Sensor"]["online"] is False and devices["Sensor"]["offline_after"] == 10 and devices["Sensor"]["unmonitored"] is False
    assert devices["Dritter"]["unmonitored"] is True and devices["Dritter"]["offline_setting"] == "off"
    # Ohne Einstellung des Geräts: was gälte
    assert devices["Sensor"]["offline_default"] == {"minutes": "off", "integration": "zha", "global": 2}
    assert devices["Lampe"]["offline_default"] == {"minutes": 2, "integration": None, "global": 2}
    assert setup.events(other.id)[-1][1] == 0
    # Zurücksetzen: Lampe wieder nach der Integration (global 2 Min.)
    await client.send_json({"id": 4, "type": f"{DOMAIN}/reset_device_settings", "offline": [lamp.id, "gibtsnicht"]})
    assert (await client.receive_json())["result"]["offline"] == 1
    setup.evaluate()
    assert (await async_list_devices(hass, setup))["devices"][0]["offline_setting"] is None
    # Prüfung
    for i, bad in enumerate((0, 1441, True, "aus", 1.5), 10):
        await client.send_json({"id": i, "type": f"{DOMAIN}/set_device_settings", "device_id": lamp.id, "offline": bad})
        assert (await client.receive_json())["error"]["code"] == "invalid_format", bad


async def test_notify_delay_per_integration_and_device(hass: HomeAssistant, setup: AvailabilityLog, hass_ws_client) -> None:
    """"Erst melden nach" gibt es global, pro Integration und pro Gerät (seit 2.91.0): das Gerät geht vor, dann die Integration, dann global."""
    lamp = _device(hass, "Lampe")
    _entity(hass, lamp, "light", "l", "on")
    other = _device(hass, "Sensor", domain="zha")
    _entity(hass, other, "binary_sensor", "s", "on")
    setup.evaluate()
    assert (await _set_options(hass, hass_ws_client, {"notify_delay": 5}))["result"] == {"changed": True}
    assert (await _set_options(hass, hass_ws_client, {"notify_delay_integrations": {"zha": 20}}))["result"] == {"changed": True}
    devices = {d["name"]: d for d in (await async_list_devices(hass, setup))["devices"]}
    assert devices["Lampe"]["notify_delay"] == 5 and devices["Lampe"]["notify_delay_default"] == {"minutes": 5, "integration": None, "global": 5}
    assert devices["Sensor"]["notify_delay"] == 20 and devices["Sensor"]["notify_delay_default"] == {"minutes": 20, "integration": "zha", "global": 5}
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/set_device_settings", "device_id": other.id, "notify_delay": 30})
    assert (await client.receive_json())["result"] == {"notify_delay": 30}
    devices = {d["name"]: d for d in (await async_list_devices(hass, setup))["devices"]}
    assert devices["Sensor"]["notify_delay"] == 30 and devices["Sensor"]["notify_delay_setting"] == 30
    # Nie kürzer als "Ausgefallen nach" des Geräts: Fehler, nichts gespeichert
    await client.send_json({"id": 2, "type": f"{DOMAIN}/set_device_settings", "device_id": other.id, "offline": 60})
    assert (await client.receive_json())["error"]["code"] == "invalid_format"
    await client.send_json({"id": 3, "type": f"{DOMAIN}/set_device_settings", "device_id": lamp.id, "notify_delay": 1})
    assert (await client.receive_json())["error"]["code"] == "invalid_format"
    devices = {d["name"]: d for d in (await async_list_devices(hass, setup))["devices"]}
    assert devices["Sensor"]["offline_setting"] is None and devices["Lampe"]["notify_delay_setting"] is None
    # Gültige Werte; Prüfung der Form
    for i, bad in enumerate((0, 1441, True, "off", 1.5), 10):
        await client.send_json({"id": i, "type": f"{DOMAIN}/set_device_settings", "device_id": lamp.id, "notify_delay": bad})
        assert (await client.receive_json())["error"]["code"] == "invalid_format", bad
    # Zurücksetzen: das Gerät folgt wieder der Integration
    await client.send_json({"id": 40, "type": f"{DOMAIN}/reset_device_settings", "notify_delay": [other.id, "gibtsnicht"]})
    assert (await client.receive_json())["result"]["notify_delay"] == 1
    devices = {d["name"]: d for d in (await async_list_devices(hass, setup))["devices"]}
    assert devices["Sensor"]["notify_delay"] == 20 and devices["Sensor"]["notify_delay_setting"] is None


async def test_notify_delay_integration_is_checked(hass: HomeAssistant, setup: AvailabilityLog, hass_ws_client) -> None:
    """Eigenes "Erst melden nach" der Integration nie kürzer als ihr "Ausgefallen nach"; Form wie bei "Ausgefallen nach"."""
    for i, bad in enumerate(({"zha": 0}, {"zha": 1441}, {"zha": True}, {"zha": "off"}, {"Zha Böse": 5}, [], "x"), 1):
        client = await hass_ws_client(hass)
        await client.send_json({"id": i, "type": f"{DOMAIN}/set_options", "values": {"notify_delay_integrations": bad}})
        assert (await client.receive_json())["error"]["code"] == "invalid_format", bad
    await _set_options(hass, hass_ws_client, {"notify_delay": 10})
    # Ausgefallen nach 30 > Erst melden nach 20: Fehler, in beiden Richtungen der Änderung
    msg = await _set_options(hass, hass_ws_client, {"offline_after_integrations": {"zha": 30}, "notify_delay_integrations": {"zha": 20}})
    assert msg["error"]["code"] == "invalid_format" and "zha" in msg["error"]["message"]
    assert (await _set_options(hass, hass_ws_client, {"offline_after_integrations": {"zha": 30}}))["result"] == {"changed": True}
    msg = await _set_options(hass, hass_ws_client, {"notify_delay_integrations": {"zha": 20}})
    assert msg["error"]["code"] == "invalid_format"
    assert (await _set_options(hass, hass_ws_client, {"notify_delay_integrations": {"zha": 45}}))["result"] == {"changed": True}
    client = await hass_ws_client(hass)
    await client.send_json({"id": 30, "type": f"{DOMAIN}/get_options"})
    assert (await client.receive_json())["result"]["values"]["notify_delay_integrations"] == {"zha": 45}


async def test_notify_default_origin(hass: HomeAssistant, setup: AvailabilityLog, hass_ws_client) -> None:
    """Herkunft der Meldungen: Push und Anhaltend je Integration (für das Popup)."""
    lamp = _device(hass, "Lampe")
    _entity(hass, lamp, "light", "l", "on")
    await _set_options(hass, hass_ws_client, {"notify_service": "notify.handy", "notify_outage": True, "outage_persistent": True})
    default = (await async_list_devices(hass, setup))["devices"][0]["notify_default"]
    assert default == {"push": True, "persistent": True, "integration": None}
    await _set_options(hass, hass_ws_client, {"persistent_exclude_integrations": ["test"]})
    default = (await async_list_devices(hass, setup))["devices"][0]["notify_default"]
    assert default == {"push": True, "persistent": False, "integration": "test"}


async def test_offline_map_is_checked(hass: HomeAssistant, setup: AvailabilityLog, hass_ws_client) -> None:
    client = await hass_ws_client(hass)
    bad = ({"zha": 0}, {"zha": 1441}, {"zha": True}, {"Böse Domain": 20}, {"zha": "20"}, {"zha": "aus"}, ["zha"])
    for i, value in enumerate(bad, 1):
        await client.send_json({"id": i, "type": f"{DOMAIN}/set_options", "values": {"offline_after_integrations": value}})
        assert (await client.receive_json())["error"]["code"] == "invalid_format", value
    await client.send_json({"id": 20, "type": f"{DOMAIN}/set_options", "values": {"offline_after_integrations": {"zha": 1440, "hue": "OFF", "a": False}}})
    assert (await client.receive_json())["success"]
    await client.send_json({"id": 21, "type": f"{DOMAIN}/get_options"})
    assert (await client.receive_json())["result"]["values"]["offline_after_integrations"] == {"a": "off", "hue": "off", "zha": 1440}


async def test_flaky_outages_option(hass: HomeAssistant, setup: AvailabilityLog, hass_ws_client, freezer) -> None:
    lamp = _device(hass, "Lampe")
    light = _entity(hass, lamp, "light", "l", "on")
    setup.evaluate()
    for _ in range(2):
        hass.states.async_set(light, "unavailable")
        freezer.tick(timedelta(minutes=3))
        setup.evaluate()
        hass.states.async_set(light, "on")
        freezer.tick(timedelta(minutes=1))
        setup.evaluate()
    result = await async_list_devices(hass, setup)
    assert result["devices"][0]["avail24"]["outages"] == 2
    assert result["devices"][0]["flaky"] is False and result["flaky_outages"] == 3
    await _set_options(hass, hass_ws_client, {"flaky_outages": 2})
    result = await async_list_devices(hass, setup)
    assert result["devices"][0]["flaky"] is True and result["flaky_outages"] == 2


@pytest.mark.parametrize(("grace", "recorded"), [(0, True), (10, False)])
async def test_startup_grace_option(hass: HomeAssistant, setup: AvailabilityLog, hass_ws_client, freezer, grace: int, recorded: bool) -> None:
    await _set_options(hass, hass_ws_client, {"startup_grace": grace})
    setup._started = time.time()
    lamp = _device(hass, "Lampe")
    _entity(hass, lamp, "light", "l", "unavailable")
    freezer.tick(timedelta(minutes=7))
    setup.evaluate()
    # Ohne Anlaufphase gleich ein Ausfall, mit 10 Min. nach 7 Min. noch nicht.
    assert [e[1] for e in setup.events(lamp.id)] == ([0] if recorded else [])


async def test_service_and_disabled_devices(hass: HomeAssistant, setup: AvailabilityLog, hass_ws_client) -> None:
    sun = _device(hass, "Sonne", domain="sun", entry_type=dr.DeviceEntryType.SERVICE)
    _entity(hass, sun, "sensor", "elev", "12")
    old = _device(hass, "Alte Lampe", domain="hue")
    old_light = _entity(hass, old, "light", "l", "on")
    plug = _device(hass, "Steckdose")
    _entity(hass, plug, "switch", "s", "on")
    # Gerät deaktivieren: HA deaktiviert seine Entitäten mit und entfernt den Zustand.
    dr.async_get(hass).async_update_device(old.id, disabled_by=dr.DeviceEntryDisabler.USER)
    await hass.async_block_till_done()
    assert er.async_get(hass).async_get(old_light).disabled_by is er.RegistryEntryDisabler.DEVICE
    hass.states.async_remove(old_light)
    setup.evaluate()

    names = {d["name"] for d in (await async_list_devices(hass, setup))["devices"]}
    assert names == {"Steckdose"}

    await _set_options(hass, hass_ws_client, {"show_service_devices": True, "show_disabled_devices": True})
    setup.evaluate()
    devices = {d["name"]: d for d in (await async_list_devices(hass, setup))["devices"]}
    assert set(devices) == {"Steckdose", "Sonne", "Alte Lampe"}
    assert devices["Sonne"]["online"] is True and devices["Sonne"]["disabled"] is False
    assert devices["Alte Lampe"]["disabled"] is True and devices["Alte Lampe"]["online"] is None
    assert devices["Alte Lampe"]["type"] == "light"  # aus den deaktivierten Entitäten
    # Dienst-Geräte werden überwacht, deaktivierte nicht.
    assert [e[1] for e in setup.events(sun.id)] == [1]
    assert setup.events(old.id) == []

    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/get_options"})
    catalog = (await client.receive_json())["result"]["catalog"]
    assert {i["domain"] for i in catalog["integrations"]} == {"sun", "hue", "test"}
    # Popup: deaktivierte Entitäten werden gezeigt (ohne Zustand).
    await client.send_json({"id": 2, "type": f"{DOMAIN}/device", "device_id": old.id})
    detail = (await client.receive_json())["result"]
    assert [e["entity_id"] for e in detail["entities"]] == [old_light]
    assert detail["entities"][0]["state"] is None


async def test_number_options_are_checked(hass: HomeAssistant, setup: AvailabilityLog, hass_ws_client) -> None:
    # Seit 2.252.0 gilt global bis 24 Stunden (1440 Minuten), vorher 60 Minuten
    for value in (0, 1441, True, 2.5, "3", None):
        msg = await _set_options(hass, hass_ws_client, {"offline_after": value})
        assert msg["error"]["code"] == "invalid_format", value
    for value in (0, 1441):
        assert (await _set_options(hass, hass_ws_client, {"notify_delay": value}))["error"]["code"] == "invalid_format", value
    assert (await _set_options(hass, hass_ws_client, {"offline_after": 60, "startup_grace": 0}))["result"] == {"changed": True}
    assert (await _set_options(hass, hass_ws_client, {"offline_after": 1440, "notify_delay": 1440}))["result"] == {"changed": True}
    assert (await _set_options(hass, hass_ws_client, {"offline_after": 60, "notify_delay": 60}))["result"] == {"changed": True}
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert entry.options["offline_after"] == 60 and entry.options["startup_grace"] == 0
    # Ungültig gespeichert (von Hand): Standard statt Fehler.
    hass.config_entries.async_update_entry(entry, options={**entry.options, "flaky_outages": "viele", "offline_after": 9999})
    from custom_components.device_panel.options_api import current_values

    values = current_values(entry)
    assert values["flaky_outages"] == 3 and values["offline_after"] == 2


async def test_pulse_end_counts_down_device_in_restart_gap(hass: HomeAssistant, setup: AvailabilityLog, freezer) -> None:
    """Nach einem Neustart steht im Protokoll eine Lücke; ein laufender Ausfall zählt am rechten Rand trotzdem (sonst fällt die Kurve auf null)."""
    dev = _device(hass, "Türsensor")
    light = _entity(hass, dev, "light", "l", "on")
    setup.evaluate()
    hass.states.async_set(light, "unavailable")
    freezer.tick(timedelta(hours=3))
    now = time.time()
    # Protokoll wie nach dem Neustart: Ausfall, dann die Lücke vom Herunterfahren, ein neuer Ausfall folgt erst nach der Anlaufphase
    setup._events[dev.id] = [[now - 7200, 1], [now - 3600, 0], [now - 60, None]]
    assert setup.pulse(now)[-1] == 0
    assert setup.pulse(now, down_now={dev.id})[-1] == 1
    assert setup.pulse(now, only=set(), down_now={dev.id})[-1] == 0
    result = await async_list_devices(hass, setup)
    data = next(d for d in result["devices"] if d["id"] == dev.id)
    assert data["online"] is False and data["avail24"]["down"] is True
    assert result["pulse"][-1] == 1


async def test_battery_last_for_offline_device(hass: HomeAssistant, setup: AvailabilityLog, freezer) -> None:
    """Ausgefallen: der Batteriesensor meldet nichts, die Liste liefert den letzten Stand aus dem Verlauf (nur zur Anzeige, keine Warnung)."""
    from unittest.mock import AsyncMock, patch  # noqa: PLC0415

    dev = _device(hass, "Türsensor Batterie")
    light = _entity(hass, dev, "light", "l", "on")
    bat = _entity(hass, dev, "sensor", "b", "18", {"device_class": "battery", "unit_of_measurement": "%"}, original_device_class="battery")
    setup.evaluate()
    hass.states.async_set(light, "unavailable")
    hass.states.async_set(bat, "unavailable", {"device_class": "battery", "unit_of_measurement": "%"})
    freezer.tick(timedelta(hours=1))
    setup.evaluate()
    last = {"level": 18, "at": time.time() - 3600}
    with patch("custom_components.device_panel.devices.async_last_known", AsyncMock(return_value=last)) as mocked:
        result = await async_list_devices(hass, setup)
    data = next(d for d in result["devices"] if d["id"] == dev.id)
    assert data["online"] is False and data["has_battery"] is True
    assert data["battery"] is None and data["battery_last"] == last
    assert {call.args[1] for call in mocked.await_args_list} == {bat}
    # Zurück online: wieder der aktuelle Stand, kein alter Wert
    hass.states.async_set(light, "on")
    hass.states.async_set(bat, "17", {"device_class": "battery", "unit_of_measurement": "%"})
    freezer.tick(timedelta(minutes=1))
    setup.evaluate()
    with patch("custom_components.device_panel.devices.async_last_known", AsyncMock(return_value=last)) as mocked:
        result = await async_list_devices(hass, setup)
    data = next(d for d in result["devices"] if d["id"] == dev.id)
    assert data["battery"]["level"] == 17 and data["battery_last"] is None
    mocked.assert_not_awaited()


async def test_async_last_known_reads_last_numeric_value(hass: HomeAssistant) -> None:
    """Der letzte Zahlenwert des Verlaufs gilt; Abfragen werden kurz zwischengespeichert; ohne Wert oder bei Fehler None."""
    from unittest.mock import patch  # noqa: PLC0415

    from custom_components.device_panel import battery_history  # noqa: PLC0415

    now = time.time()
    calls = []

    class FakeInstance:
        async def async_add_executor_job(self, func, *args):
            calls.append(args[1])
            return func(*args)

    with (
        patch("homeassistant.components.recorder.get_instance", return_value=FakeInstance()),
        patch.object(battery_history, "_history", return_value=[(now - 7200, 40.0), (now - 3600, 22.4)]),
    ):
        first = await battery_history.async_last_known(hass, "sensor.bat", now)
        again = await battery_history.async_last_known(hass, "sensor.bat", now + 60)
    assert first == {"level": 22, "at": now - 3600} == again
    assert calls == ["sensor.bat"]
    with (
        patch("homeassistant.components.recorder.get_instance", return_value=FakeInstance()),
        patch.object(battery_history, "_history", return_value=[]),
    ):
        assert await battery_history.async_last_known(hass, "sensor.leer", now) is None
    with patch("homeassistant.components.recorder.get_instance", side_effect=RuntimeError("kein Recorder")):
        assert await battery_history.async_last_known(hass, "sensor.fehler", now) is None
