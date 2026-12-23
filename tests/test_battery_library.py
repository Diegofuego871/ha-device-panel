"""Batterietyp aus der Bibliothek von Battery Notes (seit 2.264.0): Lesen der Datei, Zuordnung wie Battery Notes, Abruf und Reihenfolge der Quellen."""

from __future__ import annotations

import json
import time

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.device_panel import battery_library
from custom_components.device_panel.battery_library import LibDevice, match, parse_library
from custom_components.device_panel.battery_type import battery_type_of
from custom_components.device_panel.const import DOMAIN

from .test_outage_notify import setup  # noqa: F401  (Fixture "setup")

LIBRARY = {
    "version": 1,
    "ignored_domains": ["unifi"],
    "devices": [
        {"manufacturer": "Beispiel AG", "model": "Fensterkontakt FK1", "battery_type": "CR2032"},
        {"manufacturer": "Beispiel AG", "model": "Thermostat", "battery_type": "AA", "battery_quantity": 2},
        {"manufacturer": "Beispiel AG", "model": "Thermostat", "model_id": "T2", "battery_type": "AAA", "battery_quantity": 3},
        {"manufacturer": "Beispiel AG", "model": "Melder", "model_match_method": "startswith", "battery_type": "CR123A"},
        {"manufacturer": "Beispiel AG", "model": "Taster", "battery_type": "CR2032"},
        {"manufacturer": "Beispiel AG", "model": "Taster", "battery_type": "CR2450"},
        {"manufacturer": "Beispiel AG", "model": "Handbuch", "battery_type": "MANUAL"},
        {"manufacturer": "Beispiel AG", "model": "Staubsauger", "battery_type": "Rechargeable"},
        {"manufacturer": "Beispiel AG", "model": "Kaputt", "battery_type": "AA", "battery_quantity": "zwei"},
        {"manufacturer": "Beispiel AG", "battery_type": "AA"},
        "kein Eintrag",
    ],
}


def _device(hass: HomeAssistant, name: str, domain: str = "test", **kwargs) -> dr.DeviceEntry:
    entry = MockConfigEntry(domain=domain, title=name)
    entry.add_to_hass(hass)
    return dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={(domain, name)}, name=name, **kwargs)


def _lib(hass: HomeAssistant) -> battery_library.BatteryLibrary:
    return hass.data[battery_library.DATA_KEY]


def test_parse_library() -> None:
    devices, ignored = parse_library(LIBRARY)
    names = [(d.model, d.text) for d in devices]
    # MANUAL ("von Hand"), ungültige Anzahl und Einträge ohne Modell fallen weg; die Anzahl kommt vor den Typ
    assert ("Handbuch", "MANUAL") not in names and all(m != "Kaputt" for m, _ in names)
    assert ("Thermostat", "2× AA") in names and ("Fensterkontakt FK1", "CR2032") in names and ("Staubsauger", "Rechargeable") in names
    assert ignored == {"unifi"}
    assert parse_library({"devices": []}) == ([], set())


def test_match_like_battery_notes() -> None:
    devices, _ = parse_library(LIBRARY)
    found = lambda model, model_id=None, hw=None: (m.text if (m := match(devices, model, model_id, hw)) else None)  # noqa: E731
    # Genau, Gross- und Kleinschreibung egal
    assert found("fensterkontakt fk1") == "CR2032"
    # Modellanfang
    assert found("Melder Pro 2") == "CR123A"
    # Ohne eigene Modell-ID nur der allgemeine Eintrag; mit passender Modell-ID der genaue
    assert found("Thermostat") == "2× AA"
    assert found("Thermostat", "T2") == "3× AAA"
    # Widersprüchliche Treffer: lieber keiner als ein falscher
    assert found("Taster") is None
    assert found("Unbekannt") is None
    assert match([LibDevice("X", "Y", None, "M1", None, "AA", 1)], "Y", None, None) is None


