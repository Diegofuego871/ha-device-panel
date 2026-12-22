"""
Batterietyp eines Geräts (seit 2.263.0, Issue #10): welche Batterie das Gerät braucht, zum Beispiel "CR2032" oder "2× AAA".

Drei Quellen: ein eigener Wert am Gerät (Reiter "Einstellungen" › "Batterie", gilt zuerst), die Integration Battery Notes und, ohne Battery
Notes, deren offene Bibliothek (battery_library.py, seit 2.264.0). Diese legt je Gerät einen
Sensor an (Plattform "battery_notes", eindeutige Kennung mit der Endung "_battery_type", am Gerät selbst); sein Zustand ist Typ und Anzahl in einem Text
("2× AAA", bei einer Batterie nur "CR2032"). Das Panel liest ihn nur; an Battery Notes ändert es nichts.
"""

from __future__ import annotations

from typing import Any

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

BN_PLATFORM = "battery_notes"
BN_SUFFIX = "_battery_type"
# Eigener Wert: kurzer Text (Typ und Anzahl wie "2× AAA"); länger ist sicher ein Versehen
MAX_LEN = 40


def valid_battery_type(value: Any) -> bool:
    """Eigener Batterietyp: Text mit 1 bis MAX_LEN Zeichen, ohne Steuerzeichen."""
    return isinstance(value, str) and 0 < len(value.strip()) <= MAX_LEN and value.isprintable()


def battery_notes_types(hass: HomeAssistant) -> dict[str, str]:
    """Batterietyp je Gerät aus Battery Notes (Geräte-ID → "2× AAA"); leer ohne Battery Notes."""
    out: dict[str, str] = {}
    registry = er.async_get(hass)
    for entry in registry.entities.values():
        if entry.platform != BN_PLATFORM or not entry.device_id or not str(entry.unique_id).endswith(BN_SUFFIX) or entry.disabled_by:
            continue
        state = hass.states.get(entry.entity_id)
        value = state.state.strip() if state is not None else ""
        if value and value not in (STATE_UNKNOWN, STATE_UNAVAILABLE) and len(value) <= 80:
            out.setdefault(entry.device_id, value)
    return out


def battery_type_of(hass: HomeAssistant, device_id: str, own: dict[str, str] | None = None, notes: dict[str, str] | None = None) -> str | None:
    """
    Der Batterietyp, der für das Gerät gilt: der eigene Wert, sonst der von Battery Notes, sonst der aus der Bibliothek (seit 2.264.0), sonst keiner.
    notes: das Ergebnis von battery_notes_types, wenn der Aufrufer viele Geräte durchgeht (sonst liefe für jedes ein Durchgang über alle Entitäten).
    """
    if own and (value := own.get(device_id)):
        return value
    if value := (battery_notes_types(hass) if notes is None else notes).get(device_id):
        return value
    from .battery_library import library_type  # noqa: PLC0415 - Bibliothek nur, wenn die ersten zwei nichts haben

    return library_type(hass, device_id)
