"""
WebSocket-Befehle der Empfängergruppen (seit 2.248.0): nur für Administratoren. Die Übersicht kommt auf Abruf (die Liste der wählbaren Mitglieder ist
Sache der Einstellungen, nicht der Daten für alle Benutzer). Fehler tragen einen festen Code, das Panel übersetzt sie.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
import voluptuous as vol

from .const import DATA_RECIPIENT_GROUPS, DOMAIN
from .recipient_groups import NAME_MAX, GroupError, RecipientGroups

_ID = vol.All(str, vol.Length(min=1, max=32))
_MEMBERS = vol.All([vol.All(str, vol.Length(max=120))], vol.Length(max=100))


def _groups(hass: HomeAssistant) -> RecipientGroups | None:
    return hass.data.get(DATA_RECIPIENT_GROUPS)


def _error(connection: websocket_api.ActiveConnection, msg: dict[str, Any], err: GroupError) -> None:
    connection.send_error(msg["id"], err.code, err.code)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/recipient_groups"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_recipient_groups(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    if (groups := _groups(hass)) is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "recipient groups not running")
        return
    connection.send_result(msg["id"], groups.listing())


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/recipient_group_add", vol.Required("name"): vol.All(str, vol.Length(max=NAME_MAX * 2)), vol.Required("members"): _MEMBERS}
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_recipient_group_add(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Gruppe anlegen: der Name wird der Dienstname (notify.<name>) und ist danach fest."""
    if (groups := _groups(hass)) is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "recipient groups not running")
        return
    try:
        group = await groups.async_add(msg["name"], msg["members"])
    except GroupError as err:
        _error(connection, msg, err)
        return
    connection.send_result(msg["id"], {"id": group["id"], **groups.listing()})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/recipient_group_update", vol.Required("group_id"): _ID, vol.Required("members"): _MEMBERS})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_recipient_group_update(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Mitglieder einer Gruppe ändern (der Name bleibt)."""
    if (groups := _groups(hass)) is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "recipient groups not running")
        return
    try:
        await groups.async_update(msg["group_id"], msg["members"])
    except GroupError as err:
        _error(connection, msg, err)
        return
    connection.send_result(msg["id"], groups.listing())


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/recipient_group_remove", vol.Required("group_id"): _ID})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_recipient_group_remove(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    if (groups := _groups(hass)) is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "recipient groups not running")
        return
    try:
        await groups.async_remove(msg["group_id"])
    except GroupError as err:
        _error(connection, msg, err)
        return
    connection.send_result(msg["id"], groups.listing())


COMMANDS = (ws_recipient_groups, ws_recipient_group_add, ws_recipient_group_update, ws_recipient_group_remove)
