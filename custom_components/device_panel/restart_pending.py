"""
Integrationen, die nach einem Update einen Neustart brauchen (seit 2.212.0).

Eine Integration aus HACS (oder von Hand) wird erst nach einem Neustart von Home Assistant aktiv: Der Code bleibt bis dahin der alte, und auch das
`manifest.json`, das Home Assistant beim Start gelesen hat, liegt im Arbeitsspeicher. Steht auf der Platte eine andere Version als im Speicher,
läuft noch die alte und es braucht einen Neustart. So erkennt es das Panel unabhängig davon, womit das Update kam (HACS, von Hand, Kopie).
Es zählt nur, was auch läuft: eine Integration, die nicht geladen ist, braucht keinen Neustart.
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_custom_components, async_get_loaded_integration, IntegrationNotLoaded

from .const import MARKET_PLATFORMS

_LOGGER = logging.getLogger(__name__)

# Die Geräteliste fragt es bei jedem Abruf (alle paar Sekunden, seit 2.254.0 für den Punkt am Launcher): das manifest.json jeder eigenen Integration
# nicht jedes Mal von der Platte lesen. Nach einem Update dauert es so höchstens CACHE_S, bis der Hinweis erscheint.
CACHE_S = 30
_CACHE_KEY = "device_panel_restart_pending"


def _disk_manifest(folder: Path) -> dict[str, Any] | None:
    try:
        data = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def scan(entries: list[tuple[str, str, str | None, str]]) -> list[dict[str, str]]:
    """Vergleicht je Eintrag (Domäne, Ordner, laufende Version, Name) mit dem manifest.json auf der Platte (blockierend: im Executor aufrufen)."""
    out: list[dict[str, str]] = []
    for domain, folder, running, name in entries:
        manifest = _disk_manifest(Path(folder))
        disk = str(manifest["version"]).strip() if manifest and manifest.get("version") else None
        if not running or not disk or disk == running:
            continue
        out.append({"domain": domain, "name": str((manifest or {}).get("name") or name or domain), "running": running, "installed": disk})
    return sorted(out, key=lambda i: i["name"].casefold())


def _installing(hass: HomeAssistant) -> bool:
    """
    Schreibt der Marketplace (oder HACS) gerade Dateien? Dann steht das neue manifest.json schon auf der Platte, die Integration aber noch nicht
    fertig da: ein Neustart jetzt bräche das Update ab (Meldung des Nutzers, 2.254.3: der Hinweis "Neustart nötig" stand bei "Update läuft: 50 %").
    """
    registry = er.async_get(hass)
    for state in hass.states.async_all("update"):
        if not state.attributes.get("in_progress"):
            continue
        entry = registry.async_get(state.entity_id)
        if entry is not None and entry.platform in MARKET_PLATFORMS:
            return True
    return False


async def async_pending(hass: HomeAssistant, cached: bool = False) -> list[dict[str, str]]:
    """
    Geladene eigene Integrationen, deren Dateien eine andere Version tragen als die laufende. cached (die Geräteliste) darf eine bis zu CACHE_S
    alte Antwort nehmen; die App "Updates" liest immer frisch.
    """
    # Solange ein Update läuft, gibt es noch keinen Neustart-Hinweis (und er wird auch nicht zwischengespeichert: nach dem Ende steht er sofort da)
    if _installing(hass):
        return []
    now = time.monotonic()
    if cached:
        hit = hass.data.get(_CACHE_KEY)
        if hit is not None and now - hit[0] < CACHE_S:
            return hit[1]
    # Ein Hinweis darf nie die Geräteliste kosten (sie ruft das bei jedem Abruf): was auch schiefgeht, gilt als "nichts offen"
    try:
        result = await _scan_loaded(hass)
    except Exception:  # noqa: BLE001
        _LOGGER.debug("Neustart-Hinweis nicht lesbar", exc_info=True)
        result = []
    hass.data[_CACHE_KEY] = (now, result)
    return result


async def _scan_loaded(hass: HomeAssistant) -> list[dict[str, str]]:
    try:
        custom = await async_get_custom_components(hass)
    except Exception:  # noqa: BLE001 (nie die Liste der Updates verhindern)
        _LOGGER.debug("Eigene Integrationen nicht lesbar", exc_info=True)
        return []
    entries: list[tuple[str, str, str | None, str]] = []
    for domain, integration in custom.items():
        if domain not in hass.config.components:
            continue
        # Die geladene Fassung hat Vorrang; sie trägt das manifest.json vom Start
        try:
            integration = async_get_loaded_integration(hass, domain)
        except IntegrationNotLoaded:
            pass
        version = integration.version
        entries.append((domain, str(integration.file_path), str(version) if version else None, str(integration.name or domain)))
    if not entries:
        return []
    return await hass.async_add_executor_job(scan, entries)
