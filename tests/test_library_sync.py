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


def test_repository_copy_is_valid() -> None:
    """Die Datei im Repository: gültig für die Integration, gross genug, mit Lizenz daneben."""
    data = json.loads(DATA.read_text(encoding="utf-8"))
    devices, ignored = battery_library.parse_library(data)
    assert len(devices) >= sync.MIN_DEVICES and "unifi" in ignored
    assert (DATA.parent / "LICENSE-battery-library").read_text(encoding="utf-8").startswith("MIT License")
    # Die Integration lädt genau diese Datei
    assert battery_library.URL == "https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/data/battery_library.json"
