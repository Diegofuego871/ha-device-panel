"""
Einstellungen sichern und wiederherstellen (seit 2.98.0, docs/mockups/backup-v1).

Die Sicherung ist eine JSON-Datei mit Bereichen (Meldungen, Anzeige, Geräte, KI, Routinen, Magic Push); sie enthält keine
Zugangsdaten und keine Tokens; Ausnahme sind die Ping-Adressen der HealthCheck-Dienste (Bereich "monitor"), das Panel weist darauf hin. Die Wiederherstellung prüft jeden Wert einzeln und gibt einen Bericht zurück (geändert,
unverändert, übersprungen, Hinweise); "dry_run" schreibt nichts (Vorschau). Was die Datei nicht nennt, bleibt unverändert;
nur mit "replace" (Rückgängig: Zustand vor der Wiederherstellung) wird auch entfernt, was die Sicherung nicht kennt.
"""

from __future__ import annotations

import json
import re
import time
from datetime import UTC, datetime
from typing import Any

import voluptuous as vol
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from . import options_api
from .healthcheck import host_of, valid_items as valid_healthcheck_items
from .recipient_groups import MAX_GROUPS, RESERVED, service_name, valid_groups
from .compat import user_store
from .const import (
    BATTERY_OFF,
    LABEL_PREFIX,
    CONF_AI_ASSESSMENT,
    CONF_AI_PROMPT,
    CONF_AI_TASK,
    CONF_BATTERY_FIELDS,
    CONF_BATTERY_LOW,
    CONF_CHARGE_FULL,
    CONF_CHARGE_RISE,
    CONF_CHARGE_STALL,
    CONF_EXCLUDE_DEVICES,
    CONF_EXCLUDE_INTEGRATIONS,
    CONF_EXCLUDE_TYPES,
    CONF_NOTIFY_DELAY,
    CONF_NOTIFY_DELAY_INTEGRATIONS,
    CONF_OFFLINE_AFTER,
    CONF_OFFLINE_INTEGRATIONS,
    CONNECTION_MANUAL,
    DATA_BATTERY,
    DATA_CHARGE,
    DATA_MAGIC,
    DATA_HEALTHCHECK,
    DATA_RECIPIENT_GROUPS,
    DATA_ROUTINES,
    MAX_HEALTHCHECKS,
    DEVICE_TYPES,
    DOMAIN,
    NOTIFY_NONE,
)
from .battery_type import valid_battery_type
from .devices import (
    _in_range,
    _async_save_devices,
    async_load_type_overrides,
    async_notify_delay_error,
    async_set_connection_override,
    async_set_device_settings,
    async_set_type_override,
    connection_overrides,
    device_settings,
    monitor_pause,
    pause_expired,
    type_overrides,
    valid_charge_wh,
    valid_flaky_setting,
    valid_silent_setting,
    valid_monitor_pause,
    valid_notify_delay_setting,
    valid_offline_setting,
    valid_signal_setting,
)
from .magic import clean_rule
from . import update_check
from .update_check import async_installed_version

FORMAT = "device_panel_backup"
FORMAT_VERSION = 1

SECTIONS = ("monitor", "display", "devices", "ai", "routines", "magic", "users")
# Standard beim Sichern: Routinen und Magic Push verweisen auf Entitäten und Geräte, die fehlen können (Wunsch des Nutzers: aus);
# "users" (seit 2.197.0) enthält persönliche Einstellungen aller Benutzer und ist deshalb nur auf Wunsch dabei
DEFAULT_SECTIONS = ("monitor", "display", "devices", "ai")

# Persönliche Daten pro Benutzer in Home Assistant (frontend.user_data_<id>). Nicht dabei: "core" (Startseite, Seitenleiste:
# gehört Home Assistant) und "device_panel_start" (Zustand der Startseiten-Umschaltung, nicht der Wunsch des Nutzers)
_USER_KEYS = ("device_panel_view", "device_panel_apps", "device_panel_favorites", "device_panel_routine_stars")
_USER_MAX_BYTES = 200_000

_AI_KEYS = {CONF_AI_ASSESSMENT, CONF_AI_PROMPT, CONF_AI_TASK}
_DISPLAY_KEYS = {
    "chip_order",
    "connection_integrations",
    "connection_order",
    CONF_EXCLUDE_INTEGRATIONS,
    CONF_EXCLUDE_TYPES,
    "hide_chips",
    "hide_connections",
    "show_disabled_devices",
    "show_service_devices",
    "show_tab_switches",
    "type_integrations",
}
_DEVICE_KEYS = {CONF_EXCLUDE_DEVICES}
_ROUTINE_KEYS = {"routines_catch_up", "routines_notify_error", "routines_pause", "routines_pause_until", "notify_service_routines", "show_tab_routines", "tab_routines_only_used"}
_MAGIC_KEYS = {"notify_service_magic", "show_tab_magic", "tab_magic_only_used"}
# Der Zustand des Einrichtungsassistenten gehört zur Installation, nicht zu den Einstellungen: er steht nicht in der Sicherung
_WIZARD_KEYS = {"wizard_state", "wizard_done_at", "wizard_draft"}
_SCHEMA_KEYS = {str(k.schema) for k in options_api.PANEL_SCHEMA.schema} - _WIZARD_KEYS

