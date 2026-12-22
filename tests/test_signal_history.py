"""Empfangsverlauf (signal_history.py, seit 0.24.0): eigene Aufzeichnung und Recorder."""

from __future__ import annotations

import copy
import random
import time
from datetime import timedelta
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.recorder.common import async_wait_recording_done

from custom_components.device_panel import signal_history
from custom_components.device_panel.const import DATA_AVAILABILITY, DATA_SIGNAL, DOMAIN
from custom_components.device_panel.signal_history import BLOCK_SECONDS, HOUR_SECONDS, SignalLog


# --- eigene Aufzeichnung, reine Rechnung ---------------------------------------


def _full_prune(log: SignalLog, now: float) -> dict[str, Any]:
    """Massstab: dieselben Regeln ohne Abkürzung, jede Liste ganz gefiltert (Aufbewahrung 365 Tage)."""
    want = copy.deepcopy({"kind": log._kind, "blocks": log._blocks, "hours": log._hours, "days": log._days, "via": log._via, "via_names": log._via_names})
    keep = 365 * 86400
    want["blocks"] = {d: k for d, rows in want["blocks"].items() if (k := [b for b in rows if b[0] >= now - signal_history.KEEP_BLOCKS])}
    cut = now - signal_history.KEEP_HOURS
    cut -= cut % 86400
    for dev, rows in list(want["hours"].items()):
        if old := [b for b in rows if b[0] < cut]:
            have = {r[0] for r in want["days"].get(dev, [])}
            want["days"][dev] = sorted(want["days"].get(dev, []) + [r for r in signal_history._daily(old) if r[0] not in have])
    want["hours"] = {d: k for d, rows in want["hours"].items() if (k := [b for b in rows if b[0] >= cut])}
    want["days"] = {d: k for d, rows in want["days"].items() if (k := [b for b in rows if b[0] + 86400 > now - keep])}
    via = {}
    for dev, events in want["via"].items():
        kept = [e for e in events if e[0] >= now - keep]
        older = [e for e in events if e[0] < now - keep]
        kept = older[-1:] + kept
        while kept and kept[0][1] is None:
            kept.pop(0)
        if kept:
            via[dev] = kept
    want["via"] = via
    used = {e[1] for events in via.values() for e in events if e[1]}
    want["via_names"] = {k: v for k, v in want["via_names"].items() if k in used}
    want["kind"] = {d: k for d, k in want["kind"].items() if d in want["blocks"] or d in want["hours"] or d in want["days"]}
    return want


def test_prune_skips_what_has_not_expired_with_the_same_result(hass: HomeAssistant) -> None:
    """Abgelaufenes fällt genau wie beim vollen Durchgang weg (Zufallsdaten); was nicht abgelaufen ist, wird nicht neu gebaut."""
    rnd = random.Random(5)
    base = 1_800_000_000.0
    for run in range(12):
        log = SignalLog(hass)
        for n in range(4):
            count, start = rnd.randint(1, 200), base - rnd.randint(0, 400) * 86400
            log._blocks[f"d{n}"] = [[start + i * 300, -70.0, -80.0, -60.0] for i in range(count)]
            log._hours[f"d{n}"] = [[start - start % 3600 + i * 3600, -70.0, -80.0, -60.0] for i in range(count)]
            log._via[f"d{n}"] = [[start + i * 7200, rnd.choice(["x", "y", "z", None])] for i in range(count)]
            log._kind[f"d{n}"] = "dbm"
        log._via_names = {"x": "X", "y": "Y", "z": "Z", "alt": "ungenutzt"}
        now = base
        for step in range(30):
            if step == 20:
                log.forget("d0")  # seine Empfänger können damit ungenutzt sein
            if run % 3:
                log._trimmed_at = now  # ohne den stündlichen vollen Durchgang: nur die Abkürzung entscheidet
            want = _full_prune(log, now)
            log.prune(now)
            assert {k: v for k, v in log.data().items() if k in want} == want, step
            now += rnd.choice([60, 3600, 90000, 20 * 86400])
    log = SignalLog(hass)
    log._blocks["a"], log._hours["a"] = [[base - 600, -70.0, -80.0, -60.0]], [[base - 7200, -70.0, -80.0, -60.0]]
    log._days["a"], log._via["a"], log._kind["a"] = [[base - 50 * 86400, -70.0, -80.0, -60.0]], [[base - 900, "x"]], "dbm"
    log.prune(base)
    stores = (log._blocks, log._hours, log._days, log._via)
    same = [store["a"] for store in stores]
    log.prune(base + 60)
    assert all(store["a"] is rows for store, rows in zip(stores, same, strict=True))


