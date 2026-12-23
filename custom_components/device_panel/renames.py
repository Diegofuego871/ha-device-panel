"""
Umbenannte Entitäten nachführen (seit 2.268.0).

Magic Push, Routinen und "zählt nicht als Lebenszeichen" merken sich die Entity-ID. Ändert jemand sie in Home Assistant, galt die Bedingung danach
nie mehr als beurteilbar: keine Meldung, kein Auslösen, kein Hinweis. Das Entitäts-Register meldet die alte und die neue ID; hier werden die
gespeicherten nachgeführt. Fremde Automationen und Dashboards bleiben unberührt.
"""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from .const import DATA_MAGIC, DATA_ROUTINES

_LOGGER = logging.getLogger(__name__)


def rename_in(node: Any, old: str, new: str) -> bool:
    """Jede "entity_id" in verschachtelten Regeln ersetzen; True, wenn eine dabei war."""
    changed = False
    if isinstance(node, dict):
        if node.get("entity_id") == old:
            node["entity_id"] = new
            changed = True
        for value in node.values():
            changed = rename_in(value, old, new) or changed
    elif isinstance(node, list):
        for value in node:
            changed = rename_in(value, old, new) or changed
    return changed


@callback
def async_setup(hass: HomeAssistant) -> CALLBACK_TYPE:
    """Auf Umbenennungen hören; gibt die Abmeldung zurück."""

    async def renamed(event: Event) -> None:
        old, new = event.data.get("old_entity_id"), event.data.get("entity_id")
        if event.data.get("action") != "update" or not isinstance(old, str) or not isinstance(new, str) or old == new:
            return
        from .devices import async_rename_liveness_entity  # noqa: PLC0415 - Kreis vermeiden

        for name, work in (
            ("Magic Push", lambda: hass.data[DATA_MAGIC].async_rename_entity(old, new) if DATA_MAGIC in hass.data else None),
            ("Routinen", lambda: hass.data[DATA_ROUTINES].async_rename_entity(old, new) if DATA_ROUTINES in hass.data else None),
            ("Lebenszeichen", lambda: async_rename_liveness_entity(hass, old, new)),
        ):
            try:
                if (job := work()) is not None:
                    await job
            except Exception:  # noqa: BLE001 - ein Teil darf die übrigen nicht aufhalten
                _LOGGER.exception("%s: die umbenannte Entität konnte nicht nachgeführt werden", name)

    return hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, renamed)