# Panel-Einstellungen der Instanz (seit 2.197.0; Einstellungen › Panel › Updates): liegen nicht in den Optionen der Integration, sondern in einer eigenen Datei
# (update_check.panel_settings). In der Sicherung stehen sie im Bereich "monitor" neben den Optionen, unter diesen Namen.
_PANEL_SETTINGS = {"panel_prerelease": "prerelease", "panel_auto_update": "auto_update"}

# Die vier Werte, die sich gegenseitig prüfen ("Erst melden nach" nie kürzer als "Ausgefallen nach")
_DELAY_KEYS = {CONF_NOTIFY_DELAY, CONF_NOTIFY_DELAY_INTEGRATIONS, CONF_OFFLINE_AFTER, CONF_OFFLINE_INTEGRATIONS}

# Einstellungen pro Gerät: Schlüssel in device_settings; "notify" steht dort als Menge der abgeschalteten Geräte
_DEVICE_SETTING_KEYS = (
    "battery",
    "notify",
    "signal",
    "offline",
    "notify_delay",
    "flaky",
    "silent",
    "liveness_conn",
    "charge",
    "charge_full",
    "charge_rise",
    "charge_stall",
    "charge_stop",
    "charge_live",
    "charge_wh",
    "charge_rec",
    "monitor_pause",
    "liveness_exclude",
    "battery_type",
)
_ITEMS_MAX = 400
_EXAMPLES_MAX = 3
_LIST_MAX = 500
# Was ein Eintrag tut, steht vollständig in der Vorschau (alle Ziele): die Grenze schützt nur vor einer unsinnigen Datei
_DETAIL_MAX = 4000


def section_keys(section: str) -> set[str]:
    """Optionen, die zu einem Bereich gehören; der Bereich "monitor" nimmt alle übrigen."""
    if section == "ai":
        return set(_AI_KEYS)
    if section == "display":
        return set(_DISPLAY_KEYS)
    if section == "devices":
        return set(_DEVICE_KEYS)
    if section == "routines":
        return set(_ROUTINE_KEYS)
    if section == "magic":
        return set(_MAGIC_KEYS)
    if section == "monitor":
        return _SCHEMA_KEYS - _AI_KEYS - _DISPLAY_KEYS - _DEVICE_KEYS - _ROUTINE_KEYS - _MAGIC_KEYS
    return set()


def _entry(hass: HomeAssistant) -> Any:
    return next(iter(hass.config_entries.async_entries(DOMAIN)), None)


def _strip(item: dict[str, Any]) -> dict[str, Any]:
    """Eine Routine oder Regel für die Datei: ohne Zeitstempel der Anlage."""
    return {k: v for k, v in item.items() if k != "created"}


# -- Sichern -----------------------------------------------------------------------------------------------------


def _current_device_settings(hass: HomeAssistant, device_id: str) -> dict[str, Any]:
    """Eigene Einstellungen eines Geräts (nur gesetzte), im Format der Sicherung."""
    settings = device_settings(hass)
    own: dict[str, Any] = {}
    for key in _DEVICE_SETTING_KEYS:
        if key == "notify":
            if device_id in settings["notify_off"]:
                own["notify"] = False
        elif key == "monitor_pause":
            # Nur eine geltende Pause (ein abgelaufenes Datum ist keine Einstellung mehr)
            if (pause := monitor_pause(hass, device_id)) is not None and not pause_expired(pause):
                own[key] = dict(pause)
        elif device_id in (settings.get(key) or {}):
            own[key] = settings[key][device_id]
    return own