def test_a_clock_set_back_does_not_stop_the_hourly_clean_up(hass: HomeAssistant) -> None:
    """Uhr beim Laden drei Tage voraus, dann richtig gestellt: Abgelaufenes fällt trotz des Blocks aus der Zukunft am Anfang stündlich weg."""
    log = SignalLog(hass)
    base = 1_800_000_000.0
    ahead = base + 3 * 86400
    log.load({"kind": {"a": "dbm"}, "blocks": {"a": [[ahead - 300, -70.0, -80.0, -60.0]]}}, ahead)
    now = base
    for _ in range(3 * 288):
        log.record("a", "dbm", -70.0, now)
        log.prune(now)
        now += BLOCK_SECONDS
    assert all(b[0] >= now - signal_history.KEEP_BLOCKS - 2 * HOUR_SECONDS for b in log._blocks["a"])


def test_the_size_is_checked_once_an_hour(hass: HomeAssistant) -> None:
    """Die teure Grössenprüfung: einmal beim Laden, dann stündlich, nach einem Rücksprung der Uhr ein einziges Mal zusätzlich."""
    log = SignalLog(hass)
    base = 1_800_000_000.0
    with patch.object(SignalLog, "_trim") as trim:
        log.load({}, base)
        for minute in range(1, 180):
            log.prune(base + minute * 60)
        assert trim.call_count == 3
        for minute in range(1, 60):
            log.prune(base - 86400 + minute * 60)
        assert trim.call_count == 4


def test_blocks_hours_and_gaps(hass: HomeAssistant) -> None:
    log = SignalLog(hass)
    t0 = 1_800_000_000 - (1_800_000_000 % HOUR_SECONDS)
    # Eine Stunde lang jede Minute; in Block 3 ein Ausreisser nach unten.
    for minute in range(60):
        value = -95 if minute == 17 else -70 - (minute % 3)
        log.record("a", "dbm", value, t0 + minute * 60)
    # Danach 2 Std. nichts (ausser Reichweite), dann wieder.
    log.record("a", "dbm", -60, t0 + 3 * HOUR_SECONDS + 30)
    now = t0 + 3 * HOUR_SECONDS + 90
    log.prune(now)
    day, bucket = log.history("a", "24h", now)
    assert bucket == BLOCK_SECONDS
    assert len(day) == 13  # 12 Blöcke der ersten Stunde, dazu der laufende
    third = day[3]
    assert third[0] == t0 + 15 * 60 and third[2] == -95 and third[1] == -71
    assert day[-1] == [t0 + 3 * HOUR_SECONDS, -60, -60, -60]
    week, bucket = log.history("a", "7d", now)
    assert bucket == HOUR_SECONDS and [h[0] for h in week] == [t0, t0 + 3 * HOUR_SECONDS]
    assert week[0][2] == -95 and week[0][3] == -70
    assert log.first("a") == t0
    # Unplausible Werte zählen nicht; andere Art beginnt neu.
    log.record("a", "dbm", 0, now + 10)
    assert log.history("a", "24h", now + 10)[0][-1] == [t0 + 3 * HOUR_SECONDS, -60, -60, -60]
    log.record("a", "lqi", 120, now + 20)
    assert log.kind("a") == "lqi" and len(log.history("a", "24h", now + 20)[0]) == 1
    # Nach 31 Tagen sind die Stunden weg; seit 2.119.0 bleibt der Tag als Tageswert (Aufbewahrung 365 Tage), die Art auch.
    log.prune(now + 32 * 86400)
    assert log.history("a", "30d", now + 32 * 86400)[0] == [] and log.kind("a") == "lqi"
    assert len(log.history("a", "365d", now + 32 * 86400)[0]) == 1
    # Nach einem Jahr ist alles weg, die Art auch.
    log.prune(now + 367 * 86400)
    assert log.history("a", "365d", now + 367 * 86400)[0] == [] and log.kind("a") is None


