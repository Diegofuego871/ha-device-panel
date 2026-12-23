"""Verträglichkeit mit HA 2026.10: veraltete Eigenschaften des Geräts nie lesen (1.31.1)."""

from __future__ import annotations

import re
from pathlib import Path
from types import SimpleNamespace

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.device_panel.compat import device_by_connections, device_entry_ids, device_primary_entry_id, registry_devices
from custom_components.device_panel.devices import DATA_BLE_SCANNERS, _ble_scanner_device

SRC = Path(__file__).parent.parent / "custom_components" / "device_panel"


class _Reporting:
    """Wie HA 2026.10: jedes Lesen der veralteten Eigenschaften wird gezählt."""

    def __init__(self, **attrs):
        self.reads = 0
        self.__dict__.update(attrs)

    @property
    def config_entries(self):
        self.reads += 1
        return {"old-entry"}

    @property
    def primary_config_entry(self):
        self.reads += 1
        return "old-entry"


def test_new_ha_reads_single_entry_without_deprecated_properties() -> None:
    device = _Reporting(config_entry_id="e1", is_composite_device=False)
    assert device_entry_ids(device) == ["e1"]
    assert device_primary_entry_id(device) == "e1"
    assert device.reads == 0


def test_new_ha_orphan_has_no_entry() -> None:
    device = _Reporting(config_entry_id=None, is_composite_device=False)
    assert device_entry_ids(device) == []
    assert device_primary_entry_id(device) is None
    assert device.reads == 0


def test_composite_device_reads_all_entries() -> None:
    # Zusammengesetztes Gerät: Lesen meldet nicht und liefert die Vereinigung.
    device = SimpleNamespace(config_entry_id=None, is_composite_device=True, config_entries={"a", "b"}, primary_config_entry="a")
    assert sorted(device_entry_ids(device)) == ["a", "b"]
    assert device_primary_entry_id(device) == "a"


def test_old_ha_falls_back_to_config_entries() -> None:
    device = SimpleNamespace(config_entries={"x"}, primary_config_entry="x")
    assert device_entry_ids(device) == ["x"]
    assert device_primary_entry_id(device) == "x"
    assert device_primary_entry_id(SimpleNamespace(config_entries=set())) is None


def test_registry_devices_old_and_new_style() -> None:
    old = SimpleNamespace(devices={"id1": "entry1", "id2": "entry2"})  # ältere HA: Iterieren liefert IDs
    assert registry_devices(old) == ["entry1", "entry2"]

    class _New(list):
        def values(self):  # meldet in HA 2026.10; darf nie aufgerufen werden
            raise AssertionError("values() gelesen")

    entries = [SimpleNamespace(id="e1"), SimpleNamespace(id="e2")]
    assert registry_devices(SimpleNamespace(devices=_New(entries))) == entries
    assert registry_devices(SimpleNamespace(devices={})) == []


async def test_registry_devices_with_real_registry(hass: HomeAssistant) -> None:
    source = MockConfigEntry(domain="test", title="t")
    source.add_to_hass(hass)
    reg = dr.async_get(hass)
    device = reg.async_get_or_create(config_entry_id=source.entry_id, identifiers={("test", "a")}, name="A")
    assert [d.id for d in registry_devices(reg)] == [device.id]


class _Registry2026:
    """Register ab HA 2026.8: async_get_devices liefert alle Treffer; async_get_device meldet ab 2026.9 bei jedem Aufruf und fällt mit 2027.8 weg."""

    def __init__(self, found: list, **by_id) -> None:
        self.found, self.by_id = found, by_id

    def async_get_devices(self, *, identifiers=None, connections=None, config_entry_id=None):
        assert connections
        return self.found

    def async_get(self, device_id):
        return self.by_id.get(device_id)

    def async_get_device(self, *_args, **_kwargs):
        raise AssertionError("async_get_device aufgerufen")