async def async_export(hass: HomeAssistant, sections: list[str]) -> dict[str, Any]:
    """Die Sicherung der gewählten Bereiche (Wörterbuch für die JSON-Datei)."""
    entry = _entry(hass)
    values = options_api.current_values(entry) if entry else {}
    out: dict[str, Any] = {}
    for section in SECTIONS:
        if section not in sections:
            continue
        keys = section_keys(section)
        body: dict[str, Any] = {}
        if keys:
            body["options"] = {k: values[k] for k in sorted(keys) if k in values}
        if section == "monitor":
            panel = update_check.panel_settings(hass)
            body["options"].update({key: bool(panel.get(name)) for key, name in _PANEL_SETTINGS.items()})
            # HealthCheck-Dienste (seit 2.236.0): mit der URL (ein Geheimnis des Dienstes; Entscheid des Nutzers, wie bei Alarmageddon), ohne Zustand und Protokoll
            healthcheck = hass.data.get(DATA_HEALTHCHECK)
            body["healthchecks"] = [dict(i) for i in healthcheck.items()] if healthcheck is not None else []
            # Empfängergruppen (seit 2.248.0): eigene Daten des Nutzers (Name, Mitglieder); die Gruppen von Home Assistant gehören nicht dazu
            groups = hass.data.get(DATA_RECIPIENT_GROUPS)
            body["recipient_groups"] = groups.items() if groups is not None else []
        if section == "devices":
            await async_load_type_overrides(hass)
            registry = dr.async_get(hass)
            # Geräte, die es in Home Assistant nicht mehr gibt (gelöscht), bleiben in den Ablagen des Panels stehen;
            # sie gehören nicht in die Sicherung, sonst meldet das Wiederherstellen sie als "unbekannt".
            if CONF_EXCLUDE_DEVICES in body.get("options", {}):
                body["options"][CONF_EXCLUDE_DEVICES] = [d for d in body["options"][CONF_EXCLUDE_DEVICES] if registry.async_get(d) is not None]
            settings: dict[str, dict[str, Any]] = {}
            types = {d: v for d, v in type_overrides(hass).items() if registry.async_get(d) is not None}
            connections = {d: v for d, v in connection_overrides(hass).items() if registry.async_get(d) is not None}
            ids = set(types) | set(connections) | set(device_settings(hass)["notify_off"])
            for key in _DEVICE_SETTING_KEYS:
                if key != "notify":
                    ids |= set((device_settings(hass).get(key) or {}))
            for device_id in sorted(ids):
                if registry.async_get(device_id) is None:
                    continue
                own = _current_device_settings(hass, device_id)
                if own:
                    settings[device_id] = own
            body["settings"] = settings
            body["types"] = types
            body["connections"] = connections
            # Namen nur zur Lesbarkeit der Vorschau (die Zuordnung läuft über die ID)
            names = {}
            for device_id in sorted(set(settings) | set(types) | set(connections) | set(values.get(CONF_EXCLUDE_DEVICES) or [])):
                device = registry.async_get(device_id)
                if device is not None:
                    names[device_id] = device.name_by_user or device.name or device_id
            body["names"] = names
        elif section == "routines":
            manager = hass.data.get(DATA_ROUTINES)
            body["items"] = [_strip(r) for r in manager.routines()] if manager else []
        elif section == "magic":
            manager = hass.data.get(DATA_MAGIC)
            body["items"] = [_strip(r) for r in manager.rules()] if manager else []
        elif section == "users":
            body["items"] = await _users_export(hass)
        out[section] = body
    return {
        "format": FORMAT,
        "format_version": FORMAT_VERSION,
        "integration_version": await async_installed_version(hass),
        "exported_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "sections": out,
    }


async def _users_export(hass: HomeAssistant) -> dict[str, Any]:
    """Persönliche Panel-Einstellungen jedes aktiven Benutzers (ohne Systembenutzer); Schlüssel: Benutzer-ID."""
    out: dict[str, Any] = {}
    for user in sorted(await hass.auth.async_get_users(), key=lambda u: (u.name or "", u.id)):
        if user.system_generated or not user.is_active:
            continue
        store = await user_store(hass, user.id)
        keys = {k: store.data[k] for k in _USER_KEYS if store.data.get(k)}
        # Auch ohne eigene Werte: "Rückgängig" räumt sonst nicht auf, was die Wiederherstellung bei diesem Benutzer angelegt hat
        out[user.id] = {"name": user.name, "keys": keys}
    return out


# -- Wiederherstellen ----------------------------------------------------------------------------------------------


def _empty() -> dict[str, Any]:
    return {"changed": 0, "unchanged": 0, "skipped": [], "notes": [], "examples": [], "changes": [], "same": []}


def _example(rep: dict[str, Any], what: str, old: Any, new: Any, device: str | None = None, detail: str | None = None) -> None:
    """
    Eine Änderung festhalten: alle für das Detailfenster ("changes"), die ersten drei für die Vorschau ("examples").
    detail: bei Routinen und Magic Push, was der Eintrag tatsächlich tut (Entität und Aktion), damit nicht nur der Name
    in der Datei entscheidet, was man bestätigt.
    """
    extra = {"detail": detail if len(detail) <= _DETAIL_MAX else f"{detail[:_DETAIL_MAX]}…"} if detail else {}
    if len(rep["examples"]) < _EXAMPLES_MAX:
        rep["examples"].append({"what": f"{device}: {what}" if device else what, "old": _short(old), "new": _short(new), **extra})
    if len(rep["changes"]) < _LIST_MAX:
        rep["changes"].append({"what": what, "old": _short(old), "new": _short(new), **({"device": device} if device else {}), **extra})


def _same(rep: dict[str, Any], what: str, device: str | None = None) -> None:
    """Ein Wert, der schon so gilt (für das Detailfenster "unverändert")."""
    rep["unchanged"] += 1
    if len(rep["same"]) < _LIST_MAX:
        rep["same"].append({"what": what, **({"device": device} if device else {})})


def _short(value: Any) -> Any:
    """Wert für die Anzeige in der Vorschau: lange Texte und Listen kürzen."""
    if isinstance(value, str) and len(value) > 40:
        return value[:37] + "…"
    if isinstance(value, (list, dict)):
        return f"{len(value)} Einträge"
    return value


def _installed_domains(hass: HomeAssistant) -> set[str]:
    return set(hass.config.components) | {e.domain for e in hass.config_entries.async_entries()}