def test_load_survives_restart(hass: HomeAssistant) -> None:
    log = SignalLog(hass)
    t0 = 1_800_000_000 - (1_800_000_000 % HOUR_SECONDS)
    for minute in range(12):
        log.record("b", "lqi", 100 + minute, t0 + minute * 60)
    data = log.data()
    again = SignalLog(hass)
    again.load(data, t0 + 12 * 60 + 5)
    blocks, _bucket = again.history("b", "24h", t0 + 12 * 60 + 5)
    assert [b[0] for b in blocks] == [t0, t0 + 300, t0 + 600]
    assert again.kind("b") == "lqi"
    # Kaputtes bleibt draussen
    broken = SignalLog(hass)
    broken.load({"kind": {"x": "foo"}, "blocks": {"x": [[1, 2]]}, "open": {"x": "nein"}}, t0)
    assert broken.history("x", "24h", t0)[0] == [] and broken.kind("x") is None


# --- mit Home Assistant -------------------------------------------------------


@pytest.fixture
def mock_recorder_before_hass(async_test_recorder) -> None:
    """Recorder-Datenbank vor hass vorbereiten (wie in test_battery_history.py)."""


async def _setup(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="Device Panel")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    hass.data[DATA_AVAILABILITY]._started = time.time() - 3600
    return entry


async def _ws(client, msg_id: int, **msg: Any) -> dict[str, Any]:
    await client.send_json({"id": msg_id, **msg})
    return await client.receive_json()


