"""Weniger Rechnen und Schreiben (2.268.0): geteilte Geräteliste, Verläufe in zwei Dateien, Obergrenze für den Weg des Empfangs. Das Ergebnis bleibt dasselbe."""

from __future__ import annotations

import asyncio
import random
import time
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant

from custom_components.device_panel import availability, devices, signal_history
from custom_components.device_panel.availability import ALIVE_KEY, OFFLINE, ONLINE, AvailabilityLog, segments, strip
from custom_components.device_panel.availability import STORAGE_KEY as AVAIL_KEY
from custom_components.device_panel.const import DATA_AVAILABILITY, DATA_MAGIC, DOMAIN
from custom_components.device_panel.signal_history import DAY_SECONDS, HOUR_SECONDS, KEEP_HOURS, RECENT_KEY, VIA_FINE, VIA_MAX, SignalLog, thin_via
from custom_components.device_panel.signal_history import STORAGE_KEY as SIGNAL_KEY

from .test_magic import _rule, _sensor
from .test_outage_notify import _device, _entity, setup  # noqa: F401, F811  (Fixture "setup")

NOW = 1_800_000_000.0


# --- Geteilte Geräteliste ---------------------------------------------------------


async def test_the_list_is_shared_for_a_few_seconds(hass: HomeAssistant, setup) -> None:  # noqa: F811
    hass.data.pop(devices.DATA_LIST, None)
    real, runs = devices.async_list_devices, []

    async def counted(*args: Any) -> dict[str, Any]:
        runs.append(1)
        await asyncio.sleep(0)
        return await real(*args)

    with patch.object(devices, "async_list_devices", counted):
        first, second, third = await asyncio.gather(*(devices.async_shared_list(hass) for _ in range(3)))
        assert first is second is third and len(runs) == 1
        assert await devices.async_shared_list(hass) is first and len(runs) == 1
        at, task = hass.data[devices.DATA_LIST]
        hass.data[devices.DATA_LIST] = (at - devices.LIST_SHARE_S - 1, task)
        assert await devices.async_shared_list(hass) is not first and len(runs) == 2


async def test_one_caller_giving_up_or_an_error_does_not_hurt_the_others(hass: HomeAssistant, setup) -> None:  # noqa: F811
    hass.data.pop(devices.DATA_LIST, None)
    gate = asyncio.Event()

    async def slow(*_args: Any) -> dict[str, Any]:
        await gate.wait()
        return {"devices": []}

    async def broken(*_args: Any) -> dict[str, Any]:
        raise ValueError("kaputt")

    with patch.object(devices, "async_list_devices", slow):
        gone, stays = (hass.async_create_task(devices.async_shared_list(hass)) for _ in range(2))
        await asyncio.sleep(0)
        gone.cancel()
        await asyncio.sleep(0)
        gate.set()
        assert await stays == {"devices": []} and gone.cancelled()
    hass.data.pop(devices.DATA_LIST)
    with patch.object(devices, "async_list_devices", broken), pytest.raises(ValueError):
        await devices.async_shared_list(hass)
    # Der Fehler wird nicht gemerkt
    assert "devices" in await devices.async_shared_list(hass)


async def test_the_panel_gets_the_present_state_after_a_change(hass: HomeAssistant, setup, hass_ws_client) -> None:  # noqa: F811
    lamp = _device(hass, "Lampe")
    _entity(hass, lamp, "light", "l", "on")
    client = await hass_ws_client(hass)

    async def names(**extra: Any) -> tuple[list[str], dict[str, Any]]:
        await client.send_json_auto_id({"type": f"{DOMAIN}/list_devices", **extra})
        result = (await client.receive_json())["result"]
        return [d["name"] for d in result["devices"]], result

    hass.data.pop(devices.DATA_LIST, None)
    assert (await names(shared=True))[0] == ["Lampe"]
    plug = _device(hass, "Stecker")
    _entity(hass, plug, "switch", "s", "on")
    # Im Takt: höchstens 5 Sekunden alt, mit der Uhrzeit von jetzt; ohne "shared" (nach einer Änderung, ältere Panel-Fassung) der Stand von jetzt
    shared, result = await names(shared=True)
    assert shared == ["Lampe"] and "updates" in result and "health" in result
    assert sorted((await names())[0]) == ["Lampe", "Stecker"]
    kept = await devices.async_shared_list(hass)
    assert "updates" not in kept and kept["now"] < result["now"]


# --- Rechnung der letzten 24 Stunden --------------------------------------------------


def _strip_before(segs: list[list[Any]], start: float, end: float, buckets: int) -> list[int]:
    """Die Fassung bis 2.267.2: jeder Balken geht alle Abschnitte durch."""
    size = (end - start) / buckets
    out = []
    for i in range(buckets):
        a, b = start + i * size, start + (i + 1) * size
        off = none = 0.0
        for sa, sb, st in segs:
            overlap = min(b, sb) - max(a, sa)
            if overlap <= 0:
                continue
            if st == OFFLINE:
                off += overlap
            elif st is None:
                none += overlap
        out.append(1 if off > 0 else 2 if none > size / 2 else 0)
    return out