def _reference_notes(hass: HomeAssistant, values: dict[str, Any], rep: dict[str, Any]) -> None:
    """Verweise der Werte, die es hier nicht gibt: Push-Ziele, Integrationen, Entitäten (Hinweise, die Werte werden übernommen)."""
    targets = {t["value"] for t in options_api.notify_targets(hass, NOTIFY_NONE) if t["kind"] != "missing"}
    seen: set[str] = set()
    for key, value in values.items():
        if key.startswith("notify_service") and isinstance(value, str) and value and value != NOTIFY_NONE and value not in targets and value not in seen:
            seen.add(value)
            rep["notes"].append({"kind": "target", "what": value})
    domains = _installed_domains(hass)
    for key, value in values.items():
        if not key.endswith("_integrations") and key != CONF_EXCLUDE_INTEGRATIONS:
            continue
        for domain in (value.keys() if isinstance(value, dict) else value if isinstance(value, list) else []):
            if isinstance(domain, str) and not domain.startswith(LABEL_PREFIX) and domain not in domains and domain not in seen:
                seen.add(domain)
                rep["notes"].append({"kind": "integration", "what": domain})
    registry = er.async_get(hass)
    for key, value in values.items():
        if (key == CONF_AI_TASK or (key.startswith("status_") and key.endswith("_entity"))) and isinstance(value, str) and value:
            if registry.async_get(value) is None and hass.states.get(value) is None and value not in seen:
                seen.add(value)
                rep["notes"].append({"kind": "entity", "what": value})


def _apply_options(hass: HomeAssistant, entry: Any, values: dict[str, Any], dry_run: bool, rep: dict[str, Any]) -> dict[str, Any]:
    """Werte prüfen und speichern; ein Wert, der die Prüfung nicht besteht, wird mit Grund übersprungen. Gibt zurück, was gilt."""
    values = dict(values)
    for _ in range(len(values) + 1):
        if not values:
            return values
        try:
            options_api.apply_values(hass, entry, values, dry_run=dry_run)
        except vol.Invalid as err:
            key = err.path[0] if err.path else None
            drop = {key} if key in values else set()
            if key in _DELAY_KEYS:
                drop |= _DELAY_KEYS & set(values)
            if not drop:
                for k in list(values):
                    rep["skipped"].append({"what": k, "reason": str(err.msg)})
                return {}
            for k in sorted(drop):
                rep["skipped"].append({"what": k, "reason": str(err.msg)})
                values.pop(k)
        else:
            return values
    return {}


def _options_part(hass: HomeAssistant, entry: Any, section: str, file_options: Any, dry_run: bool, rep: dict[str, Any], names: dict[str, Any] | None = None) -> None:
    if entry is None or not isinstance(file_options, dict):
        return
    keys = section_keys(section)
    current = options_api.current_values(entry)
    valid: dict[str, Any] = {}
    for key, value in file_options.items():
        if key in _PANEL_SETTINGS:
            continue  # gehört zu _panel_part
        if key not in _SCHEMA_KEYS:
            rep["skipped"].append({"what": key, "reason": "unknown"})
            continue
        if key not in keys:
            continue
        try:
            valid[key] = options_api.PANEL_SCHEMA({key: value})[key]
        except vol.Invalid as err:
            rep["skipped"].append({"what": key, "reason": str(err.msg)})
    if section == "devices" and CONF_EXCLUDE_DEVICES in valid:
        registry = dr.async_get(hass)
        known = [d for d in valid[CONF_EXCLUDE_DEVICES] if registry.async_get(d) is not None]
        for d in valid[CONF_EXCLUDE_DEVICES]:
            if d not in known:
                rep["skipped"].append({"what": "device", "reason": "device_unknown", "id": d, "name": (names or {}).get(d), "parts": ["exclude"]})
        valid[CONF_EXCLUDE_DEVICES] = known
    _reference_notes(hass, valid, rep)
    changed = {k: v for k, v in valid.items() if v != current.get(k)}
    for key in valid:
        if key not in changed:
            _same(rep, key)
    applied = _apply_options(hass, entry, changed, dry_run, rep)
    rep["changed"] += len(applied)
    for key, value in applied.items():
        _example(rep, key, current.get(key), value)


def _with_battery_type(body: dict[str, Any], version: Any) -> dict[str, Any]:
    """
    Sicherung von vor 2.266.0: dieselbe einmalige Umstellung wie beim Update (async_migrate_entry), sonst nähme die alte Datei den Batterietyp wieder aus
    dem Inhalt der Batterie-Meldung, ohne dass der Nutzer das je gewählt hat.
    """
    options = body.get("options")
    fields = options.get(CONF_BATTERY_FIELDS) if isinstance(options, dict) else None
    match = re.match(r"(\d{1,6})\.(\d{1,6})\.", version) if isinstance(version, str) else None
    if match is None or (int(match[1]), int(match[2])) >= (2, 266) or not isinstance(fields, list) or "battery_type" in fields:
        return body
    return {**body, "options": {**options, CONF_BATTERY_FIELDS: [*fields, "battery_type"]}}


async def _panel_part(hass: HomeAssistant, file_options: Any, dry_run: bool, rep: dict[str, Any]) -> None:
    """Panel-Einstellungen der Instanz (Vorabversionen anzeigen, Updates automatisch installieren) prüfen und speichern."""
    if not isinstance(file_options, dict):
        return
    current = update_check.panel_settings(hass)
    changed: dict[str, bool] = {}
    for key, name in _PANEL_SETTINGS.items():
        if key not in file_options:
            continue
        value = file_options[key]
        if not isinstance(value, bool):
            rep["skipped"].append({"what": key, "reason": "invalid"})
        elif value == bool(current.get(name)):
            _same(rep, key)
        else:
            changed[name] = value
            rep["changed"] += 1
            _example(rep, key, bool(current.get(name)), value)
    if changed and not dry_run:
        await update_check.async_set_panel_settings(hass, changed)