async def test_refresh_and_lookup(hass: HomeAssistant, setup, battery_library_offline, hass_ws_client) -> None:  # noqa: F811
    from custom_components.device_panel.devices import async_list_devices  # noqa: PLC0415

    battery_library_offline["raw"] = json.dumps(LIBRARY).encode()
    contact = _device(hass, "Kontakt Flur", manufacturer="Beispiel AG", model="Fensterkontakt FK1")
    unifi = _device(hass, "Kamera", domain="unifi", manufacturer="Beispiel AG", model="Fensterkontakt FK1")
    lib = _lib(hass)
    assert lib.active() and lib.count == 0
    assert await lib.async_refresh()
    assert lib.count == 7 and lib.error is None and lib.fetched is not None
    calls = battery_library_offline["calls"]
    # Einmal am Tag: ein zweiter Aufruf holt nichts
    assert not await lib.async_refresh() and battery_library_offline["calls"] == calls
    assert lib.lookup(contact, "test") == "CR2032"
    # Ausgenommene Integration der Bibliothek (wie bei Battery Notes)
    assert lib.lookup(unifi, "unifi") is None
    # Geräteliste und Meldung
    rows = {d["id"]: d for d in (await async_list_devices(hass))["devices"]}
    if contact.id in rows:
        assert rows[contact.id]["battery_type_lib"] == "CR2032"
    assert battery_type_of(hass, contact.id, {}) == "CR2032"
    assert battery_type_of(hass, contact.id, {contact.id: "CR2450"}) == "CR2450"
    # Stand für die Einstellungen
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/get_options"})
    info = (await client.receive_json())["result"]["battery_library"]
    assert info["enabled"] is True and info["bn_installed"] is False and info["count"] == 7


async def test_error_keeps_old_and_waits(hass: HomeAssistant, setup, battery_library_offline) -> None:  # noqa: F811
    lib = _lib(hass)
    battery_library_offline["raw"] = json.dumps(LIBRARY).encode()
    assert await lib.async_refresh(force=True)
    battery_library_offline["raw"] = None
    battery_library_offline["error"] = "HTTP 503"
    assert not await lib.async_refresh(force=True)
    assert lib.error == "HTTP 503" and lib.count == 7
    # Nach einem Fehler erst eine Stunde später wieder
    lib.fetched = time.time() - 2 * battery_library.REFRESH_S
    calls = battery_library_offline["calls"]
    assert not await lib.async_refresh() and battery_library_offline["calls"] == calls
    # Dauerstörung: die Pause verdoppelt sich (1, 2, 4 … Stunden, höchstens ein Tag)
    assert lib.fails == 1 and lib.retry_after() == 3600 and lib.info()["failed_at"] is not None
    assert not await lib.async_refresh(force=True) and lib.retry_after() == 7200
    lib.fails = 10
    assert lib.retry_after() == battery_library.REFRESH_S
    # Kaputte Datei: ebenso ein Fehler, die alte Fassung bleibt
    battery_library_offline["raw"] = b"{kein json"
    assert not await lib.async_refresh(force=True) and lib.count == 7 and lib.error
    # Wieder erreichbar: Fehler und Pause zurückgesetzt
    battery_library_offline["raw"] = json.dumps(LIBRARY).encode()
    assert await lib.async_refresh(force=True) and lib.error is None and lib.fails == 0 and lib.info()["failed_at"] is None


async def test_off_or_battery_notes_no_download(hass: HomeAssistant, setup, battery_library_offline) -> None:  # noqa: F811
    lib = _lib(hass)
    battery_library_offline["raw"] = json.dumps(LIBRARY).encode()
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    hass.config_entries.async_update_entry(entry, options={**entry.options, "battery_library": False})
    await hass.async_block_till_done()
    assert not lib.active() and not await lib.async_refresh(force=True) and battery_library_offline["calls"] == 0
    contact = _device(hass, "Kontakt", manufacturer="Beispiel AG", model="Fensterkontakt FK1")
    assert battery_type_of(hass, contact.id, {}) is None
    # Wieder an: lädt gleich (nicht erst bei der Stunden-Prüfung)
    hass.config_entries.async_update_entry(entry, options={**entry.options, "battery_library": True})
    await hass.async_block_till_done()
    assert battery_library_offline["calls"] == 1 and lib.count == 7
    assert battery_type_of(hass, contact.id, {}) == "CR2032"
    # Battery Notes installiert: seine Werte gelten, die Bibliothek ruht
    hass.config.components.add("battery_notes")
    assert not lib.active() and not await lib.async_refresh(force=True) and battery_library_offline["calls"] == 1
    assert battery_type_of(hass, contact.id, {}) is None
    assert lib.info()["bn_installed"] is True


