"""Netzwerk-Karte der Status-App (system_stats.py, seit 2.249.0): Rate aus den Zählern von System Monitor, Schnittstelle, Summen, Hinweise."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest
from homeassistant.components.recorder.models import StatisticMeanType
from homeassistant.components.recorder.statistics import async_import_statistics
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.recorder.common import async_wait_recording_done

from custom_components.device_panel import system_stats
from custom_components.device_panel.const import DOMAIN

MIB_BITS = 8 * 1024**2
ATTRS = {"unit_of_measurement": "MiB", "state_class": "total_increasing", "device_class": "data_size"}


@pytest.fixture
def mock_recorder_before_hass(async_test_recorder) -> None:
    """Recorder-Datenbank vor hass vorbereiten (wie in test_system_stats.py)."""


async def _setup(hass: HomeAssistant, **options: Any) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="Device Panel", options=options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _counter(hass: HomeAssistant, direction: str, iface: str, value: str | None = "100", *, off: bool = False) -> str:
    """Zähler von System Monitor ("network_in_end0"); value None = ohne Zustand (wie eben eingeschaltet)."""
    entry = er.async_get(hass).async_get_or_create(
        "sensor", "systemmonitor", f"network_{direction}_{iface}", suggested_object_id=f"netz_{direction}_{iface}",
        disabled_by=er.RegistryEntryDisabler.INTEGRATION if off else None,
    )
    if value is not None and not off:
        hass.states.async_set(entry.entity_id, value, ATTRS)
    return entry.entity_id


async def _ws(client, msg_id: int, **msg: Any) -> dict[str, Any]:
    await client.send_json({"id": msg_id, **msg})
    return await client.receive_json()


def _net(result: dict[str, Any]) -> dict[str, Any]:
    return next(m for m in result["metrics"] if m["id"] == "net")


def test_counter_intervals_skip_resets_and_long_gaps() -> None:
    # 1 MiB je 10 Sekunden; dann ein Rückgang (Neustart des Zählers), dann ein Abstand von 4 Stunden, dann wieder 2 MiB in 10 Sekunden
    pts = [(0.0, 10.0), (10.0, 11.0), (20.0, 12.0), (30.0, 1.0), (40.0, 2.0), (40.0 + 4 * 3600, 5.0), (50.0 + 4 * 3600, 7.0)]
    got = system_stats.counter_intervals(pts, MIB_BITS)
    assert got == [(0.0, 10.0, MIB_BITS), (10.0, 20.0, MIB_BITS), (30.0, 40.0, MIB_BITS), (40.0 + 4 * 3600, 50.0 + 4 * 3600, 2 * MIB_BITS)]
    # Rückgang: das Stück 20 bis 30 fehlt, der Zähler zählt danach ab 1 weiter (Verkehr von 30 bis 40 zählt)
    assert (20.0, 30.0) not in [(a, b) for a, b, _ in got]


def test_rate_points_average_over_measured_seconds_only() -> None:
    # Ein Abschnitt (alle Intervalle im selben Bucket): 1 MiB je 10 Sekunden = 0,8388608 Mbit/s, Lücken verdünnen nicht
    iv = [(0.0, 10.0, MIB_BITS), (20.0, 30.0, MIB_BITS)]
    (t, v), = system_stats.rate_points(iv, 0.0, 3000.0, limit=1)
    assert round(v, 6) == round(MIB_BITS / 10 / 1e6, 6) and t == 15.0
    assert system_stats.rate_points([], 0.0, 100.0) == []
    # Mehrere Abschnitte: je ein Punkt, nach Zeit geordnet, höchstens limit
    many = [(i * 10.0, i * 10.0 + 10, MIB_BITS) for i in range(100)]
    pts = system_stats.rate_points(many, 0.0, 1000.0, limit=10)
    assert len(pts) == 10 and pts == sorted(pts) and all(round(v, 6) == round(MIB_BITS / 10 / 1e6, 6) for _t, v in pts)


async def test_auto_choice_takes_the_busiest_real_interface(hass: HomeAssistant) -> None:
    for direction in ("in", "out"):
        _counter(hass, direction, "end0", "5000")
        _counter(hass, direction, "wlan0", "40")
        _counter(hass, direction, "lo", "99999")
        _counter(hass, direction, "docker0", "90000")
        _counter(hass, direction, "veth12ab", "80000")
        _counter(hass, direction, "br_f00d", "70000")
    found = system_stats.net_interfaces(hass)
    assert sorted(found) == ["br_f00d", "docker0", "end0", "lo", "veth12ab", "wlan0"]
    assert system_stats.net_choice(hass, found, "") == ("end0", "host")
    # Eigene Wahl gilt, auch eine, die es nicht (mehr) gibt
    assert system_stats.net_choice(hass, found, "wlan0") == ("wlan0", "own")
    assert system_stats.net_choice(hass, found, "weg0") == ("weg0", "own")
    # Ist end0 ausgeschaltet, kommt die nächste echte (wlan0), nicht Docker oder lo
    for e in found["end0"].values():
        er.async_get(hass).async_update_entity(e.entity_id, disabled_by=er.RegistryEntryDisabler.USER)
    assert system_stats.net_choice(hass, system_stats.net_interfaces(hass), "") == ("wlan0", "host")
    # Nur virtuelle: besser eine davon als keine
    for e in system_stats.net_interfaces(hass)["wlan0"].values():
        er.async_get(hass).async_update_entity(e.entity_id, disabled_by=er.RegistryEntryDisabler.USER)
    assert system_stats.net_choice(hass, system_stats.net_interfaces(hass), "")[0] in {"docker0", "veth12ab", "br_f00d", "lo"}


async def test_nothing_found_and_no_recorder(hass: HomeAssistant, hass_ws_client) -> None:
    await _setup(hass)
    client = await hass_ws_client(hass)
    net = _net((await _ws(client, 1, type=f"{DOMAIN}/status_system"))["result"])
    assert net["interface"] == "" and net["scope"] == "none" and net["entity_id"] is None and net["disabled"] == []
    assert net["points"] == {"in": [], "out": []} and net["current"] == {"in": None, "out": None}
    # Nur ausgeschaltet vorhanden: der Hinweis nennt die Zähler (nicht Docker und Brücken zuerst)
    _counter(hass, "in", "docker0", off=True)
    _counter(hass, "in", "end0", off=True)
    _counter(hass, "out", "end0", off=True)
    result = (await _ws(client, 2, type=f"{DOMAIN}/status_system"))["result"]
    net = _net(result)
    assert sorted(d["entity_id"] for d in net["disabled"]) == ["sensor.netz_in_end0", "sensor.netz_out_end0"]
    assert result["interfaces"] == [{"interface": "end0", "off": True}, {"interface": "docker0", "off": True}]
    # Zähler ohne Recorder: keine Kurve, aber auch kein Fehler
    _counter(hass, "in", "wlan0", "10")
    _counter(hass, "out", "wlan0", "10")
    net = _net((await _ws(client, 3, type=f"{DOMAIN}/status_system"))["result"])
    assert net["interface"] == "wlan0" and net["source"] == "none" and net["points"]["in"] == []


async def test_enable_switches_on_the_counters_of_the_chosen_interface(hass: HomeAssistant, hass_ws_client) -> None:
    await _setup(hass)
    client = await hass_ws_client(hass)
    for d in ("in", "out"):
        _counter(hass, d, "end0", off=True)
        _counter(hass, d, "wlan0", off=True)
    assert (await _ws(client, 1, type=f"{DOMAIN}/set_options", values={"status_net_interface": "wlan0"}))["success"]
    done = (await _ws(client, 2, type=f"{DOMAIN}/status_system_enable", kind="net"))["result"]
    assert sorted(done["enabled"]) == ["sensor.netz_in_wlan0", "sensor.netz_out_wlan0"]
    registry = er.async_get(hass)
    assert registry.async_get("sensor.netz_in_wlan0").disabled_by is None and registry.async_get("sensor.netz_in_end0").disabled_by is not None
    # Eben eingeschaltet, noch ohne Zustand: "pending", nicht "fehlt"
    net = _net((await _ws(client, 3, type=f"{DOMAIN}/status_system"))["result"])
    assert net["interface"] == "wlan0" and net["pending"] is True and net["off"] is False and net["missing"] is False
    # Eigene Wahl, die es nicht gibt: "missing"
    assert (await _ws(client, 4, type=f"{DOMAIN}/set_options", values={"status_net_interface": "weg0"}))["success"]
    assert _net((await _ws(client, 5, type=f"{DOMAIN}/status_system"))["result"])["missing"] is True
    # Ungültiger Name wird abgelehnt
    assert not (await _ws(client, 6, type=f"{DOMAIN}/set_options", values={"status_net_interface": "../x"}))["success"]


async def test_rate_total_and_current_from_the_history(recorder_mock, hass: HomeAssistant, hass_ws_client, freezer) -> None:
    now = dt_util.utcnow().replace(microsecond=0)
    # Ohne Anfangszustand: ein Stand "0" zur echten Uhrzeit läge mitten in der Verlaufskurve und gälte als Sprung von 0 auf 36000
    ein, aus = _counter(hass, "in", "end0", None), _counter(hass, "out", "end0", None)
    # 20 Stunden zurück bis jetzt: alle 10 Minuten steigt der Eingang um 600 MiB (= 1 MiB/s = 8,388608 Mbit/s), der Ausgang um 60 MiB.
    # Nach 10 Stunden startet die Maschine neu: beide Zähler fallen auf 0 zurück (kein Verkehr, kein Minus).
    steps = 120
    e_val = a_val = 0.0
    for i in range(steps + 1):
        freezer.move_to(now - timedelta(hours=20) + timedelta(minutes=10 * i))
        if i == 60:
            e_val = a_val = 0.0
        elif i:
            e_val += 600
            a_val += 60
        hass.states.async_set(ein, str(e_val), ATTRS)
        hass.states.async_set(aus, str(a_val), ATTRS)
        await async_wait_recording_done(hass)
    freezer.move_to(now)
    # Die letzten Minuten: 1 MiB/s im Eingang, 0,1 MiB/s im Ausgang, jede halbe Minute ein Stand
    for k in range(1, 11):
        freezer.move_to(now + timedelta(seconds=30 * k))
        e_val += 30
        a_val += 3
        hass.states.async_set(ein, str(e_val), ATTRS)
        hass.states.async_set(aus, str(a_val), ATTRS)
        await async_wait_recording_done(hass)
    await _setup(hass)
    client = await hass_ws_client(hass)
    net = _net((await _ws(client, 1, type=f"{DOMAIN}/status_system"))["result"])
    assert net["interface"] == "end0" and net["scope"] == "host" and net["source"] == "history" and net["days"] == 1
    assert net["entity_id"] == ein and net["unit"] == "Mbit/s"
    one = MIB_BITS / 1e6  # 8,388608 Mbit/s
    assert net["current"]["in"] == pytest.approx(one, rel=0.02) and net["current"]["out"] == pytest.approx(one / 10, rel=0.02)
    assert net["avg"]["in"] == pytest.approx(one, rel=0.02) and net["avg"]["out"] == pytest.approx(one / 10, rel=0.02)
    assert net["max"]["in"] == pytest.approx(one, rel=0.02)
    assert 100 <= len(net["points"]["in"]) <= 300 and all(v >= 0 for _t, v in net["points"]["in"] + net["points"]["out"])
    # Summe: 120 Schritte zu 600 MiB, der Rückgang bei Schritt 60 zählt nicht (119 Schritte), dazu 10 mal 30 MiB der letzten Minuten
    assert net["total"]["in"] == pytest.approx((119 * 600 + 300) * 1024**2, rel=0.01)
    assert net["total"]["in"] == pytest.approx(net["total"]["out"] * 10, rel=0.05)
    # Nur die aktuellen Werte (status_system_now, alle 5 Sekunden): dieselbe Zahl wie die Karte, ohne Kurven und Listen
    now_res = (await _ws(client, 11, type=f"{DOMAIN}/status_system_now"))["result"]["metrics"]
    assert now_res["net"]["interface"] == "end0" and now_res["net"]["entity_id"] == ein
    assert now_res["net"]["current"]["in"] == pytest.approx(net["current"]["in"], rel=0.02) and now_res["net"]["current"]["out"] == pytest.approx(net["current"]["out"], rel=0.02)
    assert set(now_res) == {"cpu", "ram", "disk", "net"} and now_res["cpu"] == {"entity_id": None, "current": None, "size": None}
    # Ohne die Listen (lists=false) fehlen "candidates" und "interfaces"; sonst sind sie da
    light = (await _ws(client, 12, type=f"{DOMAIN}/status_system", kinds=["net"], lists=False))["result"]
    assert "candidates" not in light and "interfaces" not in light and [m["id"] for m in light["metrics"]] == ["net"]
    full = (await _ws(client, 13, type=f"{DOMAIN}/status_system", kinds=["net"]))["result"]
    assert "candidates" in full and full["interfaces"] == [{"interface": "end0", "off": False}]
    # Achse: etwas über der Spitze (1, 2, 2,5, 5 oder 10 mal eine Zehnerpotenz)
    assert net["axis_max"] in (10, 20, 25) and net["axis_max"] >= net["max"]["in"]


async def test_statistics_for_the_long_ranges(recorder_mock, hass: HomeAssistant, hass_ws_client, freezer) -> None:
    ein, aus = _counter(hass, "in", "end0", None), _counter(hass, "out", "end0", None)
    now = dt_util.utcnow()
    top = now.replace(minute=0, second=0, microsecond=0)
    # 40 Tage lang stündlich: der Zähler des Eingangs wächst um 3600 MiB je Stunde (= 1 MiB/s), der des Ausgangs um 360 MiB; mit Summe wie bei total_increasing
    rows_in, rows_out = [], []
    for h in range(40 * 24, 0, -1):
        start = top - timedelta(hours=h)
        n = 40 * 24 - h + 1
        rows_in.append({"start": start, "sum": n * 3600.0, "state": n * 3600.0})
        rows_out.append({"start": start, "sum": n * 360.0, "state": n * 360.0})
    for sid, rows in ((ein, rows_in), (aus, rows_out)):
        async_import_statistics(
            hass,
            {"mean_type": StatisticMeanType.NONE, "has_sum": True, "name": None, "source": "recorder", "statistic_id": sid, "unit_class": None, "unit_of_measurement": "MiB"},
            rows,
        )
    await async_wait_recording_done(hass)
    # Der aktuelle Stand (nur dann zählt der Zähler als lesbar): setzt die Statistik fort
    hass.states.async_set(ein, str(40 * 24 * 3600.0), ATTRS)
    hass.states.async_set(aus, str(40 * 24 * 360.0), ATTRS)
    await _setup(hass)
    client = await hass_ws_client(hass)
    month = _net((await _ws(client, 1, type=f"{DOMAIN}/status_system", ranges={"net": "30d"}))["result"])
    one = MIB_BITS / 1e6
    assert month["days"] == 30 and month["source"] == "statistics"
    assert month["avg"]["in"] == pytest.approx(one, rel=0.03) and month["avg"]["out"] == pytest.approx(one / 10, rel=0.03)
    assert 100 <= len(month["points"]["in"]) <= 300
    # Summe über 30 Tage: ungefähr 30 * 24 * 3600 MiB
    assert month["total"]["in"] == pytest.approx(30 * 24 * 3600 * 1024**2, rel=0.03)
    # Ein Jahr: Tagesmittel, die Statistik reicht nur 40 Tage zurück, der Rest bleibt leer
    year = _net((await _ws(client, 2, type=f"{DOMAIN}/status_system", ranges={"net": "365d"}))["result"])
    assert year["days"] == 365 and year["source"] == "statistics" and 30 <= len(year["points"]["in"]) <= 45
    # Nur diese Karte holen: kinds und ranges kennen "net"
    only = (await _ws(client, 3, type=f"{DOMAIN}/status_system", kinds=["net"], ranges={"net": "7d"}))["result"]
    assert [m["id"] for m in only["metrics"]] == ["net"] and only["ranges"]["net"] == "7d" and only["metrics"][0]["days"] == 7
    assert not (await _ws(client, 4, type=f"{DOMAIN}/status_system", kinds=["xyz"]))["success"]


async def test_now_gives_the_same_current_values_as_the_cards(hass: HomeAssistant, hass_ws_client) -> None:
    """status_system_now: Prozent, Grösse der Festplatte und Wert eines Sensors in Gigabyte wie in den Karten (ohne Recorder, ohne Verlauf)."""
    cpu = er.async_get(hass).async_get_or_create("sensor", "systemmonitor", "processor_use", suggested_object_id="cpu")
    hass.states.async_set(cpu.entity_id, "17.26", {"unit_of_measurement": "%", "state_class": "measurement"})
    for key, value in (("disk_use_percent", "43"), ("disk_use", "412"), ("disk_free", "541")):
        entry = er.async_get(hass).async_get_or_create("sensor", "systemmonitor", key, suggested_object_id=key)
        hass.states.async_set(entry.entity_id, value, {"unit_of_measurement": "%" if key == "disk_use_percent" else "GiB", "state_class": "measurement"})
    await _setup(hass)
    client = await hass_ws_client(hass)
    full = {m["id"]: m for m in (await _ws(client, 1, type=f"{DOMAIN}/status_system"))["result"]["metrics"]}
    now = (await _ws(client, 2, type=f"{DOMAIN}/status_system_now"))["result"]["metrics"]
    for kind in ("cpu", "ram", "disk"):
        assert now[kind]["current"] == full[kind]["current"] and now[kind]["size"] == full[kind]["size"] and now[kind]["entity_id"] == full[kind]["entity_id"]
    assert now["cpu"]["current"] == 17.3 and now["disk"]["current"] == 43.0 and now["disk"]["size"]["total"] == 953.0 and now["ram"]["current"] is None
    # Eigener Sensor in Gigabyte ohne Gegenstück: der Wert selbst, wie in der Karte
    hass.states.async_set("sensor.nur_belegt", "300", {"unit_of_measurement": "GiB"})
    assert (await _ws(client, 3, type=f"{DOMAIN}/set_options", values={"status_disk_entity": "sensor.nur_belegt"}))["success"]
    full = {m["id"]: m for m in (await _ws(client, 4, type=f"{DOMAIN}/status_system"))["result"]["metrics"]}
    now = (await _ws(client, 5, type=f"{DOMAIN}/status_system_now"))["result"]["metrics"]
    assert full["disk"]["mode"] == "absolute" and now["disk"]["current"] == full["disk"]["current"] == 300.0 and now["disk"]["size"] is None
    # Ohne Zähler: Netzwerk leer
    assert now["net"] == {"entity_id": None, "interface": "", "current": {"in": None, "out": None}}