def test_device_by_connections_new_and_old_ha() -> None:
    wanted = {(dr.CONNECTION_BLUETOOTH, "AA:BB:CC:00:00:01")}
    one, two = SimpleNamespace(id="1", composite_device_id=None), SimpleNamespace(id="2", composite_device_id=None)
    assert device_by_connections(_Registry2026([]), wanted) is None
    assert device_by_connections(_Registry2026([one]), wanted) is one
    assert device_by_connections(_Registry2026([one, two]), wanted) is one
    # Teile eines früheren Sammelgeräts: wie bisher das Sammelgerät mit seiner alten Kennung; ein einzelner Teil steht für sich
    part_a, part_b = SimpleNamespace(id="a", composite_device_id="alt"), SimpleNamespace(id="b", composite_device_id="alt")
    whole = SimpleNamespace(id="alt")
    assert device_by_connections(_Registry2026([part_a, part_b], alt=whole), wanted) is whole
    assert device_by_connections(_Registry2026([part_a], alt=whole), wanted) is part_a
    # Ältere HA kennt nur async_get_device
    old = SimpleNamespace(async_get_device=lambda connections: one if connections == wanted else None)
    assert device_by_connections(old, wanted) is one


async def test_bluetooth_receiver_found_without_the_deprecated_call(hass: HomeAssistant, monkeypatch) -> None:
    """Name und Kennung des Empfängers bleiben, auch wenn es async_get_device nicht mehr gibt."""
    source = MockConfigEntry(domain="test", title="t")
    source.add_to_hass(hass)
    address = "AA:BB:CC:00:00:01"
    device = dr.async_get(hass).async_get_or_create(config_entry_id=source.entry_id, connections={(dr.CONNECTION_BLUETOOTH, address)}, name="Adapter")
    assert _ble_scanner_device(hass, address) == ("Adapter", device.id)
    hass.data.pop(DATA_BLE_SCANNERS)
    monkeypatch.setattr(dr, "async_get", lambda _hass: _Registry2026([device]))
    assert _ble_scanner_device(hass, address) == ("Adapter", device.id)
    # Innerhalb weniger Sekunden gilt die gemerkte Zuordnung (jedes Bluetooth-Gerät fragt für jeden Empfänger)
    monkeypatch.setattr(dr, "async_get", lambda _hass: _Registry2026([]))
    assert _ble_scanner_device(hass, address) == ("Adapter", device.id)
    hass.data.pop(DATA_BLE_SCANNERS)
    assert _ble_scanner_device(hass, address) is None


def test_no_direct_reads_of_deprecated_device_properties() -> None:
    """Ausser in compat.py liest kein Modul `config_entries` oder `primary_config_entry` eines Geräts."""
    bad = []
    for path in sorted(SRC.glob("*.py")):
        if path.name == "compat.py":
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            code = line.split("#", 1)[0]
            if re.search(r"\.devices\.(values|items|keys|get)\(|\.devices\[", code) and "dr." in code:
                bad.append(f"{path.name}:{number}: {line.strip()}")
            if ".async_get_device(" in code:
                bad.append(f"{path.name}:{number}: {line.strip()}")
            if re.search(r"(?<!hass)\.config_entries\b(?!\s+import)", code) or "primary_config_entry" in code or "config_entries_subentries" in code:
                bad.append(f"{path.name}:{number}: {line.strip()}")
    assert not bad, "\n".join(bad)


def test_no_lambda_as_timer_or_listener() -> None:
    """
    2.204.1 (LEARNINGS "Termine nie als lambda"): Eine lambda an async_call_later, async_track_* oder bus.async_listen läuft als Executor-Job
    in einem Thread; von dort wirft hass.async_create_task. Ziele sind @callback-Methoden oder Koroutinen, Argumente über functools.partial.
    """
    pattern = re.compile(r"(async_call_later|async_track_[a-z_]+|async_listen(?:_once)?|async_at_started)\((?:[^()]|\([^()]*\))*lambda")
    found = [
        f"{path.name}:{i}"
        for path in sorted(SRC.glob("*.py"))
        for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if pattern.search(line)
    ]
    assert not found, found