async def test_stored_library_after_restart(hass: HomeAssistant, setup, battery_library_offline) -> None:  # noqa: F811
    lib = _lib(hass)
    battery_library_offline["raw"] = json.dumps(LIBRARY).encode()
    assert await lib.async_refresh(force=True)
    await hass.async_block_till_done()
    # Neuer Start ohne Netz: die gespeicherte Fassung gilt sofort
    again = battery_library.BatteryLibrary(hass)
    await again.async_start()
    try:
        assert again.count == 7 and again.fetched == lib.fetched
        device = _device(hass, "Thermostat Bad", manufacturer="Beispiel AG", model="Thermostat")
        assert again.lookup(device, "test") == "2× AA"
    finally:
        await again.async_stop()


async def test_search(hass: HomeAssistant, setup, battery_library_offline, hass_ws_client) -> None:  # noqa: F811
    """Suche im Geräte-Fenster (2.267.0): alle Wörter, Hersteller des Geräts zuerst, lädt bei Bedarf einmal (auch mit Battery Notes)."""
    battery_library_offline["raw"] = json.dumps(LIBRARY).encode()
    hass.config.components.add("battery_notes")
    lib = _lib(hass)
    assert lib.count == 0 and not lib.active()
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/battery_library_search", "query": "thermostat aaa", "manufacturer": "Beispiel AG"})
    result = (await client.receive_json())["result"]
    assert result["enabled"] is True and result["count"] == 7 and result["total"] == 1
    assert result["items"] == [{"manufacturer": "Beispiel AG", "model": "Thermostat", "model_id": "T2", "hw_version": None, "type": "3× AAA"}]
    # Battery Notes installiert: geladen für die Suche, für die Geräte gilt sie trotzdem nicht
    contact = _device(hass, "Kontakt", manufacturer="Beispiel AG", model="Fensterkontakt FK1")
    assert battery_type_of(hass, contact.id, {}) is None
    # Leere Suche: nichts; Grenze der Treffer
    assert lib.search("  ") == ([], 0)
    items, total = lib.search("beispiel", limit=2)
    assert len(items) == 2 and total == 7
    # Schalter aus: keine Suche, kein Abruf
    calls = battery_library_offline["calls"]
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    hass.config_entries.async_update_entry(entry, options={**entry.options, "battery_library": False})
    await hass.async_block_till_done()
    await client.send_json({"id": 2, "type": f"{DOMAIN}/battery_library_search", "query": "thermostat"})
    result = (await client.receive_json())["result"]
    assert result["enabled"] is False and result["items"] == [] and battery_library_offline["calls"] == calls


async def test_search_failure_does_not_retry_each_key(hass: HomeAssistant, setup, battery_library_offline) -> None:  # noqa: F811
    lib = _lib(hass)
    await lib.async_ensure_loaded()
    await lib.async_ensure_loaded()
    assert battery_library_offline["calls"] == 1 and lib.count == 0 and lib.error == "offline"


async def test_search_waits_for_a_running_download(hass: HomeAssistant, setup, monkeypatch) -> None:  # noqa: F811
    """Sucht jemand, während der erste Abruf läuft: ein Abruf, beide Suchen mit Treffern statt "nichts geladen"; beim Entladen kommt eine Antwort."""
    import asyncio

    go, calls = asyncio.Event(), []

    async def slow(_hass: HomeAssistant) -> tuple[bytes, None]:
        calls.append(1)
        await go.wait()
        return json.dumps(LIBRARY).encode(), None

    monkeypatch.setattr(battery_library, "_async_download", slow)
    lib = battery_library.get(hass)
    lib._tick()
    waiting = [asyncio.create_task(lib.async_ensure_loaded()) for _ in range(2)]
    for _ in range(3):
        await asyncio.sleep(0)
    assert not any(t.done() for t in waiting)
    go.set()
    await asyncio.gather(*waiting)
    assert len(calls) == 1 and lib.count == 7
    lib._by_manufacturer, lib.count, lib._attempt = {}, 0, None
    go.clear()
    last = asyncio.create_task(lib.async_ensure_loaded())
    for _ in range(3):
        await asyncio.sleep(0)
    await lib.async_stop()
    await asyncio.wait_for(last, 5)