def _valid_device_setting(key: str, value: Any) -> bool:
    if key in ("notify", "charge", "charge_stop", "charge_live", "charge_rec", "liveness_conn"):
        return isinstance(value, bool)
    if key == "monitor_pause":
        return valid_monitor_pause(value)
    if key == "liveness_exclude":
        return isinstance(value, list) and 0 < len(value) <= 500 and all(isinstance(v, str) and 0 < len(v) < 256 for v in value)
    if key == "battery":
        return value == BATTERY_OFF or _in_range(value, CONF_BATTERY_LOW)
    if key == "signal":
        return valid_signal_setting(value)
    if key == "offline":
        return valid_offline_setting(value)
    if key == "notify_delay":
        return valid_notify_delay_setting(value)
    if key == "flaky":
        return valid_flaky_setting(value)
    if key == "silent":
        return valid_silent_setting(value)
    if key == "charge_full":
        return _in_range(value, CONF_CHARGE_FULL)
    if key == "charge_rise":
        return _in_range(value, CONF_CHARGE_RISE)
    if key == "charge_stall":
        return _in_range(value, CONF_CHARGE_STALL)
    if key == "charge_wh":
        return valid_charge_wh(value)
    if key == "battery_type":
        return valid_battery_type(value)
    return False


async def _devices_part(hass: HomeAssistant, body: dict[str, Any], dry_run: bool, replace: bool, rep: dict[str, Any]) -> None:
    await async_load_type_overrides(hass)
    registry = dr.async_get(hass)
    names = body.get("names") if isinstance(body.get("names"), dict) else {}
    file_settings = body.get("settings") if isinstance(body.get("settings"), dict) else {}
    file_types = body.get("types") if isinstance(body.get("types"), dict) else {}
    file_conns = body.get("connections") if isinstance(body.get("connections"), dict) else {}
    ids = set(file_settings) | set(file_types) | set(file_conns)
    if replace:
        # Rückgängig: auch Geräte, die die Sicherung nicht kennt, auf Standard setzen
        ids |= set(type_overrides(hass)) | set(connection_overrides(hass)) | set(device_settings(hass)["notify_off"])
        for key in _DEVICE_SETTING_KEYS:
            if key != "notify":
                ids |= set(device_settings(hass).get(key) or {})
    unknown: list[str] = []
    refresh = False
    for device_id in sorted(ids):
        if registry.async_get(device_id) is None:
            unknown.append(device_id)
            continue
        incoming = file_settings.get(device_id) if isinstance(file_settings.get(device_id), dict) else {}
        current = _current_device_settings(hass, device_id)
        changes: dict[str, Any] = {}
        for key in _DEVICE_SETTING_KEYS:
            if key in incoming:
                if not _valid_device_setting(key, incoming[key]):
                    rep["skipped"].append({"what": key, "reason": "invalid", "device": names.get(device_id, device_id)})
                    continue
                if key == "monitor_pause" and pause_expired(incoming[key]):
                    # Inzwischen abgelaufen: übernommen wäre das Gerät bis zu einer Minute nicht überwacht und ein laufender Ausfall begänne von vorn
                    rep["skipped"].append({"what": key, "reason": "expired", "device": names.get(device_id, device_id)})
                    continue
                new = incoming[key]
            elif replace:
                new = None if key != "notify" else True
            else:
                continue
            old = current.get(key) if key != "notify" else current.get("notify", True)
            if key == "notify" and new is None:
                new = True
            if new == old or (new is None and old is None):
                if key in incoming:
                    _same(rep, key, names.get(device_id) or device_id)
                continue
            changes[key] = new
        if (error := await async_notify_delay_error(hass, device_id, changes)):
            for key in ("notify_delay", "offline"):
                if key in changes:
                    rep["skipped"].append({"what": key, "reason": error, "device": names.get(device_id, device_id)})
                    changes.pop(key)
        for key, new in changes.items():
            rep["changed"] += 1
            _example(rep, key, current.get(key, "–"), new, names.get(device_id) or device_id)
        if changes and not dry_run:
            await async_set_device_settings(hass, device_id, save=False, **changes)
            refresh = refresh or bool({"battery", "charge", "charge_live"} & set(changes))
        # Typ und Verbindungsart von Hand
        for kind, table, allowed, current_table, setter in (
            ("type", file_types, DEVICE_TYPES, type_overrides(hass), async_set_type_override),
            ("connection", file_conns, CONNECTION_MANUAL, connection_overrides(hass), async_set_connection_override),
        ):
            value = table.get(device_id)
            if value is not None and value not in allowed:
                rep["skipped"].append({"what": kind, "reason": "invalid", "device": names.get(device_id, device_id)})
                continue
            if value is None and not replace:
                continue
            if value == current_table.get(device_id):
                if value is not None:
                    _same(rep, kind, names.get(device_id) or device_id)
                continue
            rep["changed"] += 1
            _example(rep, kind, current_table.get(device_id, "–"), value if value is not None else "–", names.get(device_id) or device_id)
            if not dry_run:
                await setter(hass, device_id, value, save=False)
    for device_id in unknown:
        incoming = file_settings.get(device_id) if isinstance(file_settings.get(device_id), dict) else {}
        parts = [k for k in _DEVICE_SETTING_KEYS if k in incoming]
        parts += [kind for kind, table in (("type", file_types), ("connection", file_conns)) if device_id in table]
        rep["skipped"].append({"what": "device", "reason": "device_unknown", "id": device_id, "name": names.get(device_id), "parts": parts})
    if not dry_run:
        # Einmal am Schluss: je Gerät gespeichert wurde die ganze Datei hundertfach geschrieben
        await _async_save_devices(hass)
    if refresh and not dry_run:
        if (watch := hass.data.get(DATA_BATTERY)) is not None:
            await watch.async_check()
        if (charge := hass.data.get(DATA_CHARGE)) is not None:
            await charge.async_rebuild()
            charge.live_check()