async def test_one_pass_gives_the_same_day_as_the_single_steps(hass: HomeAssistant) -> None:
    rnd = random.Random(7)
    log = AvailabilityLog(hass)
    for n in range(300):
        at = NOW - rnd.choice([3600, 86400, 3 * 86400])
        events: list[list[Any]] = []
        for _ in range(rnd.randint(0, 60)):
            state = rnd.choice([ONLINE, OFFLINE, None] if n % 2 else [ONLINE, OFFLINE])
            if not events or events[-1][1] != state:
                events.append([at, state])
            at = min(NOW, at + rnd.choice([0.5, 60, 1800, 1800.0001, 7200]))
        log._events[f"d{n}"] = events
    segs = {}
    for dev in log._events:
        summary, day, down, segs[dev] = log.device_day(dev, NOW)
        assert summary == log.device_summary(dev, 86400, NOW), dev
        assert day == log.device_strip(dev, NOW) == _strip_before(segments(log.events(dev), NOW - 86400, NOW), NOW - 86400, NOW, 48), dev
        assert down == log.down_now(dev, NOW), dev
    assert strip([], 0, 100, 4) == _strip_before([], 0, 100, 4)
    assert log.pulse(NOW, segs=segs) == log.pulse(NOW)


# --- Verfügbarkeit: Lebenszeichen in eigener Datei -----------------------------------------


async def test_without_a_change_only_the_sign_of_life_is_written(hass: HomeAssistant, hass_storage: dict[str, Any], setup) -> None:  # noqa: F811
    log: AvailabilityLog = hass.data[DATA_AVAILABILITY]
    lamp = _device(hass, "Lampe")
    light = _entity(hass, lamp, "light", "l", "on")
    log.evaluate()
    await log._saver.async_save()
    log.evaluate()
    assert log._saver._due is None and log._alive._due is not None and log._unsaved is None
    hass.states.async_set(light, "unavailable")
    log.evaluate(time.time() + 600)
    assert log._saver._due is not None
    # Solange der Wechsel nicht im Protokoll steht, reicht das Lebenszeichen nur bis zu ihm
    assert log._alive_data()["at"] == log._unsaved <= time.time()
    await log._saver.async_save()
    assert log._alive_data()["at"] >= time.time() - 1 and hass_storage[AVAIL_KEY]["data"]["devices"][lamp.id][-1][1] == OFFLINE


async def test_after_a_crash_the_newer_sign_of_life_counts(hass: HomeAssistant, hass_storage: dict[str, Any]) -> None:
    dev = _device(hass, "Lampe")
    now = time.time()
    hass_storage[AVAIL_KEY] = {"version": 1, "minor_version": 1, "key": AVAIL_KEY, "data": {"heartbeat": now - 5 * 86400, "devices": {dev.id: [[now - 9 * 86400, 1]]}}}
    hass_storage[ALIVE_KEY] = {"version": 1, "minor_version": 1, "key": ALIVE_KEY, "data": {"at": now - 600}}
    log = AvailabilityLog(hass)
    await log.async_start()
    assert log.events(dev.id)[:2] == [[now - 9 * 86400, 1], [now - 600, None]]
    # Die Lücke steht noch nicht auf der Platte: ein weiterer Absturz darf sie nicht als "online" zählen
    assert log._alive_data()["at"] == now - 600
    await log.async_stop()
    assert hass_storage[ALIVE_KEY]["data"]["at"] >= now


# --- Empfang: zwei Dateien, Weg mit Obergrenze ----------------------------------------------


