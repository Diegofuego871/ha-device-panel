"""Eigene Kopie der öffentlichen Bibliothek (seit 2.265.0): Prüfskript des täglichen Abgleichs und die Datei im Repository."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from custom_components.device_panel import battery_library

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "battery_library.json"
_spec = importlib.util.spec_from_file_location("battery_library_sync", ROOT / ".github" / "scripts" / "battery_library_sync.py")
sync = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sync)


def _upstream(n: int, **extra) -> dict:
    devices = [{"manufacturer": f"Hersteller {i % 7}", "model": f"Modell {i}", "battery_type": "CR2032"} for i in range(n)]
    return {"$schema": "./schema.json", "version": 1, "ignored_domains": ["unifi"], "devices": devices, **extra}


def _raw(data) -> bytes:
    return json.dumps(data, ensure_ascii=False).encode()


def test_build_keeps_valid_drops_single_invalid() -> None:
    data = _upstream(1000)
    data["devices"][0] = {"manufacturer": "X", "model": "Y", "battery_type": "AA", "battery_quantity": 2, "model_id": "", "hw_version": "10"}
    data["devices"][1] = {"manufacturer": "X", "model": "Y", "battery_type": "AA", "unbekannt": 1}
    data["devices"][2] = {"manufacturer": "X", "model": "Y\n", "battery_type": "AA"}
    lib = sync.build(_raw(data), None)
    assert len(lib["devices"]) == 998 and lib["ignored_domains"] == ["unifi"]
    # Feste Feldfolge, leere Modell-ID bleibt (wie bei Battery Notes), "$schema" und "version" fallen weg
    assert lib["devices"][0] == {"manufacturer": "X", "model": "Y", "model_id": "", "hw_version": "10", "battery_type": "AA", "battery_quantity": 2}
    assert "version" not in lib and lib["source"] == sync.UPSTREAM


@pytest.mark.parametrize(
    ("raw", "reason"),
    [
        (b"{kein json", "JSON"),
        (_raw({"devices": "nein"}), "Geräteliste"),
        (_raw(_upstream(100)), "zu wenige"),
        (b" " * (sync.MAX_BYTES + 1), "zu gross"),
    ],
)
def test_build_rejects(raw: bytes, reason: str) -> None:
    with pytest.raises(sync.Rejected, match=reason):
        sync.build(raw, None)


def test_build_rejects_many_invalid() -> None:
    data = _upstream(1000)
    for i in range(60):
        data["devices"][i] = {"manufacturer": "X"}
    with pytest.raises(sync.Rejected, match="ungültige"):
        sync.build(_raw(data), None)


def test_brake_on_shrink() -> None:
    previous = {"devices": [{}] * 2000}
    assert len(sync.build(_raw(_upstream(1700)), previous)["devices"]) == 1700
    with pytest.raises(sync.Rejected, match="geschrumpft"):
        sync.build(_raw(_upstream(1500)), previous)


def test_brake_on_many_changed_types(monkeypatch: pytest.MonkeyPatch) -> None:
    previous = sync.build(_raw(_upstream(1000)), None)
    data = _upstream(1000)
    for device in data["devices"][:100]:
        device["battery_type"] = "AAA"
    assert len(sync.build(_raw(data), previous)["devices"]) == 1000
    data["devices"][100]["battery_quantity"] = 2
    with pytest.raises(sync.Rejected, match="geänderte Batterietypen"):
        sync.build(_raw(data), previous)
    # Neue Einträge zählen nicht, und nach Durchsicht lässt sich die Änderung übernehmen
    grown = _upstream(1500)
    assert len(sync.build(_raw(grown), previous)["devices"]) == 1500
    monkeypatch.setenv("ALLOW_CHANGES", "1")
    assert len(sync.build(_raw(data), previous)["devices"]) == 1000


def test_main_writes_only_on_change(tmp_path) -> None:
    source, target = tmp_path / "up.json", tmp_path / "data" / "lib.json"
    source.write_bytes(_raw(_upstream(600)))
    assert sync.main(["x", str(source), str(target)]) == 0
    first = target.read_text(encoding="utf-8")
    # Ein Gerät pro Zeile (kurze Unterschiede im Git-Verlauf), gültiges JSON
    assert first.count('{"manufacturer"') == 600 and len(json.loads(first)["devices"]) == 600
    mtime = target.stat().st_mtime_ns
    assert sync.main(["x", str(source), str(target)]) == 0 and target.stat().st_mtime_ns == mtime
    # Abgelehnt: bisherige Datei bleibt, Exit 1
    source.write_bytes(_raw(_upstream(100)))
    assert sync.main(["x", str(source), str(target)]) == 1 and target.read_text(encoding="utf-8") == first


def _own(*devices) -> bytes:
    return _raw({"comment": "Test", "devices": list(devices)})


def test_merge_own_entries() -> None:
    """Eigene Einträge (2.267.0): gleicher Schlüssel ersetzt (Gross- und Kleinschreibung egal), sonst kommt er sortiert dazu."""
    data = _upstream(600)
    data["devices"][3] = {"manufacturer": "Hersteller 3", "model": "Modell 3", "battery_type": "MANUAL"}
    lib = sync.build(
        _raw(data),
        None,
        _own(
            {"manufacturer": "hersteller 3", "model": "MODELL 3", "battery_type": "CR2450"},
            {"manufacturer": "Shelly", "model": "BLU H&T", "battery_type": "CR2032"},
            {"manufacturer": "Aqara", "model": "Aqara Vibration Sensor T1", "battery_type": "CR2032"},
        ),
    )
    assert lib["own"] == {"file": "battery_library_own.json", "replaced": 1, "added": 2}
    assert len(lib["devices"]) == 602 and lib["devices"][3]["battery_type"] == "CR2450"
    assert [x["manufacturer"] for x in lib["devices"][-2:]] == ["Aqara", "Shelly"]


@pytest.mark.parametrize(
    ("own", "reason"),
    [
        (_own({"manufacturer": "X"}), "ungültig"),
        (_own({"manufacturer": "X", "model": "Y", "battery_type": "AA"}, {"manufacturer": "x", "model": "y", "battery_type": "AAA"}), "doppelt"),
        (b"{kaputt", "JSON"),
    ],
)
def test_own_entries_must_be_valid(own: bytes, reason: str) -> None:
    """Die eigene Datei pflegen wir selbst: ein Fehler darin lässt den Lauf fehlschlagen, statt still etwas wegzulassen."""
    with pytest.raises(sync.Rejected, match=reason):
        sync.build(_raw(_upstream(600)), None, own)


def test_repository_copy_is_valid() -> None:
    """Die Datei im Repository: gültig für die Integration, gross genug, mit Lizenz daneben."""
    data = json.loads(DATA.read_text(encoding="utf-8"))
    devices, ignored = battery_library.parse_library(data)
    assert len(devices) >= sync.MIN_DEVICES and "unifi" in ignored
    assert (DATA.parent / "LICENSE-battery-library").read_text(encoding="utf-8").startswith("MIT License")
    # Die eigenen Einträge sind gültig und stecken in der zusammengeführten Datei
    own = sync.own_devices((DATA.parent / "battery_library_own.json").read_bytes())
    merged = {sync._key(x) for x in data["devices"]}
    assert own and all(sync._key(x) in merged for x in own)
    # Die Integration lädt genau diese Datei
    assert battery_library.URL == "https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/data/battery_library.json"