def _item_what(kind: str, item: dict[str, Any], names: dict[str, str]) -> str:
    """Was ein Eintrag tut, aus der geprüften Fassung: Routine = jedes Ziel mit Aktion, Magic Push = Entität, Bedingung, Push-Ziel, Push-Aktionen."""
    entity = str(item.get("entity_id") or ("–" if kind == "magic" and item.get("kind") == "time" else "?"))
    if kind == "routines":
        targets = [item, *(item.get("more") or [])]
        return "\n".join(f"{t.get('entity_id') or '?'} · {t.get('action') or '?'}" for t in targets)
    value = item.get("value")
    cond = f"{item.get('kind') or '?'}" + (f" {value}" if value not in (None, "") else "")
    line = f"{entity} · {cond}" + (f" → {item['target']}" if item.get("target") else "")
    # Push-Aktionen: "Routine" schaltet etwas, darum mit deren Kennung und Namen
    actions = [f"{a.get('title') or '?'} · {a['kind']}" + (f" → {names.get(a['routine_id'], a['routine_id'])}" if a.get("routine_id") else "") for a in item.get("push_actions") or []]
    return "\n".join([line, *actions])


async def _items_part(hass: HomeAssistant, kind: str, items: Any, dry_run: bool, replace: bool, rep: dict[str, Any], routine_ids: set[str] | None = None, routine_names: dict[str, str] | None = None) -> None:
    """Routinen (kind "routines") oder Magic-Push-Meldungen ("magic"): jede wird wie im Panel geprüft; was fehlt, wird übersprungen."""
    manager = hass.data.get(DATA_ROUTINES if kind == "routines" else DATA_MAGIC)
    if manager is None or not isinstance(items, list):
        return
    store = manager._routines if kind == "routines" else manager._rules  # noqa: SLF001 (gleiches Paket)
    wanted: set[str] = set()
    for raw in items[:_ITEMS_MAX]:
        if not isinstance(raw, dict):
            continue
        name = str(raw.get("name") or raw.get("id") or "?")
        item_id = str(raw.get("id") or "")
        existing = store.get(item_id)
        try:
            if kind == "routines":
                clean = manager.clean(dict(raw), existing=existing)
            else:
                clean = clean_rule(hass, dict(raw), routine_ids=routine_ids)
        except vol.Invalid as err:
            rep["skipped"].append({"what": name, "reason": str(getattr(err, "msg", err))})
            # Gerade nicht gültig (Gerät oder Entität fehlt), aber unverändert vorhanden: Mit "replace" (Rückgängig) bleibt der Eintrag. Eine
            # andere Fassung mit derselben Kennung bleibt nicht, sie wäre nach "Rückgängig" sonst weiter aktiv.
            if existing is not None and _strip(existing) == _strip(raw):
                wanted.add(item_id)
            continue
        if item_id:
            wanted.add(item_id)
        if existing is not None and _strip(existing) == _strip({**clean, "id": item_id}):
            _same(rep, name)
            continue
        rep["changed"] += 1
        what_new = _item_what(kind, clean, routine_names or {})
        what_old = _item_what(kind, existing, routine_names or {}) if existing is not None else None
        # Bei einer bestehenden Routine zeigt die Vorschau alt → neu, falls sich Entität oder Aktion ändern
        arrow = "\n→ " if "\n" in f"{what_old}{what_new}" else " → "
        detail = what_new if what_old in (None, what_new) else f"{what_old}{arrow}{what_new}"
        _example(rep, name, "–" if existing is None else "geändert", "neu" if existing is None else "angepasst", detail=detail)
        if dry_run:
            continue
        try:
            if kind == "routines":
                await manager.async_save_routine(dict(raw), adopt_id=True)
            else:
                await manager.async_save_rule(dict(raw), adopt_id=True, routine_ids=routine_ids)
        except vol.Invalid as err:
            rep["changed"] -= 1
            rep["skipped"].append({"what": name, "reason": str(getattr(err, "msg", err))})
    if replace:
        for item_id in [i for i in store if i not in wanted]:
            rep["changed"] += 1
            if not dry_run:
                if kind == "routines":
                    await manager.async_delete_routine(item_id)
                else:
                    await manager.async_delete_rule(item_id)