def _filled(hass: HomeAssistant, now: float, begin: float) -> SignalLog:
    """Aufzeichnung alle 5 Minuten von begin bis now."""
    log = SignalLog(hass)
    t = begin
    while t <= now:
        log.record("a", "dbm", -70.0 - (t // 3600) % 5, t)
        if t % 7200 < 300:
            log.note_via("a", ("Q1", "Eins") if (t // 7200) % 2 else ("Q2", "Zwei"), t)
        t += 300
    log.prune(now)
    return log


def _stored(key: str, data: dict[str, Any]) -> dict[str, Any]:
    return {"version": 1, "minor_version": 1, "key": key, "data": data}


@pytest.mark.parametrize("lag_h", [0, 3, 6])
async def test_signal_survives_a_crash_between_the_two_files(hass: HomeAssistant, hass_storage: dict[str, Any], lag_h: int) -> None:
    now = time.time()
    # Der lange Teil ist bis zu sechs Stunden alt, die letzten 24 Stunden sind frisch
    begin = now - 3 * 86400
    old = _filled(hass, now - lag_h * 3600, begin)
    new = _filled(hass, now, begin)
    hass_storage[SIGNAL_KEY] = _stored(SIGNAL_KEY, old._long_data())
    hass_storage[RECENT_KEY] = _stored(RECENT_KEY, new._recent_data())
    log = SignalLog(hass)
    await log.async_start()
    assert log.data() == new.data()
    await log.async_stop()
    assert "blocks" not in hass_storage[SIGNAL_KEY]["data"] and "days" not in hass_storage[RECENT_KEY]["data"]


async def test_signal_file_of_an_older_version_is_taken_over(hass: HomeAssistant, hass_storage: dict[str, Any]) -> None:
    now = time.time()
    full = _filled(hass, now, now - 3 * 86400)
    hass_storage[SIGNAL_KEY] = _stored(SIGNAL_KEY, full.data())
    # Eine ältere zweite Datei (Rückschritt auf eine frühere Version und zurück) zählt nicht
    hass_storage[RECENT_KEY] = _stored(RECENT_KEY, {**_filled(hass, now - 9 * 86400, now - 12 * 86400)._recent_data(), "via_names": {"Q1": "Alt"}})
    log = SignalLog(hass)
    await log.async_start()
    assert log.data() == full.data()
    assert log._saver._due is not None and log._saver._due - hass.loop.time() <= signal_history.LONG_SAVE_SOON
    # Die letzten 24 Stunden müssen vorher in ihrer eigenen Datei stehen
    assert log._recent_saver._due is not None and log._recent_saver._due < log._saver._due
    await log.async_stop()


def _flapping(days: int, now: float) -> list[list[Any]]:
    """Wechsel alle 5 Minuten, je Stunde überwiegt "A" (40 von 60 Minuten)."""
    start = now - days * DAY_SECONDS
    start -= start % HOUR_SECONDS
    out: list[list[Any]] = []
    t = start
    while t < now:
        src = "B" if int(t % HOUR_SECONDS) // 300 % 3 == 1 else "A"
        if not out or out[-1][1] != src:
            out.append([round(t), src])
        t += 300
    return out


def test_path_of_a_flapping_device_gets_coarser_with_age() -> None:
    events = _flapping(365, NOW)
    thin = thin_via(events, NOW)
    fine = NOW - VIA_FINE
    fine -= fine % HOUR_SECONDS
    assert len(events) > 60000 and len(thin) < 3000
    # Die letzten sieben Tage unverändert, davor der überwiegende Empfänger, durchgehend und sortiert
    assert [e for e in thin if e[0] > fine] == [e for e in events if e[0] > fine]
    assert {e[1] for e in thin if e[0] < fine} == {"A"} and thin[0][0] == events[0][0]
    assert all(a[0] < b[0] and a[1] != b[1] for a, b in zip(thin, thin[1:], strict=False))
    assert thin_via(thin, NOW) == thin
    # Wer selten wechselt, behält jeden Wechsel; eine Lücke, die überwiegt, bleibt eine Lücke
    few = events[:VIA_MAX]
    assert thin_via(few, NOW) is few
    gaps = [[t, "A" if i % 2 else None] for i, t in enumerate(range(round(NOW - KEEP_HOURS), round(NOW), 1200))]
    assert None in {e[1] for e in thin_via(gaps, NOW)}


def test_the_limit_in_mb_covers_the_path(hass: HomeAssistant) -> None:
    log = SignalLog(hass)
    t0 = NOW - 300 * DAY_SECONDS
    log._hours = {"b": [[round(NOW - i * HOUR_SECONDS), -60.0, -70.0, -50.0] for i in range(600, 0, -1)]}
    log._via = {"a": [[round(t0 + i * 600), "Q1" if i % 2 else "Q2"] for i in range(40000)], "b": [[round(t0), "Q1"]]}
    log._via_names = {"Q1": "Eins", "Q2": "Zwei"}
    limit = 300_000
    log._trim(limit)
    assert log.size() <= limit
    # Die Verläufe der anderen Geräte bleiben, der Weg von "b" gilt ab der Grenze weiter
    assert len(log._hours["b"]) == 600 and log._via["b"][0][1] == "Q1" and log._via["b"][0][0] > t0


# --- Magic Push: nicht bei jedem Zurückfallen schreiben -------------------------------------


async def test_a_value_around_the_threshold_does_not_write_each_time(hass: HomeAssistant, setup) -> None:  # noqa: F811
    dev = _device(hass, "Keller")
    entity = _sensor(hass, dev, "t", "20", "temperature", "°C")
    manager = hass.data[DATA_MAGIC]
    rule = await manager.async_save_rule(_rule(dev, entity))
    await hass.async_block_till_done()
    writes = []
    with patch.object(manager._store, "async_save", side_effect=lambda data: writes.append(data) or asyncio.sleep(0)):
        for i in range(40):
            hass.states.async_set(entity, "8" if i % 2 == 0 else "20")
            await hass.async_block_till_done()
        assert writes == [] and manager._saver._due is not None and manager.runtime(rule["id"])["since"] is None
        # Nach einer Meldung weiterhin sofort
        hass.states.async_set(entity, "8")
        await hass.async_block_till_done()
        manager.runtime(rule["id"])["fired"] = True
        hass.states.async_set(entity, "20")
        await hass.async_block_till_done()
        assert len(writes) == 1


def test_the_kept_names() -> None:
    """Beide neuen Dateien gehören zur Integration (Löschen beim Entfernen, Speicher-Übersicht)."""
    assert ALIVE_KEY == f"{DOMAIN}.availability_alive" and RECENT_KEY == f"{DOMAIN}.signal_recent" and availability.STORAGE_KEY == AVAIL_KEY
