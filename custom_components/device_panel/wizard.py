"""
Einrichtungsassistent (seit 2.135.0): die Daten für die Schritte und die Testmeldung.

Der Zustand (CONF_WIZARD_STATE) liegt in den Optionen und gilt für alle Administratoren; das Panel liest ihn aus der Liste und schreibt ihn mit
set_options. Hier stehen nur die zwei Befehle, die der Assistent zusätzlich braucht:

- wizard_data: alle Geräte, die überhaupt in Frage kommen, mit Integration, Typ, Bereich und Batterie (ja/nein), ohne dass Ausschlüsse abgezogen sind. Der Assistent
  rechnet damit die Zahlen jedes Schritts selbst nach seinem Entwurf (eine abgewählte Integration lässt sich so auch wieder anwählen).
- wizard_test: eine Testmeldung an ein Push-Ziel, damit man sieht, ob es ankommt.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.util import dt as dt_util

from . import push
from .const import CONF_SHOW_DISABLED, CONF_SHOW_SERVICE, CONF_TYPE_INTEGRATIONS, DATA_AVAILABILITY, DOMAIN
from .devices import (
    _primary_entry,
    async_integration_info,
    candidate_devices,
    device_offline_after,
    device_quiet,
    device_status_off,
    liveness_exclude,
    live_status,
    effective_type,
    battery,
    has_battery,
    hub_ids,
)
from .options_api import _NOTIFY_RE, effective
from .scope import configured_labels, label_list
from .system_stats import current_percent


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/wizard_data"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_wizard_data(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Alle Kandidaten mit Integration, Typ und Bereich; dazu die Integrationen mit Anzeigenamen (ohne Ausschlüsse)."""
    opts = effective(hass)
    hubs = hub_ids(hass)
    areas = ar.async_get(hass)
    now = dt_util.utcnow()
    log = hass.data.get(DATA_AVAILABILITY)
    devices: list[dict[str, Any]] = []
    counts: dict[str, int] = {}
    label_counts: dict[str, int] = {}
    for device, entries in candidate_devices(hass, service=opts[CONF_SHOW_SERVICE], disabled=opts[CONF_SHOW_DISABLED]):
        primary = _primary_entry(hass, device)
        domain = primary.domain if primary else ""
        area = areas.async_get_area(device.area_id) if device.area_id else None
        # Gerade ausgefallen (nach "Ausgefallen nach", wie in der Liste); nicht überwachte Geräte haben keinen Status
        offline_after = device_offline_after(hass, opts, device)
        online = None if offline_after is None or device_status_off(hass, opts, device) else live_status(hass, entries, now, offline_after, log, device.id, (exclude := liveness_exclude(hass, device.id, entries, opts, device)), device_quiet(hass, device, entries, exclude, opts, now.timestamp()))[0]
        devices.append(
            {
                "id": device.id,
                "name": device.name_by_user or device.name or device.id,
                "domain": domain,
                "type": effective_type(hass, device, entries, hubs, opts[CONF_TYPE_INTEGRATIONS])[0],
                "area": area.name if area else "",
                # Für die Lade- und Batteriemeldung je Integration: nur Geräte mit Batterie zählen
                "battery": has_battery(hass, entries),
                # Aktueller Stand in Prozent (None ohne Zahl, auch bei ausgefallenen Geräten), klein hinter dem Bereich in den Zeilen Batterie und Laden
                "battery_level": (battery(hass, entries) or {}).get("level"),
                "down": online is False,
                # Labels des Geräts (IDs, seit 2.155.0): der Schritt "Labels" richtet Einstellungen pro Label ein
                "labels": sorted(getattr(device, "labels", None) or ()),
            }
        )
        counts[domain] = counts.get(domain, 0) + 1
        for label_id in getattr(device, "labels", None) or ():
            label_counts[label_id] = label_counts.get(label_id, 0) + 1
    info = await async_integration_info(hass, {d for d in counts if d})
    integrations = [{"domain": d, "name": info.get(d, {}).get("name", d), "devices": n} for d, n in counts.items() if d]
    integrations.sort(key=lambda x: (-x["devices"], str(x["name"]).lower()))
    devices.sort(key=lambda d: str(d["name"]).lower())
    # Aktuelle Auslastung in Prozent für die Meldung bei hoher Auslastung (None: kein Prozentwert, dann gibt es dort keine Meldung)
    status = {kind: current_percent(hass, kind) for kind in ("cpu", "ram", "disk")}
    # Labels von Home Assistant mit mindestens einem Gerät, dazu die schon eingerichteten (seit 2.155.0)
    labels = label_list(hass, label_counts, keep=configured_labels(hass))
    connection.send_result(msg["id"], {"integrations": integrations, "devices": devices, "status": status, "labels": labels})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/wizard_test", vol.Required("target"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_wizard_test(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Testmeldung an das gewählte Ziel (nur notify.*); sie geht nie durch die Ruhezeit und gehört zu keinem Gerät."""
    target = str(msg["target"]).strip()
    if not _NOTIFY_RE.match(target):
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "invalid target")
        return
    outcome: dict[str, Any] = {}
    sent = await push.async_push(hass, target, push.text(hass, "wizard_test_title"), push.text(hass, "wizard_test_text"), outcome=outcome, log_topic="wizard")
    connection.send_result(msg["id"], {"sent": bool(sent) and not outcome.get("err")})


COMMANDS = (ws_wizard_data, ws_wizard_test)
