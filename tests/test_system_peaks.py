"""
Durchschnitt und Spitze der Status-App (seit 2.253.0): in jedem Zeitraum richtig. CPU, Arbeitsspeicher und Festplatte: Mittel über die Zeit,
Spitze ab 30 Tagen aus dem Maximum der Langzeitstatistik. Netzwerk: höchste Rate über eine Uhrminute, über die Aufbewahrung des Recorders
hinaus aus der eigenen Aufzeichnung (net_peak.py), mit dem Datum, seit dem gemessen wird.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.components.recorder.models import StatisticMeanType
from homeassistant.components.recorder.statistics import async_import_statistics
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant_custom_component.components.recorder.common import async_wait_recording_done

from custom_components.device_panel import net_peak, system_stats
from custom_components.device_panel.const import DATA_NET_PEAKS, DOMAIN

MIB_BITS = 8 * 1024**2
ONE = MIB_BITS / 1e6  # 1 MiB/s in Mbit/s
NET_ATTRS = {"unit_of_measurement": "MiB", "state_class": "total_increasing", "device_class": "data_size"}
PCT_ATTRS = {"unit_of_measurement": "%", "state_class": "measurement"}


@pytest.fixture
def mock_recorder_before_hass(async_test_recorder) -> None:
    """Recorder-Datenbank vor hass vorbereiten (wie in test_system_stats.py)."""


async def _setup(hass: HomeAssistant, **options: Any) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="Device Panel", options=options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _ws(client, msg_id: int, **msg: Any) -> dict[str, Any]:
    await client.send_json({"id": msg_id, **msg})
    return await client.receive_json()


def _metric(result: dict[str, Any], kind: str) -> dict[str, Any]:
    return next(m for m in result["metrics"] if m["id"] == kind)


def _counter(hass: HomeAssistant, direction: str) -> str:
    return er.async_get(hass).async_get_or_create("sensor", "systemmonitor", f"network_{direction}_end0", suggested_object_id=f"netz_{direction}_end0").entity_id


def test_minute_rates_use_a_fixed_window() -> None:
    # Vier Minuten lang alle 15 Sekunden ein Stand: Grundlast 1 MiB je 15 s, in der zweiten Minute 30 MiB je 15 s
    iv = [(t, t + 15.0, (30 if 60 <= t < 120 else 1) * MIB_BITS) for t in (15.0 * i for i in range(16))]
    rates = system_stats.minute_rates(iv)
    assert sorted(rates) == [0, 60, 120, 180]
    assert rates[60] == pytest.approx(30 * ONE / 15) and rates[0] == pytest.approx(ONE / 15)
    # Ein Abstand über die Minutengrenze verteilt sich nach Zeit: 20 s in der ersten, 10 s in der zweiten Minute
    split = system_stats.minute_rates([(0.0, 40.0, 4 * MIB_BITS), (40.0, 70.0, 3 * MIB_BITS), (70.0, 120.0, 5 * MIB_BITS)])
    assert split[0] == pytest.approx((4 + 2) * ONE / 60) and split[60] == pytest.approx((1 + 5) * ONE / 60)
    # Eine kaum gemessene Minute (hier 15 von 60 Sekunden) zählt nicht: ein einzelner kurzer Abstand wäre eine Scheinspitze
    assert system_stats.minute_rates([(100.0, 115.0, 500 * MIB_BITS)]) == {}
    # Ein langer Abstand (zehn Minuten ohne Stand) ist ein Mittel und gibt nie mehr als dieses Mittel
    long = system_stats.minute_rates([(0.0, 600.0, 600 * MIB_BITS)])
    assert len(long) == 10 and all(v == pytest.approx(ONE) for v in long.values())


def test_step_mean_weights_each_value_by_its_duration() -> None:
    # 10 % über eine Stunde, 100 % für 15 Sekunden, dann wieder 10 %: das einfache Mittel der Punkte wäre 40 %, über die Zeit sind es gut 10 %
    pts = [(0.0, 10.0), (3600.0, 100.0), (3615.0, 10.0), (7200.0, 10.0)]
    assert system_stats.step_mean(pts) == pytest.approx((10 * 3600 + 100 * 15 + 10 * 3585) / 7200)
    assert system_stats.step_mean([(5.0, 42.0)]) == 42.0 and system_stats.step_mean([]) is None


async def test_cpu_average_over_time_and_peak_from_the_statistics_maximum(recorder_mock, hass: HomeAssistant, hass_ws_client, freezer) -> None:
    cpu = er.async_get(hass).async_get_or_create("sensor", "systemmonitor", "processor_use", suggested_object_id="processor_use").entity_id
    now = dt_util.utcnow().replace(microsecond=0)
    # Verlauf: 20 Stunden 10 %, dann eine Minute 90 %, danach wieder 10 %
    for at, value in ((now - timedelta(hours=20), "10"), (now - timedelta(hours=5), "90"), (now - timedelta(hours=5) + timedelta(minutes=1), "10")):
        freezer.move_to(at)
        hass.states.async_set(cpu, value, PCT_ATTRS)
        await async_wait_recording_done(hass)
    freezer.move_to(now)
    # Langzeitstatistik über 40 Tage: jede Stunde im Mittel 20 %; in einer Stunde vor 12 Tagen lag ein kurzer Ausschlag auf 95 % (Mittel 25 %)
    top = now.replace(minute=0, second=0)
    spike = top - timedelta(days=12)
    rows = [
        {"start": top - timedelta(hours=h), "mean": 25.0 if top - timedelta(hours=h) == spike else 20.0, "min": 5.0, "max": 95.0 if top - timedelta(hours=h) == spike else 22.0}
        for h in range(40 * 24, 0, -1)
    ]
    async_import_statistics(
        hass,
        {"mean_type": StatisticMeanType.ARITHMETIC, "has_sum": False, "name": None, "source": "recorder", "statistic_id": cpu, "unit_class": None, "unit_of_measurement": "%"},
        rows,
    )
    await async_wait_recording_done(hass)
    await _setup(hass)
    client = await hass_ws_client(hass)
    day = _metric((await _ws(client, 1, type=f"{DOMAIN}/status_system", range="24h"))["result"], "cpu")
    # 24 Std.: Spitze ist der höchste aufgezeichnete Wert; der Durchschnitt wiegt die eine Minute mit 90 % als eine Minute (nicht als ein Drittel)
    assert day["source"] == "history" and day["max"] == 90
    assert day["avg"] == pytest.approx(10 + 80 * 60 / (20 * 3600), abs=0.1) and day["avg"] < 11
    # 30 Tage: die Spitze kommt aus dem Maximum der Statistik (95 %), nicht aus dem höchsten Stundenmittel (25 %)
    month = _metric((await _ws(client, 2, type=f"{DOMAIN}/status_system", ranges={"cpu": "30d"}))["result"], "cpu")
    assert month["source"] == "statistics" and month["max"] == 95
    assert month["avg"] == pytest.approx(20, abs=0.2)
    # Die Kurve zeigt je Abschnitt den höchsten Wert (wie bei 24 Std.): ihre Höhe passt zur Angabe "Spitze"
    assert max(v for _t, v in month["points"]) == 95
    # 12 Monate (Tagesstatistik): dieselbe Spitze
    year = _metric((await _ws(client, 3, type=f"{DOMAIN}/status_system", ranges={"cpu": "365d"}))["result"], "cpu")
    assert year["source"] == "statistics" and year["max"] == 95
    # Der Ausschlag liegt vor 12 Tagen: 7 Tage (Verlauf) kennt ihn nicht
    week = _metric((await _ws(client, 4, type=f"{DOMAIN}/status_system", ranges={"cpu": "7d"}))["result"], "cpu")
    assert week["source"] == "history" and week["max"] == 90


async def test_net_peak_is_the_highest_minute_in_every_range(recorder_mock, hass: HomeAssistant, hass_ws_client, freezer) -> None:
    ein, aus = _counter(hass, "in"), _counter(hass, "out")
    # "jetzt" nicht zurückstellen (die Anmeldung des Testclients vertrüge es nicht); die Stände selbst liegen auf vollen Minuten
    now = dt_util.utcnow().replace(microsecond=0)
    value = 0.0

    async def put(at, add: float) -> None:
        nonlocal value
        freezer.move_to(at)
        value += add
        hass.states.async_set(ein, str(value), NET_ATTRS)
        hass.states.async_set(aus, str(value / 10), NET_ATTRS)
        await async_wait_recording_done(hass)

    # 6 Stunden Grundlast: alle 10 Minuten 600 MiB (= 1 MiB/s)
    begin = (now - timedelta(hours=6)).replace(second=0)
    await put(begin, 0)
    for i in range(1, 19):
        await put(begin + timedelta(minutes=10 * i), 600)
    # Dann eine Minute lang 50 MiB/s (vier Stände im Abstand von 15 Sekunden), danach wieder Grundlast
    burst = begin + timedelta(hours=3)
    for k in range(1, 5):
        await put(burst + timedelta(seconds=15 * k), 750)
    for i in range(1, 18):
        await put(burst + timedelta(minutes=10 * i), 600)
    freezer.move_to(now)
    await _setup(hass)
    client = await hass_ws_client(hass)
    day = _metric((await _ws(client, 1, type=f"{DOMAIN}/status_system"))["result"], "net")
    week = _metric((await _ws(client, 2, type=f"{DOMAIN}/status_system", ranges={"net": "7d"}))["result"], "net")
    # Die Spitze ist in beiden Zeiträumen dieselbe Minute mit 50 MiB/s; vorher war sie der höchste Punkt der Kurve und damit je Zeitraum anders
    for m in (day, week):
        assert m["source"] == "history"
        assert m["max"]["in"] == pytest.approx(50 * ONE, rel=0.01) and m["max"]["out"] == pytest.approx(5 * ONE, rel=0.01)
    curve_day, curve_week = max(v for _t, v in day["points"]["in"]), max(v for _t, v in week["points"]["in"])
    # Die Kurve bleibt das Mittel je Abschnitt: bei 7 Tagen (Abschnitte von gut 30 Minuten) liegt ihr höchster Punkt weit unter der Spitze
    assert curve_week < curve_day <= day["max"]["in"] and curve_week < week["max"]["in"] / 5
    # Die Achse folgt der Kurve, nicht der Spitze
    assert week["axis_max"] < week["max"]["in"] and week["axis_max"] >= curve_week
    # Gemessen wird erst seit 6 Stunden: die Karte nennt den Beginn zur Spitze
    assert day["max_since"]["in"] == pytest.approx(begin.timestamp(), abs=700) and week["max_since"]["in"] == day["max_since"]["in"]
    # Der Durchschnitt bleibt das Mittel über die gemessene Zeit
    seconds = (burst + timedelta(minutes=170) - begin).total_seconds()
    assert day["avg"]["in"] == pytest.approx(value * MIB_BITS / seconds / 1e6, rel=0.02)

    # Die eigene Aufzeichnung kennt die Stunde der Spitze (aus dem Verlauf nachgefüllt)
    peaks: net_peak.NetPeaks = hass.data[DATA_NET_PEAKS]
    hour = int(burst.timestamp() - burst.timestamp() % 3600)
    assert peaks._hours[ein][hour] == pytest.approx(50 * ONE, rel=0.01)
    assert peaks.peak(ein, now.timestamp() - 86400) == (pytest.approx(50 * ONE, rel=0.01), pytest.approx(begin.timestamp(), abs=700))
    # Nur Stunden im Zeitraum zählen
    assert peaks.peak(ein, burst.timestamp() + 3600)[0] == pytest.approx(ONE, rel=0.02)
    assert peaks.peak(ein, now.timestamp() + 10) == (None, None) and peaks.peak("sensor.fehlt", 0) == (None, None)


async def test_net_peak_for_long_ranges_comes_from_the_own_record(recorder_mock, hass: HomeAssistant, hass_ws_client, freezer) -> None:
    ein, aus = _counter(hass, "in"), _counter(hass, "out")
    now = dt_util.utcnow().replace(microsecond=0)
    top = now.replace(minute=0, second=0)
    # 40 Tage Langzeitstatistik: stündlich 3600 MiB (= 1 MiB/s) rein, 360 MiB raus
    for sid, step in ((ein, 3600.0), (aus, 360.0)):
        rows = [{"start": top - timedelta(hours=h), "sum": (40 * 24 - h + 1) * step, "state": (40 * 24 - h + 1) * step} for h in range(40 * 24, 0, -1)]
        async_import_statistics(
            hass,
            {"mean_type": StatisticMeanType.NONE, "has_sum": True, "name": None, "source": "recorder", "statistic_id": sid, "unit_class": None, "unit_of_measurement": "MiB"},
            rows,
        )
    await async_wait_recording_done(hass)
    hass.states.async_set(ein, str(40 * 24 * 3600.0), NET_ATTRS)
    hass.states.async_set(aus, str(40 * 24 * 360.0), NET_ATTRS)
    await _setup(hass)
    client = await hass_ws_client(hass)
    peaks: net_peak.NetPeaks = hass.data[DATA_NET_PEAKS]
    # Die Aufzeichnung läuft seit 12 Tagen: eine Spitze vor 5 Tagen (400 Mbit/s), eine vor 11 Tagen (900 Mbit/s); Ausgang ohne Aufzeichnung
    since = now.timestamp() - 12 * 86400
    old, recent = int(top.timestamp()) - 11 * 86400, int(top.timestamp()) - 5 * 86400
    peaks._hours[ein] = {old: 900.0, recent: 400.0}
    peaks._since[ein] = since
    peaks._done[ein] = now.timestamp()
    month = _metric((await _ws(client, 1, type=f"{DOMAIN}/status_system", ranges={"net": "30d"}))["result"], "net")
    assert month["source"] == "statistics"
    # Spitze aus der Aufzeichnung (nicht das Stundenmittel von 8,4 Mbit/s), mit dem Datum, seit dem gemessen wird
    assert month["max"]["in"] == 900.0 and month["max_since"]["in"] == round(since)
    # Ohne Aufzeichnung keine Spitze, aber weiter Durchschnitt und Summe
    assert month["max"]["out"] is None and month["max_since"]["out"] is None and month["avg"]["out"] == pytest.approx(ONE / 10, rel=0.03)
    assert month["total"]["out"] is not None
    # Die Achse folgt der Kurve (Stundenmittel)
    assert month["axis_max"] in (10, 20, 25)
    # Deckt die Aufzeichnung den Zeitraum ganz, steht kein Datum
    peaks._since[ein] = now.timestamp() - 31 * 86400
    full = _metric((await _ws(client, 2, type=f"{DOMAIN}/status_system", ranges={"net": "30d"}))["result"], "net")
    assert full["max"]["in"] == 900.0 and full["max_since"]["in"] is None

    # Sichern und laden: die Stunden überleben einen Neustart
    await peaks.async_save()
    again = net_peak.NetPeaks(hass)
    await again.async_load()
    assert again._hours[ein] == {old: 900.0, recent: 400.0} and again.peak(ein, recent - 10)[0] == 400.0
    # Alte Stunden (über die Aufbewahrung hinaus) und Zähler, die es nicht mehr gibt, fallen weg
    again._hours[ein][int(now.timestamp() - net_peak.KEEP_S - 7200)] = 5000.0
    again._done.pop(ein)
    await again.async_update(ein, now.timestamp())
    assert max(again._hours[ein].values()) == 900.0
    again.forget({aus})
    assert ein not in again._hours and ein not in again._since


async def test_net_peak_record_follows_new_traffic(recorder_mock, hass: HomeAssistant, freezer) -> None:
    ein = _counter(hass, "in")
    _counter(hass, "out")
    now = dt_util.utcnow().replace(minute=30, second=0, microsecond=0)
    value = 0.0

    async def put(at, add: float) -> None:
        nonlocal value
        freezer.move_to(at)
        value += add
        hass.states.async_set(ein, str(value), NET_ATTRS)
        await async_wait_recording_done(hass)

    begin = now - timedelta(minutes=20)
    await put(begin, 0)
    for i in range(1, 9):
        await put(begin + timedelta(seconds=15 * i), 15)
    freezer.move_to(now)
    await _setup(hass)
    peaks: net_peak.NetPeaks = hass.data[DATA_NET_PEAKS]
    await peaks.async_update(ein, now.timestamp())
    hour = int(now.timestamp() - now.timestamp() % 3600)
    assert peaks._hours[ein][hour] == pytest.approx(ONE, rel=0.01) and peaks._since[ein] == pytest.approx(begin.timestamp(), abs=1)
    # Gleich danach wird nicht neu ausgewertet
    done = peaks._done[ein]
    await peaks.async_update(ein, now.timestamp() + 5)
    assert peaks._done[ein] == done
    # Später in derselben Stunde eine höhere Minute: die Stunde steigt, der Beginn der Aufzeichnung bleibt
    later = now + timedelta(minutes=10)
    # Ein Stand zu Beginn der Minute (ein unveränderter Wert schriebe keinen)
    await put(later, 1)
    for i in range(1, 5):
        await put(later + timedelta(seconds=15 * i), 300)
    await peaks.async_update(ein, (later + timedelta(minutes=2)).timestamp())
    assert peaks._hours[ein][hour] == pytest.approx(20 * ONE, rel=0.01) and peaks._since[ein] == pytest.approx(begin.timestamp(), abs=1)


async def test_recording_runs_again_after_a_failed_setup(hass: HomeAssistant, freezer) -> None:
    """Scheitert das Einrichten nach dem Start der Aufzeichnung, meldet Home Assistant ihren Takt ab; das nächste Laden muss sie neu starten."""
    entry = MockConfigEntry(domain=DOMAIN, title="Device Panel", options={})
    entry.add_to_hass(hass)
    with patch("custom_components.device_panel.SignalLog.async_start", side_effect=RuntimeError("x")):
        assert not await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    runs: list[int] = []
    with patch.object(net_peak, "net_interfaces", side_effect=lambda _hass: runs.append(1) or {}):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert hass.data[DATA_NET_PEAKS] is not None
        freezer.tick(timedelta(hours=1, minutes=1))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    assert runs
