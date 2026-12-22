"""
Verträglichkeit mit verschiedenen Home-Assistant-Versionen beim Gerät-Register.

Zweite Veraltung (HA 2026.10, Log des Nutzers): `device_registry.devices` als Abbildung zu
benutzen (`.values()`, `.get()`, `[…]`) meldet ebenfalls; die Sammlung wird iteriert und liefert
dann die Einträge. Ältere HA liefern beim Iterieren die IDs, dort bleibt `.values()`.

Seit HA 2026.8 hat ein Gerät genau einen Eintrag (`config_entry_id`); die Eigenschaften
`config_entries` und `primary_config_entry` sind veraltet. Ab HA 2026.10 meldet jedes Lesen
davon zur Laufzeit (`report_usage` untersucht dazu den Aufrufstapel). Das Panel liest sie
pro Gerät mehrfach je Abfrage: bei einigen hundert Geräten Tausende Meldungen, die den
Event-Loop von Home Assistant minutenlang blockieren. Darum nie `config_entries` direkt
lesen, sondern `device_entry_ids()` (tests/test_compat.py prüft den Quelltext).

Dritte Veraltung: `async_get_device()` meldet ab HA 2026.9 ebenso bei jedem Aufruf und fällt mit
2027.8 weg; dafür `device_by_connections()`.
"""

from __future__ import annotations

from typing import Any

_MISSING = object()


def device_entry_ids(device: Any) -> list[str]:
    """
    IDs der Config-Einträge eines Geräts. Neue HA: `config_entry_id`. Ältere HA (und
    zusammengesetzte Geräte alter IDs, bei denen das Lesen nicht meldet): `config_entries`.
    """
    if not getattr(device, "is_composite_device", False):
        entry_id = getattr(device, "config_entry_id", _MISSING)
        if entry_id is not _MISSING:
            return [entry_id] if entry_id else []
    return list(device.config_entries)


def device_primary_entry_id(device: Any) -> str | None:
    """Config-Eintrag, nach dem Integration und Ausschlüsse eines Geräts gehen."""
    if not getattr(device, "is_composite_device", False):
        entry_id = getattr(device, "config_entry_id", _MISSING)
        if entry_id is not _MISSING:
            return entry_id or None
    return getattr(device, "primary_config_entry", None) or next(iter(device.config_entries), None)


def device_by_connections(dev_reg: Any, connections: set[tuple[str, str]]) -> Any:
    """
    Gerät mit einer der Verbindungen oder None. HA ab 2026.8: `async_get_devices` (alle Treffer), davor `async_get_device`. Sind mehrere Treffer
    die Teile eines früheren Sammelgeräts, gilt wie bei `async_get_device` das Sammelgerät mit seiner alten Kennung, sonst der erste.
    """
    if not hasattr(dev_reg, "async_get_devices"):
        return dev_reg.async_get_device(connections=connections)
    found = dev_reg.async_get_devices(connections=connections)
    if len(found) > 1:
        whole = {getattr(device, "composite_device_id", None) for device in found}
        if len(whole) == 1 and (old_id := next(iter(whole))) is not None and (device := dev_reg.async_get(old_id)) is not None:
            return device
    return found[0] if found else None


def registry_devices(dev_reg: Any) -> list[Any]:
    """
    Alle Geräte des Registers. Neue HA: Iterieren liefert die Einträge (`.values()` meldet).
    Ältere HA: Iterieren liefert die IDs, dann gilt `.values()`.
    """
    devices = dev_reg.devices
    items = list(devices)
    if items and isinstance(items[0], str):
        return list(devices.values())
    return items
