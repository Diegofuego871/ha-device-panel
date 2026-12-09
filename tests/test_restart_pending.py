"""Neustart nötig nach einem Update (2.212.0): Version auf der Platte gegen die laufende (geladene) Version."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.device_panel import restart_pending
from custom_components.device_panel.const import DOMAIN


def _write(folder: Path, version: str | None, name: str = "Alarmageddon") -> None:
    folder.mkdir(parents=True, exist_ok=True)
    data: dict[str, Any] = {"domain": folder.name, "name": name}
    if version is not None:
        data["version"] = version
    (folder / "manifest.json").write_text(json.dumps(data), encoding="utf-8")


def test_scan_reports_only_differing_versions(tmp_path: Path) -> None:
    _write(tmp_path / "a", "0.23.0")
    _write(tmp_path / "b", "1.0.0", "Bee")
    _write(tmp_path / "c", None, "Ohne Version")
    (tmp_path / "d").mkdir()
    (tmp_path / "e").mkdir()
    (tmp_path / "e" / "manifest.json").write_text("{kaputt", encoding="utf-8")
    entries = [
        ("a", str(tmp_path / "a"), "0.22.0", "a"),  # Platte neuer: Neustart nötig
        ("b", str(tmp_path / "b"), "1.0.0", "Bee"),  # gleich: nichts
        ("c", str(tmp_path / "c"), "1.0.0", "c"),  # Platte ohne Version: nichts
        ("d", str(tmp_path / "d"), "1.0.0", "d"),  # keine Datei: nichts
        ("e", str(tmp_path / "e"), "1.0.0", "e"),  # kaputte Datei: nichts
        ("f", str(tmp_path / "f"), None, "f"),  # laufende Version unbekannt: nichts
    ]
    assert restart_pending.scan(entries) == [{"domain": "a", "name": "Alarmageddon", "running": "0.22.0", "installed": "0.23.0"}]


async def test_pending_uses_loaded_version_and_skips_unloaded(hass: HomeAssistant, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _write(tmp_path / "alarm", "0.23.0")
    _write(tmp_path / "idle", "2.0.0", "Nicht geladen")
    _write(tmp_path / "same", "3.0.0", "Gleich")
    comps = {
        "alarm": SimpleNamespace(domain="alarm", name="Alarmageddon", version="0.22.0", file_path=tmp_path / "alarm"),
        "idle": SimpleNamespace(domain="idle", name="Nicht geladen", version="1.0.0", file_path=tmp_path / "idle"),
        "same": SimpleNamespace(domain="same", name="Gleich", version="3.0.0", file_path=tmp_path / "same"),
    }

    async def fake_custom(_hass: HomeAssistant) -> dict[str, Any]:
        return comps

    monkeypatch.setattr(restart_pending, "async_get_custom_components", fake_custom)
    hass.config.components.add("alarm")
    hass.config.components.add("same")
    # "idle" ist nicht geladen: braucht keinen Neustart, auch wenn die Platte neuer ist
    result = await restart_pending.async_pending(hass)
    assert [r["domain"] for r in result] == ["alarm"]
    assert result[0]["running"] == "0.22.0" and result[0]["installed"] == "0.23.0"
    # Nach dem Neustart trägt die laufende Fassung die neue Version: nichts mehr offen
    comps["alarm"].version = "0.23.0"
    assert await restart_pending.async_pending(hass) == []


async def test_pending_survives_a_failing_loader(hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch) -> None:
    async def boom(_hass: HomeAssistant) -> dict[str, Any]:
        raise RuntimeError("kaputt")

    monkeypatch.setattr(restart_pending, "async_get_custom_components", boom)
    assert await restart_pending.async_pending(hass) == []


async def test_cached_answer_for_the_device_list_and_fresh_for_the_app(hass: HomeAssistant, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Die Geräteliste (alle paar Sekunden) liest das manifest.json höchstens alle CACHE_S neu; die App "Updates" immer frisch (seit 2.254.0)."""
    _write(tmp_path / "alarm", "0.22.0")
    comps = {"alarm": SimpleNamespace(domain="alarm", name="Alarmageddon", version="0.22.0", file_path=tmp_path / "alarm")}

    async def fake_custom(_hass: HomeAssistant) -> dict[str, Any]:
        return comps

    monkeypatch.setattr(restart_pending, "async_get_custom_components", fake_custom)
    hass.config.components.add("alarm")
    assert await restart_pending.async_pending(hass, cached=True) == []
    # Update auf der Platte: die Geräteliste sieht es erst nach der Zwischenspeicherung, die App sofort
    _write(tmp_path / "alarm", "0.23.0")
    assert await restart_pending.async_pending(hass, cached=True) == []
    assert [r["domain"] for r in await restart_pending.async_pending(hass)] == ["alarm"]
    # Die frische Antwort füllt auch den Zwischenspeicher
    assert [r["domain"] for r in await restart_pending.async_pending(hass, cached=True)] == ["alarm"]
    # Nach CACHE_S wird wieder gelesen
    later = restart_pending.time.monotonic() + restart_pending.CACHE_S + 1
    monkeypatch.setattr(restart_pending, "time", SimpleNamespace(monotonic=lambda: later))
    _write(tmp_path / "alarm", "0.22.0")
    assert await restart_pending.async_pending(hass, cached=True) == []


