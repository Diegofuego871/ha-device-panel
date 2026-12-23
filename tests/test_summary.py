"""Eigene Entitäten (2.122.0): Zähler, Fehlerzähler, Quittieren, Namen, das eigene Gerät fehlt in der Liste."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.device_panel import activity
from custom_components.device_panel.const import DATA_SUMMARY, DOMAIN
from custom_components.device_panel.devices import DATA_LIST, async_list_devices
from custom_components.device_panel.summary import MAX_NAMES, UPDATE_SECONDS, async_summary

from .test_battery import _battery
from .test_outage_notify import _device, _entity, _options, setup  # noqa: F401, F811  (Fixture "setup")


def _state(hass: HomeAssistant, unique_suffix: str) -> str | None:
    """Zustand der Entität mit dieser eindeutigen Kennung (Teil nach der ID des Eintrags)."""
    ent_reg = er.async_get(hass)
    entry = next((e for e in ent_reg.entities.values() if e.platform == DOMAIN and e.unique_id.split("_", 1)[1] == unique_suffix), None)
    assert entry is not None, unique_suffix
    state = hass.states.get(entry.entity_id)
    return state.state if state else None


async def _refresh(hass: HomeAssistant) -> None:
    hass.data.pop(DATA_LIST, None)  # sonst gälte noch die geteilte Liste von eben (höchstens 5 Sekunden alt)
    await hass.data[DATA_SUMMARY].async_refresh()
    await hass.async_block_till_done()


async def test_entities_exist_with_service_device(hass: HomeAssistant, setup) -> None:  # noqa: F811
    ent_reg = er.async_get(hass)
    keys = {e.unique_id.split("_", 1)[1] for e in ent_reg.entities.values() if e.platform == DOMAIN}
    assert keys == {
        "active", "hidden", "offline", "warning", "battery", "battery_low", "charging", "signal_weak", "new", "updates", "errors",
        "outage", "problem", "acknowledge_errors", "routines_paused", "availability",
    }
    device = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, "panel")})
    assert device is not None and device.entry_type is dr.DeviceEntryType.SERVICE and device.name == "Device Panel"


async def test_own_device_is_not_listed(hass: HomeAssistant, setup) -> None:  # noqa: F811
    from custom_components.device_panel.devices import candidate_devices

    assert not [d for d, _ in candidate_devices(hass, service=True, disabled=True) if (DOMAIN, "panel") in d.identifiers]


async def test_counts_and_names(hass: HomeAssistant, setup) -> None:  # noqa: F811
    plug = _device(hass, "Steckdose")
    _entity(hass, plug, "switch", "s", "on")
    sensor = _device(hass, "Fühler")
    _entity(hass, sensor, "sensor", "t", "20")
    _battery(hass, sensor, "5")
    hidden = _device(hass, "Versteckt")
    _entity(hass, hidden, "switch", "h", "on")
    await _options(hass, exclude_devices=[hidden.id])
    setup.evaluate()
    await _refresh(hass)
    assert _state(hass, "active") == "2"
    assert _state(hass, "hidden") == "1"
    assert _state(hass, "battery") == "1"
    assert _state(hass, "battery_low") == "1"
    assert _state(hass, "warning") == "1"
    assert _state(hass, "offline") == "0"
    data = await async_summary(hass)
    assert data["warning"]["names"] == ["Fühler"] and data["battery_low"]["names"] == ["Fühler"]


async def test_offline_sets_binary_sensors(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    lamp = _device(hass, "Lampe")
    light = _entity(hass, lamp, "light", "l", "on")
    setup.evaluate()
    await _refresh(hass)
    assert _state(hass, "outage") == "off"
    hass.states.async_set(light, "unavailable")
    freezer.tick(timedelta(minutes=30))
    setup.evaluate()
    await _refresh(hass)
    assert _state(hass, "offline") == "1" and _state(hass, "outage") == "on"
    assert _state(hass, "warning") == "0"  # ein Ausfall zählt als Ausfall, nicht als Warnung


async def test_names_are_cut(hass: HomeAssistant, setup) -> None:  # noqa: F811
    for i in range(MAX_NAMES + 5):
        _entity(hass, _device(hass, f"Gerät {i:02d}"), "sensor", "x", "unavailable")
    setup.evaluate()
    data = await async_summary(hass)
    group = data["active"]
    assert group["count"] == MAX_NAMES + 5 and len(group["names"]) == MAX_NAMES and group["more"] == 5


async def test_error_counter_and_acknowledge(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    assert _state(hass, "errors") == "0" and _state(hass, "problem") == "off"
    activity.record(hass, "info", "system", "sys_start", "Device Panel", version="1")
    await _refresh(hass)
    assert _state(hass, "errors") == "0"  # nur die Stufe "error" zählt
    activity.record(hass, "error", "system", "ai_failed", "Device Panel", reason="Zeitüberschreitung", detail="kein Dienst", chars=1, task="ai_task.x")
    await _refresh(hass)
    assert _state(hass, "errors") == "1" and _state(hass, "problem") == "on"
    ent_reg = er.async_get(hass)
    button = next(e.entity_id for e in ent_reg.entities.values() if e.platform == DOMAIN and e.unique_id.endswith("_acknowledge_errors"))
    freezer.tick(timedelta(seconds=5))
    await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    await hass.async_block_till_done()
    assert _state(hass, "errors") == "0" and _state(hass, "problem") == "off"
    # Das Log bleibt unberührt
    assert any(e["level"] == "error" for e in activity.get(hass).entries)
    # Nach 24 Stunden zählt ein alter Fehler nicht mehr
    freezer.tick(timedelta(hours=25))
    assert hass.data[DATA_SUMMARY].ack_at > 0


async def test_polls_every_interval(hass: HomeAssistant, setup) -> None:  # noqa: F811
    assert hass.data[DATA_SUMMARY].update_interval == timedelta(seconds=UPDATE_SECONDS)


async def test_list_has_no_own_device(hass: HomeAssistant, setup) -> None:  # noqa: F811
    listing = await async_list_devices(hass, setup)
    assert all(d["name"] != "Device Panel" for d in listing["devices"])


async def test_identifiers_with_more_than_two_parts(hass: HomeAssistant, setup) -> None:  # noqa: F811
    """Eine Integration mit dreiteiliger Kennung (Shelly) liess die Einrichtung scheitern: "too many values to unpack"."""
    from custom_components.device_panel.devices import async_device_detail, candidate_devices

    device = _device(hass, "Shelly")
    dr.async_get(hass).async_update_device(device.id, merge_identifiers={("shelly", "abc", "extra")})
    _entity(hass, device, "switch", "s", "on")
    assert [d.id for d, _ in candidate_devices(hass)] == [device.id]
    await _refresh(hass)
    assert _state(hass, "active") == "1"
    detail = await async_device_detail(hass, device.id)
    assert any(x.startswith("shelly: abc") for x in detail["identifiers"])


async def test_availability_sensor_for_the_dashboard_cards(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    from .test_outage_notify import _tick

    lamp = _device(hass, "Lampe")
    plug = _device(hass, "Steckdose")
    _entity(hass, lamp, "light", "l", "on")
    plug_ent = _entity(hass, plug, "switch", "s", "on")
    setup.evaluate()
    await _refresh(hass)
    assert _state(hass, "availability") == "100.0"
    hass.states.async_set(plug_ent, "unavailable")
    await _tick(hass, setup, freezer, 3)
    await _refresh(hass)
    entry = next(e for e in er.async_get(hass).entities.values() if e.platform == DOMAIN and e.unique_id.endswith("_availability"))
    state = hass.states.get(entry.entity_id)
    assert state.state == "50.0"
    a = state.attributes
    assert (a["total"], a["online"], a["offline"], a["paused"], a["warnings"]) == (2, 1, 1, 0, 0)
    assert a["offline_list"][0]["name"] == "Steckdose" and a["longest_since"]
    assert len(a["pulse"]) == 48 and a["pulse"][-1] == 1
    # Kurve und Liste kommen nicht in den Verlauf
    assert {"pulse", "offline_list"} <= entry_unrecorded(hass, entry.entity_id)


def entry_unrecorded(hass: HomeAssistant, entity_id: str) -> frozenset[str]:
    ent = hass.data["sensor"].get_entity(entity_id)
    return ent._unrecorded_attributes


def _fake_signal(value):
    """Ersatz für devices.signal_source: jedes Gerät hat denselben Empfang (Wert oder None wie bei einem Thread-Gerät, das Matter nicht erreicht)."""
    return lambda *args, **kwargs: ({"kind": "dbm", "value": value}, None, "thread")


async def test_signal_without_value_never_breaks_the_summary(hass: HomeAssistant, setup, monkeypatch) -> None:  # noqa: F811
    """Issues #6 und #7 (seit 2.229.0): Ein Matter-Gerät über Thread, das nicht erreichbar ist, hat den Empfang {"kind": "dbm", "value": None}.
    Das stürzte `signal_weak` ab und damit den Koordinator: alle Sensoren des Panels waren "nicht verfügbar"."""
    from custom_components.device_panel import devices, summary

    assert devices.signal_weak({"kind": "dbm", "value": None}, None) is False
    assert devices.signal_weak({"kind": "lqi", "value": None}, 40) is False and devices.signal_weak({"kind": "dbm", "value": None}, "off") is False
    assert summary._warning({"online": True, "signal": {"kind": "dbm", "value": None}}) is False
    sensor = _device(hass, "Fühler")
    _entity(hass, sensor, "sensor", "t", "20")
    monkeypatch.setattr(devices, "signal_source", _fake_signal(None))
    setup.evaluate()
    await _refresh(hass)
    data = await async_summary(hass)
    assert data["signal_weak"]["names"] == [] and data["warning"]["names"] == []
    assert _state(hass, "active") == "1" and _state(hass, "signal_weak") == "0"
    # Mit Wert: wie bisher (-90 dBm ist schwach)
    monkeypatch.setattr(devices, "signal_source", _fake_signal(-90))
    assert (await async_summary(hass))["signal_weak"]["names"] == ["Fühler"]


async def test_one_broken_device_does_not_take_the_summary_down(hass: HomeAssistant, setup, monkeypatch, caplog) -> None:  # noqa: F811
    """Eindämmung (Wunsch aus Issue #6): Eine unerwartete Ausnahme bei einem Gerät zählt es nicht mit und steht einmal im Log; der Rest bleibt."""
    from custom_components.device_panel import devices, summary

    plug = _device(hass, "Steckdose")
    _entity(hass, plug, "switch", "s", "on")
    sensor = _device(hass, "Fühler")
    _entity(hass, sensor, "sensor", "t", "20")
    _battery(hass, sensor, "5")
    monkeypatch.setattr(devices, "signal_source", _fake_signal(-90))

    def boom(*_args, **_kwargs):
        raise TypeError("kaputter Wert")

    monkeypatch.setattr(summary, "signal_weak", boom)
    summary._LOGGED.clear()
    setup.evaluate()
    with caplog.at_level("WARNING", logger="custom_components.device_panel.summary"):
        await _refresh(hass)
        data = await async_summary(hass)
        await async_summary(hass)
    assert data["active"]["count"] == 2 and data["battery_low"]["names"] == ["Fühler"]
    assert data["signal_weak"]["names"] == []
    lines = [r.getMessage() for r in caplog.records if "nicht berechnet" in r.getMessage()]
    # Je Gerät und Art einmal, nicht bei jedem Aufruf (der Fühler ist schon wegen der Batterie in Warnung und kommt bei "warning" nicht bis zum Empfang)
    assert len(lines) == 3 and all("kaputter Wert" in x for x in lines)
    assert sum("signal_weak" in x for x in lines) == 2 and sum("Steckdose" in x for x in lines) == 2