async def test_logs_only_online_devices_without_sensor(hass: HomeAssistant, hass_ws_client, monkeypatch, freezer) -> None:
    # Kurz nach Beginn eines 5-Minuten-Blocks: die drei Messungen landen
    # sicher im selben Block (sonst hing der Test von der Uhrzeit ab).
    freezer.move_to(dt_util.utc_from_timestamp(time.time() // BLOCK_SECONDS * BLOCK_SECONDS + 10))
    await _setup(hass)
    source = MockConfigEntry(domain="test")
    source.add_to_hass(hass)
    reg = dr.async_get(hass)
    stick = reg.async_get_or_create(config_entry_id=source.entry_id, identifiers={("test", "stick")}, name="Kontakt")
    lamp = reg.async_get_or_create(config_entry_id=source.entry_id, identifiers={("test", "lamp")}, name="Lampe")
    contact = er.async_get(hass).async_get_or_create("binary_sensor", "test", "stick-c", device_id=stick.id)
    light = er.async_get(hass).async_get_or_create("light", "test", "lamp-l", device_id=lamp.id)
    hass.states.async_set(contact.entity_id, "off")
    hass.states.async_set(light.entity_id, "on")
    # Wie ZHA: Wert direkt aus der Integration, kein Sensor.
    values = {stick.id: -72, lamp.id: None}

    def fake_source(_hass, device, _entries, _domains, smooth=True):
        value = values.get(device.id)
        return ({"kind": "dbm", "value": value} if value is not None else None), None, ("zha" if value is not None else None)

    monkeypatch.setattr(signal_history, "signal_source", fake_source)
    hass.data[DATA_AVAILABILITY].evaluate()
    log: SignalLog = hass.data[DATA_SIGNAL]
    for value in (-72, -74, -70):
        values[stick.id] = value
        log.sample()
        freezer.tick(timedelta(minutes=1))
    assert log.kind(stick.id) == "dbm" and log.kind(lamp.id) is None
    # Ausgefallen: keine Messung, obwohl ZHA den alten Wert noch kennt.
    hass.states.async_set(contact.entity_id, STATE_UNAVAILABLE)
    freezer.tick(timedelta(minutes=5))
    hass.data[DATA_AVAILABILITY].evaluate()
    values[stick.id] = -99
    log.sample()
    blocks, _bucket = log.history(stick.id, "24h")
    assert all(b[2] > -99 for b in blocks) and blocks[0][1] == -72
    # Abfrage wie im Panel: Quelle "log", Mitte der Blöcke, Art aus der Aufzeichnung
    client = await hass_ws_client(hass)
    res = (await _ws(client, 1, type=f"{DOMAIN}/signal_history", device_id=stick.id, range="24h"))["result"]
    assert res["source"] == "log" and res["kind"] == "dbm" and res["bucket"] == BLOCK_SECONDS
    assert res["points"][0][1:] == [-72, -74, -70]
    assert res["points"][0][0] % BLOCK_SECONDS == BLOCK_SECONDS / 2
    # Ohne Empfang überhaupt: leer, ohne Fehler
    res = (await _ws(client, 2, type=f"{DOMAIN}/signal_history", device_id=lamp.id))["result"]
    assert res["source"] == "none" and res["points"] == [] and res["kind"] is None
    assert (await _ws(client, 3, type=f"{DOMAIN}/signal_history", device_id="weg"))["error"]["code"] == "not_found"
    assert (await _ws(client, 4, type=f"{DOMAIN}/signal_history", device_id=stick.id, range="1y"))["error"]["code"] == "invalid_format"


async def test_sensor_from_recorder(recorder_mock, hass: HomeAssistant, hass_ws_client, freezer) -> None:
    source = MockConfigEntry(domain="test")
    source.add_to_hass(hass)
    dev = dr.async_get(hass).async_get_or_create(config_entry_id=source.entry_id, identifiers={("test", "plug")}, name="Steckdose")
    sensor = er.async_get(hass).async_get_or_create(
        "sensor", "test", "plug-rssi", device_id=dev.id, original_device_class="signal_strength", unit_of_measurement="dBm"
    )
    attrs = {"device_class": "signal_strength", "unit_of_measurement": "dBm"}
    now = dt_util.utcnow()
    for at, value in ((now - timedelta(days=2), "-60"), (now - timedelta(hours=20), "-75"), (now - timedelta(hours=3), "0"), (now - timedelta(hours=2), "-82")):
        freezer.move_to(at)
        hass.states.async_set(sensor.entity_id, value, attrs)
        await async_wait_recording_done(hass)
    freezer.move_to(now)
    await _setup(hass)
    client = await hass_ws_client(hass)
    day = (await _ws(client, 1, type=f"{DOMAIN}/signal_history", device_id=dev.id, range="24h"))["result"]
    assert day["source"] == "history" and day["kind"] == "dbm" and day["entity_id"] == sensor.entity_id
    # Stand zu Beginn, Wechsel, 0 dBm verworfen, jetzt
    assert [v for _t, v in day["points"]] == [-60, -75, -82, -82] and day["current"] == -82
    # Ausgefallen: Sensor ohne Wert, der Verlauf bleibt erreichbar
    hass.states.async_set(sensor.entity_id, STATE_UNAVAILABLE, attrs)
    await async_wait_recording_done(hass)
    week = (await _ws(client, 2, type=f"{DOMAIN}/signal_history", device_id=dev.id, range="7d"))["result"]
    assert week["source"] == "history" and week["current"] is None and [v for _t, v in week["points"]] == [-60, -75, -82]


# --- Fehlerbericht 0.26.0: Verlauf zeigte nur "jetzt" ---------------------------


def test_held_value_since_last_change(hass: HomeAssistant) -> None:
    from homeassistant.core import State

    from custom_components.device_panel.battery_history import held

    now = 1_800_000_000.0
    start = now - 86400
    parse = signal_history.parser("dbm")
    # Seit 3 Tagen gleich, Recorder ohne Zeile im Zeitraum: Linie über alles.
    old = State("sensor.x", "-49", last_changed=dt_util.utc_from_timestamp(now - 3 * 86400))
    points, steady = held([], old, parse, start, now)
    assert points == [(start, -49.0), (now, -49.0)] and steady == now - 3 * 86400
    # Seit 2 Std.: ab dort; die letzte Änderung fehlt im Recorder noch.
    recent = State("sensor.x", "-60", last_changed=dt_util.utc_from_timestamp(now - 7200))
    points, steady = held([(start, -70.0)], recent, parse, start, now)
    assert points == [(start, -70.0), (now - 7200, -60.0), (now, -60.0)] and steady is None
    # Recorder hat die Änderung: nur bis jetzt verlängern.
    points, _ = held([(start, -70.0), (now - 7200, -60.0)], recent, parse, start, now)
    assert points == [(start, -70.0), (now - 7200, -60.0), (now, -60.0)]
    # Kein brauchbarer Wert (ausgefallen): nichts ergänzen.
    gone = State("sensor.x", STATE_UNAVAILABLE)
    assert held([], gone, parse, start, now) == ([], None)


async def test_recorder_without_rows_draws_steady_line(recorder_mock, hass: HomeAssistant, hass_ws_client, monkeypatch, freezer) -> None:
    source = MockConfigEntry(domain="test")
    source.add_to_hass(hass)
    dev = dr.async_get(hass).async_get_or_create(config_entry_id=source.entry_id, identifiers={("test", "presence")}, name="Anwesenheit")
    sensor = er.async_get(hass).async_get_or_create(
        "sensor", "test", "presence-rssi", device_id=dev.id, original_device_class="signal_strength", unit_of_measurement="dBm"
    )
    now = dt_util.utcnow()
    freezer.move_to(now - timedelta(days=3))
    hass.states.async_set(sensor.entity_id, "-49", {"device_class": "signal_strength", "unit_of_measurement": "dBm"})
    await async_wait_recording_done(hass)
    freezer.move_to(now)
    await _setup(hass)
    # Wie beim Nutzer: der Recorder liefert im Zeitraum nichts (Wert seit
    # Langem gleich, Stand zu Beginn schon gelöscht).
    monkeypatch.setattr(signal_history, "_history", lambda *_a, **_k: [])
    client = await hass_ws_client(hass)
    res = (await _ws(client, 1, type=f"{DOMAIN}/signal_history", device_id=dev.id, range="24h"))["result"]
    assert res["source"] == "history" and res["reason"] is None
    assert [v for _t, v in res["points"]] == [-49, -49] and abs(res["points"][0][0] - res["start"]) < 0.1
    assert abs(res["steady_since"] - (now - timedelta(days=3)).timestamp()) < 1


@pytest.mark.parametrize("recorder_config", [{"exclude": {"entity_globs": ["sensor.*_rssi"]}}])
async def test_sensor_excluded_from_recorder_is_logged(recorder_mock, hass: HomeAssistant, hass_ws_client) -> None:
    source = MockConfigEntry(domain="test")
    source.add_to_hass(hass)
    reg = dr.async_get(hass)
    dev = reg.async_get_or_create(config_entry_id=source.entry_id, identifiers={("test", "esp")}, name="Dusche")
    other = reg.async_get_or_create(config_entry_id=source.entry_id, identifiers={("test", "esp2")}, name="Küche")
    attrs = {"device_class": "signal_strength", "unit_of_measurement": "dBm"}
    excluded = er.async_get(hass).async_get_or_create(
        "sensor", "test", "esp-rssi", device_id=dev.id, suggested_object_id="dusche_rssi", original_device_class="signal_strength", unit_of_measurement="dBm"
    )
    kept = er.async_get(hass).async_get_or_create(
        "sensor", "test", "esp2-wifi", device_id=other.id, suggested_object_id="kueche_wifi", original_device_class="signal_strength", unit_of_measurement="dBm"
    )
    assert excluded.entity_id == "sensor.dusche_rssi"
    hass.states.async_set(excluded.entity_id, "-52", attrs)
    hass.states.async_set(kept.entity_id, "-60", attrs)
    await async_wait_recording_done(hass)
    await _setup(hass)
    assert not signal_history.recorded(hass, excluded.entity_id) and signal_history.recorded(hass, kept.entity_id)
    hass.data[DATA_AVAILABILITY].evaluate()
    client = await hass_ws_client(hass)
    # Noch nichts aufgezeichnet: Hinweis, warum, und keine Recorder-Punkte
    res = (await _ws(client, 1, type=f"{DOMAIN}/signal_history", device_id=dev.id, range="24h"))["result"]
    assert res["reason"] == "not_recorded" and res["source"] == "none" and res["bucket"] == BLOCK_SECONDS
    assert res["entity_id"] == excluded.entity_id
    # Das Panel zeichnet nur den ausgeschlossenen Sensor auf, nicht den anderen
    log: SignalLog = hass.data[DATA_SIGNAL]
    log.sample()
    assert log.kind(dev.id) == "dbm" and log.kind(other.id) is None
    res = (await _ws(client, 2, type=f"{DOMAIN}/signal_history", device_id=dev.id, range="24h"))["result"]
    assert res["source"] == "log" and res["reason"] == "not_recorded" and res["points"][0][1] == -52
    res = (await _ws(client, 3, type=f"{DOMAIN}/signal_history", device_id=other.id, range="24h"))["result"]
    assert res["source"] == "history" and res["reason"] is None


async def test_listeners_websocket(hass: HomeAssistant, hass_ws_client, monkeypatch) -> None:
    """Live-Zeile (2.109.0): eigener Abruf ohne Verlauf; das Ergebnis des Verlaufs trägt die Zeile ebenfalls mit."""
    await _setup(hass)
    source = MockConfigEntry(domain="test")
    source.add_to_hass(hass)
    dev = dr.async_get(hass).async_get_or_create(config_entry_id=source.entry_id, identifiers={("test", "ble")}, name="Sensor")
    rows = [{"name": "Shelly", "rssi": -76, "age": 8, "used": True}]
    monkeypatch.setattr(signal_history, "ble_listeners", lambda _hass, _device: rows)
    client = await hass_ws_client(hass)
    assert (await _ws(client, 1, type=f"{DOMAIN}/signal_listeners", device_id=dev.id))["result"] == {"listeners": rows}
    assert (await _ws(client, 2, type=f"{DOMAIN}/signal_history", device_id=dev.id))["result"]["listeners"] == rows
    assert (await _ws(client, 3, type=f"{DOMAIN}/signal_listeners", device_id="weg"))["error"]["code"] == "not_found"


# --- Glättung (2.111.0): Median der letzten Minuten statt Einzelwert ---------------------------------------------


def test_steady_median_of_recent_measurements(hass: HomeAssistant) -> None:
    log = SignalLog(hass)
    t0 = 1_800_000_000.0
    sig = lambda v: {"kind": "dbm", "value": v}  # noqa: E731
    # Zu wenige Messungen: der Einzelwert gilt
    log.record("a", "dbm", -75, t0)
    log.record("a", "dbm", -76, t0 + 60)
    assert log.steady("a", sig(-97), t0 + 90) == sig(-97)
    # Ab drei Messungen: Median aus den Messungen und dem aktuellen Wert, der Einzelwert bleibt als "live"
    log.record("a", "dbm", -74, t0 + 120)
    assert log.steady("a", sig(-97), t0 + 150) == {"kind": "dbm", "value": -76, "live": -97}  # Median von -75, -76, -74, -97 = -75.5
    # Entspricht der Median dem Wert: unverändert (kein "live")
    assert log.steady("a", sig(-75), t0 + 150) == sig(-75)
    # Ein einzelner Ausreisser nach unten macht ein Gerät nicht schwach (Schwelle -80)
    assert log.steady("a", sig(-100), t0 + 150)["value"] > -80
    # Anhaltend schwach: nach ein paar Minuten gilt es
    for minute in range(3, 8):
        log.record("a", "dbm", -95, t0 + minute * 60)
    assert log.steady("a", sig(-96), t0 + 7 * 60 + 30)["value"] <= -90
    # Die Messungen verfallen nach 5 Minuten; danach wieder der Einzelwert
    assert log.steady("a", sig(-60), t0 + 3600) == sig(-60)


def test_steady_resets_on_gap_kind_change_and_forget(hass: HomeAssistant) -> None:
    log = SignalLog(hass)
    t0 = 1_800_000_000.0
    for minute in range(4):
        log.record("a", "dbm", -70, t0 + minute * 60)
    assert log.steady("a", {"kind": "dbm", "value": -95}, t0 + 200)["value"] == -70
    # Andere Art: keine Mischung von dBm und LQI
    assert log.steady("a", {"kind": "lqi", "value": 30}, t0 + 200) == {"kind": "lqi", "value": 30}
    # Lücke (ausgefallen, nicht empfangen): die Glättung beginnt danach neu
    log.note_gap("a", t0 + 210)
    assert log.steady("a", {"kind": "dbm", "value": -95}, t0 + 220) == {"kind": "dbm", "value": -95}
    for minute in range(4):
        log.record("a", "dbm", -70, t0 + 300 + minute * 60)
    log.forget("a")
    assert log.steady("a", {"kind": "dbm", "value": -95}, t0 + 600) == {"kind": "dbm", "value": -95}


async def test_signal_source_smooths_list_but_log_reads_raw(hass: HomeAssistant, hass_ws_client, monkeypatch) -> None:
    from custom_components.device_panel import devices

    await _setup(hass)
    source = MockConfigEntry(domain="test")
    source.add_to_hass(hass)
    dev = dr.async_get(hass).async_get_or_create(config_entry_id=source.entry_id, identifiers={("test", "ble")}, name="Sensor")
    monkeypatch.setattr(devices, "_ble_signal", lambda _hass, _addr: ({"kind": "dbm", "value": -97}, "Storen Küche"))
    dr.async_get(hass).async_update_device(dev.id, merge_connections={(dr.CONNECTION_BLUETOOTH, "AA:BB:CC:DD:EE:FF")})
    dev = dr.async_get(hass).async_get_device(identifiers={("test", "ble")})
    log: SignalLog = hass.data[DATA_SIGNAL]
    now = time.time()
    for minute in range(4):
        log.record(dev.id, "dbm", -74, now - 240 + minute * 60)
    smooth, _via, src = devices.signal_source(hass, dev, [], {"test"})
    raw, _via, _src = devices.signal_source(hass, dev, [], {"test"}, smooth=False)
    assert src == "ble" and raw == {"kind": "dbm", "value": -97}
    assert smooth["value"] == -74 and smooth["live"] == -97
    client = await hass_ws_client(hass)
    res = (await _ws(client, 1, type=f"{DOMAIN}/signal_history", device_id=dev.id))["result"]
    assert res["current"] == -74 and res["smoothed"] is True


def test_watch_writes_weak_and_ok_events_after_two_checks(hass: HomeAssistant) -> None:
    """2.120.0: Wechsel schwach/in Ordnung kommen ins Log (Kategorie "signal", mit Gerät), erst nach zwei gleichen Prüfungen; der erste Stand ist kein Ereignis."""
    from custom_components.device_panel import activity

    log = SignalLog(hass)

    def device(value: float, **extra: Any) -> dict[str, Any]:
        return {"id": "a", "name": "Steckdose", "online": True, "signal": {"kind": "dbm", "value": value}, **extra}

    def events() -> list[dict[str, Any]]:
        return [e for e in activity.get(hass).entries if e["cat"] == "signal"]

    log.watch([device(-70)])  # erster Stand: kein Ereignis
    log.watch([device(-85)])  # erste Abweichung: noch nicht
    assert not events()
    log.watch([device(-70)])  # zurück: die Abweichung verfällt
    log.watch([device(-85)])
    assert not events()
    log.watch([device(-86)])  # zweite Prüfung hintereinander: Ereignis
    assert [e["text"] for e in events()] == ["Empfang schwach: -86 dBm"] or [e["text"] for e in events()] == ["reception weak: -86 dBm"]
    first = events()[0]
    assert first["device_id"] == "a" and first["title"] == "Steckdose" and first["level"] == "warning" and "-80 dBm" in first["detail"]
    log.watch([device(-86)])  # gleicher Stand: nichts Neues
    assert len(events()) == 1
    # ausgefallen: Stand bleibt, kein Ereignis
    log.watch([device(-60, online=False)])
    log.watch([device(-60, online=False)])
    assert len(events()) == 1
    log.watch([device(-60)])
    log.watch([device(-60)])
    assert len(events()) == 2 and events()[1]["level"] == "info"
    # eigene Schwelle des Geräts und "off": Wert -85 ist bei Schwelle -90 nicht schwach, bei "off" nie
    log.watch([device(-85, signal_setting=-90)])
    log.watch([device(-95, signal_setting="off")])
    assert len(events()) == 2
    # LQI mit Standard (60 und darunter)
    log.watch([{"id": "b", "name": "Lampe", "online": True, "signal": {"kind": "lqi", "value": 120}}])
    log.watch([{"id": "b", "name": "Lampe", "online": True, "signal": {"kind": "lqi", "value": 55}}] * 1)
    log.watch([{"id": "b", "name": "Lampe", "online": True, "signal": {"kind": "lqi", "value": 55}}])
    assert len(events()) == 3 and "LQI 55" in events()[2]["text"] and "LQI 60" in events()[2]["detail"]