def _valid_user_value(value: Any) -> bool:
    """Ein Eintrag eines Benutzers: ein Wörterbuch in vernünftiger Grösse (der Inhalt wird vom Panel beim Laden geprüft)."""
    if not isinstance(value, dict):
        return False
    try:
        return len(json.dumps(value)) <= _USER_MAX_BYTES
    except (TypeError, ValueError):
        return False


def _without_stamp(value: Any) -> Any:
    return {k: v for k, v in value.items() if k != "updated"} if isinstance(value, dict) else value


async def _users_part(hass: HomeAssistant, items: Any, dry_run: bool, replace: bool, rep: dict[str, Any]) -> None:
    """
    Persönliche Einstellungen je Benutzer. Zugeordnet wird über die Benutzer-ID; gibt es den Benutzer nicht, wird er übersprungen.
    Geschrieben wird mit frischem Zeitstempel "updated", sonst behielte ein Browser seine lokale Kopie ("der neuere Stand gewinnt").
    """
    if not isinstance(items, dict):
        return
    users = {u.id: u for u in await hass.auth.async_get_users() if not u.system_generated and u.is_active}
    now = int(time.time() * 1000)
    for user_id, raw in list(items.items())[:_ITEMS_MAX]:
        keys = raw.get("keys") if isinstance(raw, dict) else None
        name = str(raw.get("name") or user_id) if isinstance(raw, dict) else str(user_id)
        if user_id not in users:
            rep["skipped"].append({"what": "user", "reason": "user_unknown", "id": str(user_id), "name": name})
            continue
        if not isinstance(keys, dict):
            continue
        store = await user_store(hass, user_id)
        label = users[user_id].name or name
        wanted = {k: v for k, v in keys.items() if k in _USER_KEYS}
        for key in _USER_KEYS:
            if key not in wanted:
                # Nur mit "replace" (Rückgängig) wird entfernt, was die Datei für diesen Benutzer nicht kennt
                if replace and store.data.get(key):
                    rep["changed"] += 1
                    _example(rep, key, "gesetzt", "–", device=label)
                    if not dry_run:
                        await store.async_set_item(key, None)
                continue
            value = wanted[key]
            if not _valid_user_value(value):
                rep["skipped"].append({"what": key, "reason": "invalid", "device": label})
                continue
            if _without_stamp(store.data.get(key)) == _without_stamp(value):
                _same(rep, key, device=label)
                continue
            rep["changed"] += 1
            _example(rep, key, "gesetzt" if store.data.get(key) else "–", "wiederhergestellt", device=label)
            if not dry_run:
                # Mit neuem Zeitstempel: das Panel übernimmt beim Laden den neueren Stand (Browser oder Server)
                await store.async_set_item(key, {**value, "updated": now})


