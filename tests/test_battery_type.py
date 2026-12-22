"""Batterietyp (seit 2.263.0, Issue #10): Battery Notes lesen, eigener Wert am Gerät, Anzeige in der Liste und in der Batterie-Meldung."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.device_panel import battery_type
from custom_components.device_panel.battery_type import battery_notes_types, battery_type_of, valid_battery_type

from .test_outage_notify import setup  # noqa: F401  (Fixture "setup")


def _device(hass: HomeAssistant, name: str) -> dr.DeviceEntry:
    entry = MockConfigEntry(domain="test", title=name)
    entry.add_to_hass(hass)
    return dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={("test", name)}, name=name)


def _bn_sensor(hass: HomeAssistant, device: dr.DeviceEntry, state: str, suffix: str = "_battery_type") -> str:
    """Sensor wie ihn Battery Notes anlegt: Plattform battery_notes, eindeutige Kennung mit "_battery_type", am Gerät selbst."""
    entry = er.async_get(hass).async_get_or_create("sensor", "battery_notes", f"{device.id}{suffix}", device_id=device.id, suggested_object_id=f"{device.name}{suffix}")
    hass.states.async_set(entry.entity_id, state)
    return entry.entity_id


def test_valid_battery_type() -> None:
    assert valid_battery_type("CR2032") and valid_battery_type("2× AAA")
    assert not valid_battery_type("") and not valid_battery_type("   ") and not valid_battery_type("x" * 41)
    assert not valid_battery_type("CR\n2032") and not valid_battery_type("CR\x072032")
    assert not valid_battery_type(2032)


async def test_battery_notes_types(hass: HomeAssistant) -> None:
    a, b, c = _device(hass, "Kontakt"), _device(hass, "Melder"), _device(hass, "Thermostat")
    _bn_sensor(hass, a, "CR2032")
    _bn_sensor(hass, b, "2× AAA")
    _bn_sensor(hass, c, "unknown")
    # Andere Sensoren von Battery Notes (zum Beispiel "zuletzt ersetzt") zählen nicht
    _bn_sensor(hass, c, "2026-01-01", suffix="_battery_last_replaced")
    assert battery_notes_types(hass) == {a.id: "CR2032", b.id: "2× AAA"}


async def test_own_value_wins(hass: HomeAssistant) -> None:
    a = _device(hass, "Kontakt")
    _bn_sensor(hass, a, "CR2032")
    assert battery_type_of(hass, a.id, {}) == "CR2032"
    assert battery_type_of(hass, a.id, {a.id: "CR2450"}) == "CR2450"
    assert battery_type_of(hass, "unbekannt", {}) is None


async def test_persistent_list_reads_battery_notes_once(hass: HomeAssistant, setup, monkeypatch) -> None:  # noqa: F811
    """Die anhaltende Benachrichtigung liest die Typen einmal für alle Geräte (der Durchgang geht über alle Entitäten); die Reihenfolge der Quellen bleibt."""
    from homeassistant.components import persistent_notification

    from custom_components.device_panel import battery
    from custom_components.device_panel.const import DATA_BATTERY, PERSISTENT_BATTERY_ID
    from custom_components.device_panel.devices import async_set_device_settings

    from .test_outage_notify import _options

    for i in range(4):
        device = _device(hass, f"Melder {i}")
        entry = er.async_get(hass).async_get_or_create("sensor", "test", f"{device.id}-bat", device_id=device.id, original_device_class="battery")
        hass.states.async_set(entry.entity_id, "5", {"device_class": "battery", "unit_of_measurement": "%"})
        _bn_sensor(hass, device, f"AA{i}")
        if i == 0:
            await async_set_device_settings(hass, device.id, battery_type="CR2450")
    await _options(hass, battery_persistent=True)
    passes: list[int] = []

    def counted(_hass: HomeAssistant) -> dict[str, str]:
        passes.append(1)
        return battery_notes_types(_hass)

    monkeypatch.setattr(battery_type, "battery_notes_types", counted)
    monkeypatch.setattr(battery, "battery_notes_types", counted, raising=False)
    await hass.data[DATA_BATTERY].async_options_changed()
    text = persistent_notification._async_get_or_create_notifications(hass)[PERSISTENT_BATTERY_ID]["message"]
    assert "CR2450" in text and "AA0" not in text and all(f"AA{i}" in text for i in (1, 2, 3))
    assert len(passes) == 1


async def test_device_setting_roundtrip(hass: HomeAssistant, setup) -> None:  # noqa: F811
    from custom_components.device_panel.const import DATA_DEVICE_SETTINGS
    from custom_components.device_panel.devices import async_list_devices, async_set_device_settings

    a = _device(hass, "Kontakt")
    _bn_sensor(hass, a, "CR2032")
    await async_set_device_settings(hass, a.id, battery_type="  2× AAA ")
    assert hass.data[DATA_DEVICE_SETTINGS]["battery_type"] == {a.id: "2× AAA"}
    result = await async_list_devices(hass)
    row = next((d for d in result["devices"] if d["id"] == a.id), None)
    assert row is not None
    assert row["battery_type_setting"] == "2× AAA" and row["battery_type_bn"] == "CR2032"
    await async_set_device_settings(hass, a.id, battery_type="")
    assert hass.data[DATA_DEVICE_SETTINGS]["battery_type"] == {}


@pytest.mark.parametrize(
    ("raw", "stored"),
    [("2\u00d7\u00a0AAA", "2\u00d7 AAA"), ("CR\u200b2032", "CR2032"), ("2\u00d7  AAA", "2\u00d7  AAA"), ("\u200b", None), ("\u00a0\u200b\u00a0", None)],
)
async def test_pasted_value_survives_the_restart(hass: HomeAssistant, setup, raw: str, stored: str | None) -> None:  # noqa: F811
    """Aus dem Web kopiert: geschützte Leerzeichen und unsichtbare Zeichen liess das Laden nicht zu, der Wert war nach dem Neustart weg."""
    from custom_components.device_panel.const import DATA_DEVICE_SETTINGS, DATA_TYPE_OVERRIDES
    from custom_components.device_panel.devices import async_load_type_overrides, async_set_device_settings

    a = _device(hass, "Kontakt")
    await async_set_device_settings(hass, a.id, battery_type=raw)
    assert hass.data[DATA_DEVICE_SETTINGS]["battery_type"].get(a.id) == stored
    del hass.data[DATA_DEVICE_SETTINGS], hass.data[DATA_TYPE_OVERRIDES]
    await async_load_type_overrides(hass)
    assert hass.data[DATA_DEVICE_SETTINGS]["battery_type"].get(a.id) == stored


def test_module_constants() -> None:
    assert battery_type.BN_PLATFORM == "battery_notes" and battery_type.BN_SUFFIX == "_battery_type"