async def test_device_list_carries_the_restart_hint(hass: HomeAssistant, hass_ws_client, monkeypatch: pytest.MonkeyPatch) -> None:
    """list_devices liefert restart_needed (seit 2.254.0): der Punkt am Launcher hängt nicht mehr an der Update-Entität von HACS."""
    pending = [{"domain": "alarm", "name": "Alarmageddon", "running": "0.22.0", "installed": "0.23.0"}]
    seen: list[bool] = []

    async def fake_pending(_hass: HomeAssistant, cached: bool = False) -> list[dict[str, str]]:
        seen.append(cached)
        return pending

    monkeypatch.setattr("custom_components.device_panel.async_restart_needed", fake_pending)
    entry = MockConfigEntry(domain=DOMAIN, title="Device Panel", options={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/list_devices"})
    result = (await client.receive_json())["result"]
    assert result["restart_needed"] == pending and seen == [True]


async def test_any_failure_means_nothing_pending(hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch) -> None:
    """Der Hinweis hängt an der Geräteliste: ein unerwarteter Fehler beim Lesen darf sie nie kosten (Befund der Prüfung, 2.254.1)."""

    async def fine(_hass: HomeAssistant) -> dict[str, Any]:
        return {"alarm": SimpleNamespace(domain="alarm", name="A", version="1", file_path=Path("/nirgends"))}

    def boom(_entries: list) -> list:
        raise RuntimeError("unerwartet")

    monkeypatch.setattr(restart_pending, "async_get_custom_components", fine)
    monkeypatch.setattr(restart_pending, "scan", boom)
    hass.config.components.add("alarm")
    assert await restart_pending.async_pending(hass) == []
    assert await restart_pending.async_pending(hass, cached=True) == []


async def test_no_hint_while_the_marketplace_is_still_installing(hass: HomeAssistant, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Der Marketplace schreibt das neue manifest.json früh, die Zeile in der App steht noch bei "Update läuft: 50 %" (Bild des Nutzers, 2.254.3):
    ein Neustart in diesem Augenblick bräche das Update ab. Der Hinweis erscheint erst, wenn die Update-Entität nicht mehr läuft.
    """
    _write(tmp_path / "alarm", "1.156.0")
    comps = {"alarm": SimpleNamespace(domain="alarm", name="Alarmageddon", version="1.154.0", file_path=tmp_path / "alarm")}

    async def fake_custom(_hass: HomeAssistant) -> dict[str, Any]:
        return comps

    monkeypatch.setattr(restart_pending, "async_get_custom_components", fake_custom)
    hass.config.components.add("alarm")
    entity = er.async_get(hass).async_get_or_create("update", "marketplace", "alarm_update", suggested_object_id="alarm_update").entity_id
    hass.states.async_set(entity, "on", {"installed_version": "1.154.0", "latest_version": "1.156.0", "in_progress": 50})
    # Läuft: nichts, auch nicht aus dem Zwischenspeicher
    assert await restart_pending.async_pending(hass) == []
    assert await restart_pending.async_pending(hass, cached=True) == []
    # Fertig: der Hinweis ist sofort da (kein Warten auf den Zwischenspeicher)
    hass.states.async_set(entity, "off", {"installed_version": "1.156.0", "latest_version": "1.156.0", "in_progress": False})
    assert [r["domain"] for r in await restart_pending.async_pending(hass, cached=True)] == ["alarm"]
    # Das Update einer anderen Quelle (Gerät, Firmware) hält den Hinweis nicht zurück
    other = er.async_get(hass).async_get_or_create("update", "hue", "fw", suggested_object_id="fw").entity_id
    hass.states.async_set(other, "on", {"in_progress": 30})
    assert [r["domain"] for r in await restart_pending.async_pending(hass)] == ["alarm"]


async def test_ws_quick_state_reads_fresh(hass: HomeAssistant, hass_ws_client, monkeypatch) -> None:
    """2.258.0: `quick_state` (Zahl der Updates, Neustart-Hinweis) liest frisch und ignoriert den Zwischenspeicher der Geräteliste."""
    from custom_components.device_panel.const import DOMAIN  # noqa: PLC0415

    answers = iter([[], [{"domain": "a", "name": "A", "running": "1", "installed": "2"}]])

    async def fake_scan(_hass):
        return next(answers)

    monkeypatch.setattr(restart_pending, "_scan_loaded", fake_scan)
    hass.data.pop(restart_pending._CACHE_KEY, None)
    # Vorher gelesen und zwischengespeichert: die Geräteliste (cached) bekäme jetzt noch bis zu CACHE_S lang die leere Antwort
    assert await restart_pending.async_pending(hass, cached=True) == []
    entry = MockConfigEntry(domain=DOMAIN, title="Device Panel", options={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/quick_state"})
    result = (await client.receive_json())["result"]
    assert result["restart_needed"] == [{"domain": "a", "name": "A", "running": "1", "installed": "2"}]
    assert isinstance(result["updates"], int)
    # Die frische Antwort steht danach auch im Zwischenspeicher: die Geräteliste springt nicht zurück
    assert (await restart_pending.async_pending(hass, cached=True))[0]["domain"] == "a"