def check_file(data: Any) -> dict[str, Any]:
    """Die Datei prüfen (Format und Version); gibt die Bereiche zurück oder löst vol.Invalid aus."""
    if not isinstance(data, dict) or data.get("format") != FORMAT or not isinstance(data.get("sections"), dict):
        raise vol.Invalid("Keine Sicherung von Device Panel")
    version = data.get("format_version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1 or version > FORMAT_VERSION:
        raise vol.Invalid("Diese Sicherung stammt von einer neueren Version von Device Panel")
    return data["sections"]


async def _healthchecks_part(hass: HomeAssistant, items: Any, dry_run: bool, replace: bool, rep: dict[str, Any]) -> None:
    """
    HealthCheck-Dienste (seit 2.236.0): jeder Dienst wird wie im Panel geprüft; ein beschädigter fällt einzeln weg. Ohne `replace` bleiben bestehende
    Dienste mit anderer Kennung stehen (höchstens MAX_HEALTHCHECKS insgesamt), mit `replace` gilt die Liste der Datei.
    """
    healthcheck = hass.data.get(DATA_HEALTHCHECK)
    if healthcheck is None or not isinstance(items, list):
        return
    current = {i["id"]: i for i in healthcheck.items()}
    clean = {i["id"]: i for i in valid_healthcheck_items(items)}
    for raw in items:
        hid = raw.get("id") if isinstance(raw, dict) else None
        # Der Typ zuerst: eine Liste oder ein Objekt als Kennung lässt sich nicht nachschlagen und bräche sonst die ganze Vorschau ab
        if not isinstance(hid, str) or hid not in clean:
            rep["skipped"].append({"what": str(raw.get("name") or hid or "?") if isinstance(raw, dict) else "?", "reason": "invalid"})
    result = dict(current) if not replace else {}
    for hid, item in clean.items():
        if hid in result and result[hid] == item:
            _same(rep, item["name"])
            continue
        if hid not in result and len(result) >= MAX_HEALTHCHECKS:
            rep["skipped"].append({"what": item["name"], "reason": "too_many"})
            continue
        rep["changed"] += 1
        # Die Vorschau nennt den Rechner, an den regelmässig eine Anfrage geht, nie die ganze URL (sie ist ein Geheimnis des Dienstes)
        _example(rep, item["name"], "–" if hid not in result else "geändert", "neu" if hid not in result else "angepasst",
                 detail=" · ".join(filter(None, (host_of(item["url"]), ", ".join(item["cases"])))))
        result[hid] = item
    if replace:
        for hid in [h for h in current if h not in clean]:
            rep["changed"] += 1
            _example(rep, current[hid]["name"], "vorhanden", "entfällt")
    if not dry_run and (result != current):
        await healthcheck.async_set_items(list(result.values()))


async def _recipient_groups_part(hass: HomeAssistant, items: Any, dry_run: bool, replace: bool, rep: dict[str, Any]) -> None:
    """
    Empfängergruppen (seit 2.248.0): jede Gruppe wird wie im Panel geprüft, eine beschädigte fällt einzeln weg; ein älteres Backup ohne Gruppen lässt die
    vorhandenen stehen. Ohne `replace` bleiben bestehende Gruppen mit anderer Kennung stehen (höchstens MAX_GROUPS), mit `replace` gilt die Liste der Datei.
    Ein Dienstname, den ein fremder Dienst schon belegt, wird übersprungen (nie einen fremden Dienst überschreiben).
    """
    groups = hass.data.get(DATA_RECIPIENT_GROUPS)
    if groups is None or not isinstance(items, list):
        return
    current = {g["id"]: g for g in groups.items()}
    clean = {g["id"]: g for g in valid_groups(items)}
    for raw in items:
        gid = raw.get("id") if isinstance(raw, dict) else None
        if not isinstance(gid, str) or gid not in clean:
            rep["skipped"].append({"what": str(raw.get("name") or gid or "?") if isinstance(raw, dict) else "?", "reason": "invalid"})
    result = dict(current) if not replace else {}
    own_services = {service_name(g["name"]) for g in current.values()}
    for gid, item in clean.items():
        if gid in result and result[gid] == item:
            _same(rep, item["name"])
            continue
        service = service_name(item["name"])
        taken = service in RESERVED or (gid not in current and service not in own_services and hass.services.has_service("notify", service))
        taken = taken or any(service_name(o["name"]) == service for k, o in result.items() if k != gid)
        if taken:
            rep["skipped"].append({"what": item["name"], "reason": "name_taken"})
            continue
        if gid not in result and len(result) >= MAX_GROUPS:
            rep["skipped"].append({"what": item["name"], "reason": "too_many"})
            continue
        rep["changed"] += 1
        _example(rep, item["name"], "–" if gid not in result else "geändert", "neu" if gid not in result else "angepasst", detail="\n".join(item["members"]) or None)
        result[gid] = item
    if replace:
        for gid in [g for g in current if g not in clean]:
            rep["changed"] += 1
            _example(rep, current[gid]["name"], "vorhanden", "entfällt")
    if not dry_run and result != current:
        await groups.async_set_items(list(result.values()))


async def async_import(hass: HomeAssistant, data: Any, sections: list[str] | None, *, dry_run: bool, replace: bool = False) -> dict[str, Any]:
    """Wiederherstellen (oder nur die Vorschau). Bericht je Bereich und Summen."""
    file_sections = check_file(data)
    entry = _entry(hass)
    report: dict[str, Any] = {}
    for section in SECTIONS:
        if section not in file_sections or (sections is not None and section not in sections):
            continue
        body = file_sections[section] if isinstance(file_sections[section], dict) else {}
        if section == "monitor":
            body = _with_battery_type(body, data.get("integration_version"))
        rep = _empty()
        _options_part(hass, entry, section, body.get("options"), dry_run, rep, body.get("names") if isinstance(body.get("names"), dict) else None)
        if section == "monitor":
            await _panel_part(hass, body.get("options"), dry_run, rep)
            await _healthchecks_part(hass, body.get("healthchecks"), dry_run, replace, rep)
            await _recipient_groups_part(hass, body.get("recipient_groups"), dry_run, replace, rep)
        if section == "devices":
            await _devices_part(hass, body, dry_run, replace, rep)
        elif section in ("routines", "magic"):
            # Eine Meldung mit Push-Aktion "Routine" gilt auch dann, wenn die Routine erst mit derselben Datei kommt (Vorschau und Wiederherstellung)
            file_routines = file_sections.get("routines") if sections is None or "routines" in sections else None
            manager = hass.data.get(DATA_ROUTINES)
            names = {r["id"]: r["name"] for r in manager.routines()} if manager is not None else {}
            if isinstance(file_routines, dict):
                names |= {str(i.get("id")): str(i.get("name") or "?") for i in (file_routines.get("items") or []) if isinstance(i, dict) and i.get("id")}
            known = {str(i.get("id")) for i in (file_routines.get("items") or []) if isinstance(i, dict) and i.get("id")} if isinstance(file_routines, dict) else None
            await _items_part(hass, section, body.get("items"), dry_run, replace, rep, known if section == "magic" else None, names)
        elif section == "users":
            await _users_part(hass, body.get("items"), dry_run, replace, rep)
        report[section] = rep
    totals = {
        "changed": sum(r["changed"] for r in report.values()),
        "unchanged": sum(r["unchanged"] for r in report.values()),
        "skipped": sum(len(r["skipped"]) for r in report.values()),
        "notes": sum(len(r["notes"]) for r in report.values()),
    }
    return {"sections": report, "totals": totals, "file_version": data.get("integration_version"), "exported_at": data.get("exported_at")}
