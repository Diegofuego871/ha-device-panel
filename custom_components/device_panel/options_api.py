"""
Einstellungen der Integration für Panel und Optionsdialog.

Das Panel bearbeitet dieselben Options wie der Optionsdialog von Home
Assistant, keine Kopie (wie unifi_dynamic). Standardwerte und Prüfung
stehen hier einmal und gelten für beide Oberflächen.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

import json
import re
import unicodedata

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from . import activity, quiet
from .scope import highest, label_keys, lowest, off_wins, pick, strictest_time
from .ai_prompt import ai_prompt
from .recipient_groups import group_services
from .const import (
    BATTERY_FIELDS,
    BATTERY_OFF,
    CONF_BATTERY_FIELDS,
    CONF_NEW_EXCLUDE,
    CONF_NEW_FIELDS,
    CONF_NEW_PERSISTENT,
    CONF_NEW_WINDOW,
    CONF_CHARGE_FULL,
    CONF_CHARGE_INTEGRATIONS,
    CONF_CHARGE_RISE,
    CONF_CHARGE_STALL,
    CONF_NOTIFY_CHARGE,
    CONF_NOTIFY_CHARGE_STOP,
    CONF_NOTIFY_UPDATES,
    DEFAULT_CHARGE_FULL,
    DEFAULT_CHARGE_RISE,
    DEFAULT_CHARGE_STALL,
    CONF_UPDATES_EXCLUDE,
    CONF_UPDATES_INCLUDE,
    CONF_UPDATES_INTEGRATIONS_OFF,
    CONF_UPDATES_INTEGRATIONS_ON,
    CONF_UPDATES_KINDS,
    CONF_UPDATES_MODE,
    CONF_UPDATES_REPEAT,
    CONF_UPDATES_TIME,
    CONF_UPDATES_WINDOW,
    DEFAULT_UPDATES_KINDS,
    DEFAULT_STATUS_BACKUP_MINUTES,
    DEFAULT_UPDATES_TIME,
    DEFAULT_UPDATES_WINDOW,
    UPDATE_KINDS,
    UPDATES_DAILY,
    UPDATES_MODES,
    UPDATES_REPEATS,
    CONF_NOTIFY_NEW,
    DEFAULT_NEW_FIELDS,
    DEFAULT_NEW_WINDOW,
    NEW_FIELDS,
    CONF_BATTERY_PUSH_EXCLUDE,
    DEFAULT_BATTERY_FIELDS,
    MONITOR_NOSTATUS,
    MONITOR_OFF,
    OFFLINE_INTEGRATION_RANGE,
    CLICK_PANEL,
    CLICK_TARGETS,
    CONF_BATTERY_PUSH_DAILY,
    CONF_BATTERY_PUSH_MODE,
    CONF_BATTERY_PUSH_TIME,
    CONF_NOTIFY_DELAY,
    CONF_NOTIFY_EXCLUDE,
    CONF_NOTIFY_FIELDS,
    CONF_NOTIFY_GROUP,
    CONF_NOTIFY_GROUP_MIN,
    CONF_QUIET_DAYS,
    CONF_WIZARD_DONE_AT,
    CONF_WIZARD_DRAFT,
    CONF_WIZARD_STATE,
    WIZARD_DRAFT_MAX_CHARS,
    WIZARD_DRAFT_STEPS,
    WIZARD_STATES,
    CONF_QUIET_ENABLED,
    CONF_QUIET_MODE,
    CONF_QUIET_TOPICS,
    DEFAULT_NOTIFY_GROUP_MIN,
    CONF_NOTIFY_ONLINE,
    CONF_NOTIFY_OUTAGE,
    CONF_OUTAGE_PERSISTENT,
    CONF_PERSISTENT_EXCLUDE,
    DAILY_CONTENTS,
    DEFAULT_NOTIFY_DELAY,
    DEFAULT_NOTIFY_FIELDS,
    NOTIFY_FIELDS,
    DAILY_NEW,
    DEFAULT_BATTERY_PUSH_TIME,
    PUSH_INSTANT,
    PUSH_MODES,
    CONF_BATTERY_LOW,
    CONF_BATTERY_LOW_INTEGRATIONS,
    CONF_CHARGE_FULL_INTEGRATIONS,
    CONF_CHARGE_RISE_INTEGRATIONS,
    CONF_CHARGE_STALL_INTEGRATIONS,
    CONF_CHARGE_STOP_INTEGRATIONS,
    CONF_CHARGE_LIVE,
    CONF_CHARGE_LIVE_INTEGRATIONS,
    CONF_BATTERY_LIBRARY,
    CONF_BATTERY_PERSISTENT,
    CONF_BATTERY_PUSH,
    CONF_EXCLUDE_DEVICES,
    CONF_LABELS,
    CONF_EXCLUDE_INTEGRATIONS,
    CONF_EXCLUDE_TYPES,
    CONF_CONNECTION_INTEGRATIONS,
    CONF_TYPE_INTEGRATIONS,
    CONF_CHIP_ORDER,
    CONF_CONNECTION_ORDER,
    CONF_HIDE_CHIPS,
    CONF_HIDE_CONNECTIONS,
    CONNECTION_MANUAL,
    CHIP_KEYS,
    CHIP_ORDER_KEYS,
    SIGNAL_DBM_RANGE,
    SIGNAL_LQI_RANGE,
    SIGNAL_OFF,
    CHIP_ORDER_LEGACY_BLOCK,
    CONNECTION_TYPES,
    CONF_FLAKY_OUTAGES,
    CONF_NOTIFY_CLICK,
    CONF_NOTIFY_SERVICE,
    NOTIFY_TOPICS,
    CONF_OFFLINE_AFTER,
    CONF_NOTIFY_DELAY_INTEGRATIONS,
    CONF_FLAKY_INTEGRATIONS,
    CONF_LIVENESS_CONN,
    CONF_LIVENESS_CONN_INTEGRATIONS,
    CONF_SILENT_AFTER,
    CONF_SILENT_INTEGRATIONS,
    SILENT_OFF,
    SILENT_RANGE,
    CONF_OFFLINE_INTEGRATIONS,
    CONF_SHOW_DISABLED,
    CONF_SHOW_SERVICE,
    CONF_SIGNAL_LOW,
    CONF_SIGNAL_LOW_INTEGRATIONS,
    CONF_STARTUP_GRACE,
    CONF_AVAIL_DAYS,
    CONF_AVAIL_MB,
    CONF_LOG_ENTRIES,
    CONF_LOG_MB,
    CONF_PROTOCOL_ENTRIES,
    CONF_PROTOCOL_MB,
    CONF_SIGNAL_DAYS,
    CONF_PUSH_DAYS,
    CONF_PUSH_MB,
    CONF_SIGNAL_MB,
    CONF_ROUTINES_CATCH_UP,
    CONF_ROUTINES_NOTIFY_ERROR,
    CONF_STATUS_BACKUP_ALERT,
    CONF_STATUS_BACKUP_AUTO,
    CONF_STATUS_BACKUP_MINUTES,
    CONF_STATUS_BACKUP_TIME,
    CONF_STATUS_CPU_ALERT,
    CONF_STATUS_CPU_ENTITY,
    CONF_STATUS_CPU_MINUTES,
    CONF_STATUS_CPU_LIMIT,
    CONF_STATUS_DISK_ALERT,
    CONF_STATUS_DISK_ENTITY,
    CONF_STATUS_NET_IFACE,
    CONF_STATUS_DISK_MINUTES,
    CONF_STATUS_DISK_LIMIT,
    CONF_STATUS_NOTIFY,
    CONF_STATUS_RAM_ALERT,
    CONF_STATUS_RAM_ENTITY,
    CONF_STATUS_RAM_MINUTES,
    CONF_STATUS_RAM_LIMIT,
    DEFAULT_STATUS_LIMIT,
    DEFAULT_STATUS_LOAD_MINUTES,
    CONF_ROUTINES_PAUSE,
    CONF_SHOW_TAB_MAGIC,
    CONF_SHOW_TAB_SWITCHES,
    CONF_TAB_MAGIC_ONLY_USED,
    CONF_TAB_ROUTINES_ONLY_USED,
    CONF_SHOW_TAB_ROUTINES,
    CONF_ROUTINES_PAUSE_UNTIL,
    CONF_AI_ASSESSMENT,
    CONF_AI_PROMPT,
    CONF_AI_TASK,
    CONF_UPDATE_CHECK,
    CONF_UPDATE_CHECK_TIME,
    CONF_UPDATE_NOTIFY,
    DEFAULT_BATTERY_LOW,
    DEFAULT_FLAKY_OUTAGES,
    DEFAULT_OFFLINE_AFTER,
    DEFAULT_STARTUP_GRACE,
    DEFAULT_AVAIL_DAYS,
    DEFAULT_AVAIL_MB,
    DEFAULT_LOG_ENTRIES,
    DEFAULT_LOG_MB,
    DEFAULT_PROTOCOL_ENTRIES,
    DEFAULT_PROTOCOL_MB,
    DEFAULT_SIGNAL_DAYS,
    DEFAULT_PUSH_DAYS,
    DEFAULT_PUSH_MB,
    DEFAULT_SIGNAL_MB,
    DEFAULT_ROUTINES_CATCH_UP,
    DEFAULT_UPDATE_CHECK,
    DEVICE_TYPES,
    DOMAIN,
    EMOJI_DEFAULTS,
    EMOJI_KEYS,
    EMOJI_MAX,
    INT_RANGES,
    NOTIFY_NONE,
)

BOOL_OPTIONS: tuple[tuple[str, bool], ...] = (
    (CONF_NOTIFY_OUTAGE, False),
    (CONF_NOTIFY_ONLINE, False),
    (CONF_NOTIFY_GROUP, True),
    (CONF_LIVENESS_CONN, True),
    (CONF_QUIET_ENABLED, False),
    (CONF_OUTAGE_PERSISTENT, False),
    (CONF_BATTERY_PUSH, False),
    (CONF_BATTERY_PERSISTENT, False),
    (CONF_BATTERY_LIBRARY, True),
    (CONF_NOTIFY_NEW, False),
    (CONF_NEW_PERSISTENT, False),
    (CONF_NOTIFY_UPDATES, False),
    (CONF_NOTIFY_CHARGE, False),
    (CONF_NOTIFY_CHARGE_STOP, False),
    (CONF_CHARGE_LIVE, False),
    (CONF_ROUTINES_PAUSE, False),
    (CONF_ROUTINES_NOTIFY_ERROR, True),
    (CONF_SHOW_TAB_ROUTINES, True),
    (CONF_SHOW_TAB_MAGIC, True),
    (CONF_SHOW_TAB_SWITCHES, False),
    (CONF_TAB_ROUTINES_ONLY_USED, True),
    (CONF_TAB_MAGIC_ONLY_USED, True),
    (CONF_STATUS_NOTIFY, True),
    (CONF_STATUS_BACKUP_ALERT, True),
    (CONF_STATUS_BACKUP_AUTO, True),
    (CONF_STATUS_CPU_ALERT, True),
    (CONF_STATUS_RAM_ALERT, True),
    (CONF_STATUS_DISK_ALERT, True),
    (CONF_SHOW_SERVICE, False),
    (CONF_SHOW_DISABLED, False),
    (CONF_UPDATE_CHECK, DEFAULT_UPDATE_CHECK),
    (CONF_UPDATE_NOTIFY, False),
    (CONF_AI_ASSESSMENT, False),
)
INT_OPTIONS: tuple[tuple[str, int], ...] = (
    (CONF_OFFLINE_AFTER, DEFAULT_OFFLINE_AFTER),
    (CONF_FLAKY_OUTAGES, DEFAULT_FLAKY_OUTAGES),
    (CONF_STARTUP_GRACE, DEFAULT_STARTUP_GRACE),
    (CONF_BATTERY_LOW, DEFAULT_BATTERY_LOW),
    (CONF_NOTIFY_DELAY, DEFAULT_NOTIFY_DELAY),
    (CONF_NOTIFY_GROUP_MIN, DEFAULT_NOTIFY_GROUP_MIN),
    (CONF_NEW_WINDOW, DEFAULT_NEW_WINDOW),
    (CONF_UPDATES_WINDOW, DEFAULT_UPDATES_WINDOW),
    (CONF_CHARGE_FULL, DEFAULT_CHARGE_FULL),
    (CONF_CHARGE_RISE, DEFAULT_CHARGE_RISE),
    (CONF_CHARGE_STALL, DEFAULT_CHARGE_STALL),
    (CONF_ROUTINES_CATCH_UP, DEFAULT_ROUTINES_CATCH_UP),
    (CONF_STATUS_BACKUP_MINUTES, DEFAULT_STATUS_BACKUP_MINUTES),
    (CONF_STATUS_CPU_LIMIT, DEFAULT_STATUS_LIMIT),
    (CONF_STATUS_RAM_LIMIT, DEFAULT_STATUS_LIMIT),
    (CONF_STATUS_DISK_LIMIT, DEFAULT_STATUS_LIMIT),
    (CONF_STATUS_CPU_MINUTES, DEFAULT_STATUS_LOAD_MINUTES),
    (CONF_STATUS_RAM_MINUTES, DEFAULT_STATUS_LOAD_MINUTES),
    (CONF_STATUS_DISK_MINUTES, DEFAULT_STATUS_LOAD_MINUTES),
    (CONF_PROTOCOL_MB, DEFAULT_PROTOCOL_MB),
    (CONF_PROTOCOL_ENTRIES, DEFAULT_PROTOCOL_ENTRIES),
    (CONF_LOG_MB, DEFAULT_LOG_MB),
    (CONF_LOG_ENTRIES, DEFAULT_LOG_ENTRIES),
    (CONF_AVAIL_DAYS, DEFAULT_AVAIL_DAYS),
    (CONF_AVAIL_MB, DEFAULT_AVAIL_MB),
    (CONF_SIGNAL_DAYS, DEFAULT_SIGNAL_DAYS),
    (CONF_SIGNAL_MB, DEFAULT_SIGNAL_MB),
    (CONF_PUSH_DAYS, DEFAULT_PUSH_DAYS),
    (CONF_PUSH_MB, DEFAULT_PUSH_MB),
)

# Schlüssel der Zuordnungen und Listen pro Integration: eine Integration (Domain) oder ein Label ("label:<ID>", seit 2.155.0)
_DOMAIN_RE = re.compile(r"^(?:[a-z0-9_]+|label:[a-z0-9_-]{1,64})$")
# Label-IDs von HA (Slug des Namens)
_LABEL_RE = re.compile(r"^[a-z0-9_-]{1,64}$")
# Geräte-IDs von HA: Hex (uuid4().hex); etwas weiter gefasst für Tests.
_DEVICE_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_UPDATE_ID_RE = re.compile(r"^update\.[a-z0-9_]+$")
_NOTIFY_RE = re.compile(r"^notify\.[a-z0-9_]+$")
_AI_TASK_RE = re.compile(r"^ai_task\.[a-z0-9_]+$")
_SENSOR_RE = re.compile(r"^sensor\.[a-z0-9_]+$")
_TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def grapheme_count(text: str) -> int:
    """
    Zahl der sichtbaren Zeichen (Graphem-Cluster, vereinfacht): Zeichen mit
    Variantenwahl (⬆️), Hautton, Zero-Width-Joiner-Folgen (👨‍👩‍👧) und
    Flaggen zählen als eins, wie das Panel sie mit Intl.Segmenter zählt.
    """
    count = 0
    joined = False
    flag_open = False
    for ch in text:
        code = ord(ch)
        extend = (
            ch == "\u200d"
            or 0xFE00 <= code <= 0xFE0F
            or 0x1F3FB <= code <= 0x1F3FF
            or 0xE0020 <= code <= 0xE007F
            or unicodedata.category(ch) in ("Mn", "Me", "Mc")
        )
        is_flag = 0x1F1E6 <= code <= 0x1F1FF
        if count and (extend or joined):
            joined = ch == "\u200d"
            continue
        if is_flag and flag_open:
            flag_open = False
            continue
        flag_open = is_flag
        joined = False
        count += 1
    return count


def emoji(value: Any) -> str | None:
    """
    Emoji einer Push-Meldung: None = Standard, "" = ohne Emoji, sonst höchstens
    EMOJI_MAX sichtbare Zeichen (beliebiger Text, keine Steuerzeichen).
    """
    if value is None:
        return None
    if not isinstance(value, str):
        raise vol.Invalid("Text mit höchstens %d Zeichen erwartet" % EMOJI_MAX)
    text = value.strip()
    if len(text) > 32 or any(unicodedata.category(c).startswith("C") and c != "\u200d" for c in text):
        raise vol.Invalid("Text mit höchstens %d Zeichen erwartet" % EMOJI_MAX)
    if grapheme_count(text) > EMOJI_MAX:
        raise vol.Invalid("Höchstens %d Zeichen erlaubt" % EMOJI_MAX)
    return text


def push_time(value: Any) -> str:
    """Uhrzeit "HH:MM" (Sekunden aus dem Zeitfeld von HA werden weggelassen)."""
    text = str(value or "").strip()[:5] if isinstance(value, str) else ""
    if not _TIME_RE.match(text):
        raise vol.Invalid("Uhrzeit HH:MM erwartet")
    return text


def _domains(value: Any) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(v, str) and _DOMAIN_RE.match(v) for v in value):
        raise vol.Invalid("Liste von Integrationen (Domains) erwartet")
    return sorted(set(value))


def wizard_draft(value: Any) -> dict[str, Any] | None:
    """Zwischenstand des Einrichtungsassistenten: None (keiner) oder {"step": Schritt, "d": Entwurf}. Das Panel baut den Entwurf; hier nur die Form und die Grösse."""
    if value is None or value == {}:
        return None
    if not isinstance(value, dict) or value.get("step") not in WIZARD_DRAFT_STEPS or not isinstance(value.get("d"), dict):
        raise vol.Invalid("invalid wizard draft")
    clean = {"step": value["step"], "d": value["d"]}
    try:
        size = len(json.dumps(clean, ensure_ascii=False))
    except (TypeError, ValueError) as err:
        raise vol.Invalid("invalid wizard draft") from err
    if size > WIZARD_DRAFT_MAX_CHARS:
        raise vol.Invalid("wizard draft too large")
    return clean


def label_ids(value: Any) -> list[str]:
    """Eingerichtete Labels (IDs) in der Reihenfolge des Benutzers, ohne Doppelte (seit 2.155.0)."""
    if not isinstance(value, list) or not all(isinstance(v, str) and _LABEL_RE.match(v) for v in value):
        raise vol.Invalid("Liste von Label-IDs erwartet")
    return list(dict.fromkeys(value))


def device_ids(value: Any) -> list[str]:
    """Liste von Geräte-IDs (ausgeblendete Geräte), sortiert, ohne Doppelte."""
    if not isinstance(value, list) or not all(isinstance(v, str) and _DEVICE_RE.match(v) for v in value):
        raise vol.Invalid("Liste von Geräte-IDs erwartet")
    return sorted(set(value))


def _types(value: Any) -> list[str]:
    if not isinstance(value, list) or not all(v in DEVICE_TYPES for v in value):
        raise vol.Invalid("Liste von Gerätetypen erwartet")
    return sorted(set(value))


def _connections(value: Any) -> list[str]:
    if not isinstance(value, list) or not all(v in CONNECTION_TYPES for v in value):
        raise vol.Invalid("Liste von Verbindungsarten erwartet")
    return sorted(set(value))


def _chips(value: Any) -> list[str]:
    """Ausgeblendete Filter-Chips: bekannte Schlüssel in fester Reihenfolge, ohne Doppelte."""
    if not isinstance(value, list) or not all(v in CHIP_KEYS for v in value):
        raise vol.Invalid(f"Liste von Chips erwartet ({', '.join(CHIP_KEYS)})")
    return [k for k in CHIP_KEYS if k in set(value)]


def notify_fields(value: Any) -> list[str]:
    """Inhalt der Meldung: bekannte Angaben in fester Reihenfolge."""
    if not isinstance(value, list) or not all(v in NOTIFY_FIELDS for v in value):
        raise vol.Invalid(f"Liste aus {', '.join(NOTIFY_FIELDS)} erwartet")
    return [f for f in NOTIFY_FIELDS if f in value]


def battery_fields(value: Any) -> list[str]:
    """Inhalt der Batterie-Meldung: bekannte Angaben in fester Reihenfolge."""
    if not isinstance(value, list) or not all(v in BATTERY_FIELDS for v in value):
        raise vol.Invalid(f"Liste aus {', '.join(BATTERY_FIELDS)} erwartet")
    return [f for f in BATTERY_FIELDS if f in value]


def update_ids(value: Any) -> list[str]:
    """Entitäts-IDs von Updates (Ausnahmen pro Eintrag), sortiert, ohne Doppelte."""
    if not isinstance(value, list) or not all(isinstance(v, str) and _UPDATE_ID_RE.match(v) for v in value):
        raise vol.Invalid("Liste von update-Entitäten erwartet")
    return sorted(set(value))


def update_kinds(value: Any) -> list[str]:
    """Arten der Update-Erinnerung: bekannte Werte in fester Reihenfolge."""
    if not isinstance(value, list) or not all(v in UPDATE_KINDS for v in value):
        raise vol.Invalid(f"Liste aus {', '.join(UPDATE_KINDS)} erwartet")
    return [k for k in UPDATE_KINDS if k in value]


def new_fields(value: Any) -> list[str]:
    """Inhalt der Meldung bei neuen Geräten: bekannte Angaben in fester Reihenfolge."""
    if not isinstance(value, list) or not all(v in NEW_FIELDS for v in value):
        raise vol.Invalid(f"Liste aus {', '.join(NEW_FIELDS)} erwartet")
    return [f for f in NEW_FIELDS if f in value]


def connection_map(value: Any) -> dict[str, str]:
    """Verbindungsart pro Integration {Domain: Art}; "unbekannt" ist keine Wahl."""
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise vol.Invalid("Zuordnung Integration → Verbindungsart erwartet")
    out: dict[str, str] = {}
    for domain, kind in value.items():
        kind = kind.strip().lower() if isinstance(kind, str) else kind
        if not isinstance(domain, str) or not _DOMAIN_RE.match(domain) or kind not in CONNECTION_MANUAL:
            raise vol.Invalid("Integration → Verbindungsart erwartet (zigbee, thread, zwave, matter, ble, wifi, ethernet, network, cloud, usb)")
        out[domain] = kind
    return dict(sorted(out.items()))


def type_map(value: Any) -> dict[str, str]:
    """Gerätetyp pro Integration {Domain: Typ} (seit 1.25.0)."""
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise vol.Invalid("Zuordnung Integration → Gerätetyp erwartet")
    out: dict[str, str] = {}
    for domain, kind in value.items():
        kind = kind.strip().lower() if isinstance(kind, str) else kind
        if not isinstance(domain, str) or not _DOMAIN_RE.match(domain) or kind not in DEVICE_TYPES:
            raise vol.Invalid(f"Integration → Gerätetyp erwartet ({', '.join(DEVICE_TYPES)})")
        out[domain] = kind
    return dict(sorted(out.items()))


def connection_order(value: Any) -> list[str]:
    """Reihenfolge der Chips: bekannte Arten in der gegebenen Folge, ohne Doppelte."""
    if not isinstance(value, list) or not all(v in CONNECTION_TYPES for v in value):
        raise vol.Invalid("Liste von Verbindungsarten erwartet")
    return list(dict.fromkeys(value))


def _stored_chip_order(stored: Any, connection_order: list[str]) -> list[str]:
    """
    Gespeicherte Chip-Folge lesen. Der Block "connections" aus 1.13.0 wird zu
    "all" und den Verbindungsarten in ihrer eigenen Folge (connection_order);
    Verbindungsarten ohne Platz ordnet das Panel hinter der letzten ein.
    """
    out: list[str] = []
    for key in stored if isinstance(stored, list) else []:
        if key == CHIP_ORDER_LEGACY_BLOCK:
            out.extend(["all", *connection_order])
        elif key in CHIP_ORDER_KEYS:
            out.append(key)
    return list(dict.fromkeys(out))


def chip_order(value: Any) -> list[str]:
    """Reihenfolge der Chips über der Liste: bekannte Schlüssel in der gegebenen Folge, ohne Doppelte."""
    if not isinstance(value, list) or not all(v in CHIP_ORDER_KEYS for v in value):
        raise vol.Invalid(f"Liste von Chips erwartet ({', '.join(CHIP_ORDER_KEYS)})")
    return list(dict.fromkeys(value))


def _sensor_option(value: Any) -> str:
    """Sensor für die Systemwerte der Status-App: sensor-Entität oder leer (= automatisch)."""
    text = str(value or "").strip()
    if not text:
        return ""
    if not isinstance(value, str) or not _SENSOR_RE.match(text):
        raise vol.Invalid("sensor-Entität erwartet")
    return text


_IFACE_RE = re.compile(r"^[a-z0-9_]{1,40}$")


def _iface_option(value: Any) -> str:
    """Netzwerk-Schnittstelle für die Status-App (so wie System Monitor sie im unique_id führt, klein und mit Unterstrich) oder leer (= automatisch)."""
    text = str(value or "").strip()
    if not text:
        return ""
    if not isinstance(value, str) or not _IFACE_RE.match(text):
        raise vol.Invalid("Schnittstelle erwartet (zum Beispiel end0)")
    return text


def _ai_task(value: Any) -> str:
    """KI-Aufgabe: ai_task-Entität oder leer (= Standard von HA)."""
    text = str(value or "").strip()
    if not text:
        return ""
    if not isinstance(value, str) or not _AI_TASK_RE.match(text):
        raise vol.Invalid("ai_task-Entität erwartet")
    return text


def _notify_target(value: Any) -> str:
    text = str(value or "").strip()
    if not text or text == NOTIFY_NONE:
        return NOTIFY_NONE
    if not isinstance(value, str) or not _NOTIFY_RE.match(text):
        raise vol.Invalid("notify-Dienst oder notify-Entität erwartet")
    return text


def _notify_override(value: Any) -> str:
    """Eigenes Ziel eines Reiters: leer = globales Ziel, sonst notify-Dienst oder -Entität."""
    text = str(value or "").strip()
    if not text or text == NOTIFY_NONE:
        return ""
    if not isinstance(value, str) or not _NOTIFY_RE.match(text):
        raise vol.Invalid("notify-Dienst oder notify-Entität erwartet")
    return text


def charge_map(key: str):
    """Prüfung einer Zuordnung {Domain: ganze Zahl im Bereich der Option key} (eigene Lade-Werte pro Integration)."""

    def check(value: Any) -> dict[str, int]:
        low, high = INT_RANGES[key]
        if value is None:
            return {}
        if not isinstance(value, dict):
            raise vol.Invalid("Zuordnung Integration → Zahl erwartet")
        out: dict[str, int] = {}
        for domain, number in value.items():
            n = _whole(number)
            if not isinstance(domain, str) or not _DOMAIN_RE.match(domain) or n is None or not low <= n <= high:
                raise vol.Invalid(f"Integration → ganze Zahl von {low} bis {high} erwartet")
            out[domain] = n
        return dict(sorted(out.items()))

    return check


def bool_map(value: Any) -> dict[str, bool]:
    """Eigene Ein/Aus-Wahl pro Integration {Domain: bool} (Push bei beendeter Ladung, seit 1.41.0)."""
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise vol.Invalid("Zuordnung Integration → ein/aus erwartet")
    out: dict[str, bool] = {}
    for domain, flag in value.items():
        if not isinstance(domain, str) or not _DOMAIN_RE.match(domain) or not isinstance(flag, bool):
            raise vol.Invalid("Integration → true oder false erwartet")
        out[domain] = flag
    return dict(sorted(out.items()))


def battery_map(value: Any) -> dict[str, int | str]:
    """
    Eigene Batterie-Schwellen {Domain: Prozent oder "off"}; Bereich wie
    "Schwach ab", "off" schaltet die Warnung für die Integration aus.
    """
    low, high = INT_RANGES[CONF_BATTERY_LOW]
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise vol.Invalid("Zuordnung Integration → Prozent erwartet")
    out: dict[str, int | str] = {}
    for domain, pct in value.items():
        if not isinstance(domain, str) or not _DOMAIN_RE.match(domain):
            raise vol.Invalid(f"Integration → ganze Zahl von {low} bis {high} oder off erwartet")
        # YAML 1.1 (Optionsdialog) liest "off" als False.
        if pct is False or (isinstance(pct, str) and pct.strip().lower() == BATTERY_OFF):
            out[domain] = BATTERY_OFF
            continue
        number = _whole(pct)
        if number is None or not low <= number <= high:
            raise vol.Invalid(f"Integration → ganze Zahl von {low} bis {high} oder off erwartet")
        out[domain] = number
    return dict(sorted(out.items()))


def _signal_value(value: Any) -> int | str:
    """Warnschwelle für den Empfang: "off" oder Zahl (dBm negativ, LQI positiv)."""
    # YAML 1.1 (Optionsdialog) liest "off" als False.
    if value is False or (isinstance(value, str) and value.strip().lower() == SIGNAL_OFF):
        return SIGNAL_OFF
    number = _whole(value)
    ok = number is not None and (
        SIGNAL_DBM_RANGE[0] <= number <= SIGNAL_DBM_RANGE[1] or SIGNAL_LQI_RANGE[0] <= number <= SIGNAL_LQI_RANGE[1]
    )
    if not ok:
        raise vol.Invalid(
            f"off oder {SIGNAL_DBM_RANGE[0]}..{SIGNAL_DBM_RANGE[1]} dBm bzw. {SIGNAL_LQI_RANGE[0]}..{SIGNAL_LQI_RANGE[1]} LQI erwartet"
        )
    return number  # type: ignore[return-value]


def signal_map(value: Any) -> dict[str, int | str]:
    """
    Warnschwellen für den Empfang pro Funkart {Verbindungsart: Zahl oder "off"}
    (seit 1.17.0), z. B. {"wifi": -85, "zigbee": 40, "ble": "off"}.
    """
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise vol.Invalid("Zuordnung Verbindungsart → Schwelle erwartet")
    out: dict[str, int | str] = {}
    for kind, setting in value.items():
        if kind not in CONNECTION_TYPES:
            raise vol.Invalid(f"Verbindungsart aus {', '.join(CONNECTION_TYPES)} erwartet")
        out[kind] = _signal_value(setting)
    return dict(sorted(out.items()))


def signal_integrations_map(value: Any) -> dict[str, dict[str, int | str]]:
    """Wie signal_map, je Integration {Domain: {Verbindungsart: Zahl oder "off"}}; leere Einträge fallen weg."""
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise vol.Invalid("Zuordnung Integration → Verbindungsart → Schwelle erwartet")
    out: dict[str, dict[str, int | str]] = {}
    for domain, inner in value.items():
        if not isinstance(domain, str) or not _DOMAIN_RE.match(domain):
            raise vol.Invalid("Integration → Verbindungsart → Schwelle erwartet")
        if rules := signal_map(inner):
            out[domain] = rules
    return dict(sorted(out.items()))


def offline_map(value: Any) -> dict[str, int | str]:
    """
    Eigenes "Ausgefallen nach" {Domain oder Label: Minuten, "off" oder "nostatus"}; "off" schaltet die
    Überwachung der Integration aus (Geräte bleiben sichtbar), "nostatus" nur den Online-Status (seit 2.156.0).
    """
    low, high = OFFLINE_INTEGRATION_RANGE
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise vol.Invalid("Zuordnung Integration → Minuten erwartet")
    out: dict[str, int | str] = {}
    for domain, minutes in value.items():
        if not isinstance(domain, str) or not _DOMAIN_RE.match(domain):
            raise vol.Invalid(f"Integration → ganze Zahl von {low} bis {high} oder off erwartet")
        # YAML 1.1 (Optionsdialog) liest "off" als False.
        if minutes is False or (isinstance(minutes, str) and minutes.strip().lower() == MONITOR_OFF):
            out[domain] = MONITOR_OFF
            continue
        if isinstance(minutes, str) and minutes.strip().lower() == MONITOR_NOSTATUS:
            out[domain] = MONITOR_NOSTATUS
            continue
        number = _whole(minutes)
        if number is None or not low <= number <= high:
            raise vol.Invalid(f"Integration → ganze Zahl von {low} bis {high} oder off erwartet")
        out[domain] = number
    return dict(sorted(out.items()))


def silent_value(value: Any) -> int:
    """"Ausfall bei Stille" (seit 2.252.0): 0 = aus, sonst ganze Minuten im Bereich SILENT_RANGE."""
    number = _whole(value)
    if number is None or not (number == SILENT_OFF or SILENT_RANGE[0] <= number <= SILENT_RANGE[1]):
        raise vol.Invalid(f"0 (aus) oder ganze Zahl von {SILENT_RANGE[0]} bis {SILENT_RANGE[1]} erwartet")
    return number


def silent_map(value: Any) -> dict[str, int]:
    """Eigenes "Ausfall bei Stille" {Domain oder Label: Minuten, 0 = aus} (seit 2.252.0)."""
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise vol.Invalid("Zuordnung Integration → Minuten erwartet")
    out: dict[str, int] = {}
    for domain, minutes in value.items():
        if not isinstance(domain, str) or not _DOMAIN_RE.match(domain):
            raise vol.Invalid("Integration erwartet")
        out[domain] = silent_value(minutes)
    return dict(sorted(out.items()))


def flaky_map(value: Any) -> dict[str, int]:
    """Eigenes "Instabil ab" {Domain oder Label: Unterbrüche in 24 Std.} (seit 2.182.0), Bereich wie die globale Option."""
    low, high = INT_RANGES[CONF_FLAKY_OUTAGES]
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise vol.Invalid("Zuordnung Integration → Anzahl erwartet")
    out: dict[str, int] = {}
    for domain, count in value.items():
        number = _whole(count)
        if not isinstance(domain, str) or not _DOMAIN_RE.match(domain) or number is None or not low <= number <= high:
            raise vol.Invalid(f"Integration → ganze Zahl von {low} bis {high} erwartet")
        out[domain] = number
    return dict(sorted(out.items()))


def notify_delay_map(value: Any) -> dict[str, int]:
    """Eigenes "Erst melden nach" {Domain: Minuten} (seit 2.91.0), Bereich wie "Ausgefallen nach" der Integration; "off" gibt es nicht."""
    low, high = OFFLINE_INTEGRATION_RANGE
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise vol.Invalid("Zuordnung Integration → Minuten erwartet")
    out: dict[str, int] = {}
    for domain, minutes in value.items():
        number = _whole(minutes)
        if not isinstance(domain, str) or not _DOMAIN_RE.match(domain) or number is None or not low <= number <= high:
            raise vol.Invalid(f"Integration → ganze Zahl von {low} bis {high} erwartet")
        out[domain] = number
    return dict(sorted(out.items()))


def _whole(value: Any) -> int | None:
    """Ganze Zahl oder None. True/False zählen nicht (bool ist in Python ein int)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != int(value):
        return None
    return int(value)


def _int_in(key: str):
    low, high = INT_RANGES[key]

    def check(value: Any) -> int:
        number = _whole(value)
        if number is None or not low <= number <= high:
            raise vol.Invalid(f"Ganze Zahl von {low} bis {high} erwartet")
        return number

    return check


# Alle Felder optional: gespeichert wird nur, was mitkommt.
PANEL_SCHEMA = vol.Schema(
    {
        **{vol.Optional(key): bool for key, _default in BOOL_OPTIONS},
        **{vol.Optional(key): _int_in(key) for key, _default in INT_OPTIONS},
        vol.Optional(CONF_EXCLUDE_INTEGRATIONS): _domains,
        vol.Optional(CONF_EXCLUDE_TYPES): _types,
        vol.Optional(CONF_EXCLUDE_DEVICES): device_ids,
        vol.Optional(CONF_LABELS): label_ids,
        vol.Optional(CONF_NOTIFY_EXCLUDE): _domains,
        vol.Optional(CONF_PERSISTENT_EXCLUDE): _domains,
        vol.Optional(CONF_BATTERY_PUSH_EXCLUDE): _domains,
        vol.Optional(CONF_NOTIFY_FIELDS): notify_fields,
        vol.Optional(CONF_QUIET_DAYS): quiet.quiet_days,
        vol.Optional(CONF_WIZARD_STATE): vol.In(WIZARD_STATES),
        vol.Optional(CONF_WIZARD_DONE_AT): vol.All(vol.Coerce(int), vol.Range(min=0)),
        vol.Optional(CONF_ROUTINES_PAUSE_UNTIL): vol.All(vol.Coerce(int), vol.Range(min=0)),
        vol.Optional(CONF_WIZARD_DRAFT): wizard_draft,
        vol.Optional(CONF_QUIET_TOPICS): quiet.quiet_topics,
        vol.Optional(CONF_QUIET_MODE): quiet.quiet_mode,
        vol.Optional(CONF_BATTERY_FIELDS): battery_fields,
        vol.Optional(CONF_NEW_FIELDS): new_fields,
        vol.Optional(CONF_NEW_EXCLUDE): _domains,
        vol.Optional(CONF_CHARGE_INTEGRATIONS): _domains,
        vol.Optional(CONF_UPDATES_KINDS): update_kinds,
        vol.Optional(CONF_UPDATES_EXCLUDE): update_ids,
        vol.Optional(CONF_UPDATES_INCLUDE): update_ids,
        vol.Optional(CONF_UPDATES_INTEGRATIONS_OFF): _domains,
        vol.Optional(CONF_UPDATES_INTEGRATIONS_ON): _domains,
        vol.Optional(CONF_UPDATES_MODE): vol.In(UPDATES_MODES),
        vol.Optional(CONF_UPDATES_TIME): push_time,
        vol.Optional(CONF_STATUS_BACKUP_TIME): vol.Any("", None, push_time),
        vol.Optional(CONF_UPDATE_CHECK_TIME): vol.Any("", None, push_time),
        vol.Optional(CONF_UPDATES_REPEAT): vol.In(tuple(UPDATES_REPEATS)),
        vol.Optional(CONF_HIDE_CHIPS): _chips,
        vol.Optional(CONF_HIDE_CONNECTIONS): _connections,
        vol.Optional(CONF_CONNECTION_ORDER): connection_order,
        vol.Optional(CONF_CHIP_ORDER): chip_order,
        vol.Optional(CONF_CONNECTION_INTEGRATIONS): connection_map,
        vol.Optional(CONF_TYPE_INTEGRATIONS): type_map,
        vol.Optional(CONF_BATTERY_LOW_INTEGRATIONS): battery_map,
        vol.Optional(CONF_CHARGE_FULL_INTEGRATIONS): charge_map(CONF_CHARGE_FULL),
        vol.Optional(CONF_CHARGE_RISE_INTEGRATIONS): charge_map(CONF_CHARGE_RISE),
        vol.Optional(CONF_CHARGE_STALL_INTEGRATIONS): charge_map(CONF_CHARGE_STALL),
        vol.Optional(CONF_CHARGE_STOP_INTEGRATIONS): bool_map,
        vol.Optional(CONF_CHARGE_LIVE_INTEGRATIONS): bool_map,
        vol.Optional(CONF_SIGNAL_LOW): signal_map,
        vol.Optional(CONF_SIGNAL_LOW_INTEGRATIONS): signal_integrations_map,
        vol.Optional(CONF_OFFLINE_INTEGRATIONS): offline_map,
        vol.Optional(CONF_NOTIFY_DELAY_INTEGRATIONS): notify_delay_map,
        vol.Optional(CONF_FLAKY_INTEGRATIONS): flaky_map,
        vol.Optional(CONF_SILENT_AFTER): silent_value,
        vol.Optional(CONF_SILENT_INTEGRATIONS): silent_map,
        vol.Optional(CONF_LIVENESS_CONN_INTEGRATIONS): bool_map,
        vol.Optional(CONF_NOTIFY_SERVICE): _notify_target,
        **{vol.Optional(key): _notify_override for key in NOTIFY_TOPICS.values()},
        vol.Optional(CONF_AI_TASK): _ai_task,
        **{vol.Optional(key): _sensor_option for key in (CONF_STATUS_CPU_ENTITY, CONF_STATUS_RAM_ENTITY, CONF_STATUS_DISK_ENTITY)},
        vol.Optional(CONF_STATUS_NET_IFACE): _iface_option,
        vol.Optional(CONF_AI_PROMPT): ai_prompt,
        vol.Optional(CONF_NOTIFY_CLICK): vol.In(CLICK_TARGETS),
        vol.Optional(CONF_BATTERY_PUSH_MODE): vol.In(PUSH_MODES),
        vol.Optional(CONF_BATTERY_PUSH_TIME): push_time,
        vol.Optional(CONF_BATTERY_PUSH_DAILY): vol.In(DAILY_CONTENTS),
        **{vol.Optional(key): emoji for key in EMOJI_KEYS.values()},
    }
)


def values_from(options: Mapping[str, Any]) -> dict[str, Any]:
    """Alle Einstellungen mit wirksamem Wert (Options, sonst Standard)."""
    values: dict[str, Any] = {key: bool(options.get(key, default)) for key, default in BOOL_OPTIONS}
    for key, default in INT_OPTIONS:
        # Ungültig gespeichert (von Hand, ältere Version): Standard statt Fehler.
        number = _whole(options.get(key))
        low, high = INT_RANGES[key]
        values[key] = number if number is not None and low <= number <= high else default
    # "Erst melden nach" nie kürzer als "Ausgefallen nach" (seit 0.34.0): ein
    # früher gespeicherter kürzerer Wert wirkte schon immer wie "Ausgefallen
    # nach" (der Push kommt frühestens, wenn das Gerät als ausgefallen gilt).
    values[CONF_NOTIFY_DELAY] = max(values[CONF_NOTIFY_DELAY], values[CONF_OFFLINE_AFTER])
    values[CONF_EXCLUDE_INTEGRATIONS] = sorted(
        {d for d in options.get(CONF_EXCLUDE_INTEGRATIONS) or [] if isinstance(d, str)}
    )
    values[CONF_EXCLUDE_TYPES] = sorted({t for t in options.get(CONF_EXCLUDE_TYPES) or [] if t in DEVICE_TYPES})
    values[CONF_EXCLUDE_DEVICES] = sorted(
        {d for d in options.get(CONF_EXCLUDE_DEVICES) or [] if isinstance(d, str) and _DEVICE_RE.match(d)}
    )
    values[CONF_LABELS] = list(dict.fromkeys(d for d in options.get(CONF_LABELS) or [] if isinstance(d, str) and _LABEL_RE.match(d)))
    for key in (CONF_NOTIFY_EXCLUDE, CONF_PERSISTENT_EXCLUDE, CONF_BATTERY_PUSH_EXCLUDE, CONF_NEW_EXCLUDE, CONF_CHARGE_INTEGRATIONS):
        values[key] = sorted({d for d in options.get(key) or [] if isinstance(d, str) and _DOMAIN_RE.match(d)})
    # Ruhezeit (seit 2.95.0): ungültig gespeichert gilt der Standard
    try:
        values[CONF_QUIET_DAYS] = quiet.quiet_days(options.get(CONF_QUIET_DAYS)) if CONF_QUIET_DAYS in options else quiet.default_days()
    except vol.Invalid:
        values[CONF_QUIET_DAYS] = quiet.default_days()
    try:
        values[CONF_QUIET_TOPICS] = quiet.quiet_topics(options.get(CONF_QUIET_TOPICS)) if CONF_QUIET_TOPICS in options else list(quiet.DEFAULT_QUIET_TOPICS)
    except vol.Invalid:
        values[CONF_QUIET_TOPICS] = list(quiet.DEFAULT_QUIET_TOPICS)
    # Einrichtungsassistent (seit 2.135.0): ohne gültigen Wert gilt "done", damit bestehende Installationen kein Fenster bekommen
    values[CONF_WIZARD_STATE] = options.get(CONF_WIZARD_STATE) if options.get(CONF_WIZARD_STATE) in WIZARD_STATES else "done"
    done_at = _whole(options.get(CONF_WIZARD_DONE_AT))
    values[CONF_WIZARD_DONE_AT] = done_at if done_at is not None and done_at >= 0 else 0
    until = _whole(options.get(CONF_ROUTINES_PAUSE_UNTIL))
    values[CONF_ROUTINES_PAUSE_UNTIL] = until if until is not None and until > 0 else 0
    try:
        values[CONF_WIZARD_DRAFT] = wizard_draft(options.get(CONF_WIZARD_DRAFT))
    except vol.Invalid:
        values[CONF_WIZARD_DRAFT] = None
    values[CONF_QUIET_MODE] = options.get(CONF_QUIET_MODE) if options.get(CONF_QUIET_MODE) in quiet.QUIET_MODES else quiet.DEFAULT_QUIET_MODE
    fields = options.get(CONF_NOTIFY_FIELDS)
    values[CONF_NOTIFY_FIELDS] = (
        [f for f in NOTIFY_FIELDS if f in fields] if isinstance(fields, list) else list(DEFAULT_NOTIFY_FIELDS)
    )
    fields = options.get(CONF_BATTERY_FIELDS)
    values[CONF_BATTERY_FIELDS] = (
        [f for f in BATTERY_FIELDS if f in fields] if isinstance(fields, list) else list(DEFAULT_BATTERY_FIELDS)
    )
    fields = options.get(CONF_NEW_FIELDS)
    values[CONF_NEW_FIELDS] = [f for f in NEW_FIELDS if f in fields] if isinstance(fields, list) else list(DEFAULT_NEW_FIELDS)
    values[CONF_HIDE_CHIPS] = [k for k in CHIP_KEYS if k in set(options.get(CONF_HIDE_CHIPS) or [])]
    values[CONF_HIDE_CONNECTIONS] = sorted({c for c in options.get(CONF_HIDE_CONNECTIONS) or [] if c in CONNECTION_TYPES})
    # Reihenfolge bleibt, wie gespeichert (nicht sortieren); Unbekanntes fällt weg.
    values[CONF_CONNECTION_ORDER] = list(dict.fromkeys(c for c in options.get(CONF_CONNECTION_ORDER) or [] if c in CONNECTION_TYPES))
    values[CONF_CHIP_ORDER] = _stored_chip_order(options.get(CONF_CHIP_ORDER), values[CONF_CONNECTION_ORDER])
    try:
        values[CONF_CONNECTION_INTEGRATIONS] = connection_map(options.get(CONF_CONNECTION_INTEGRATIONS))
    except vol.Invalid:
        values[CONF_CONNECTION_INTEGRATIONS] = {}
    try:
        values[CONF_TYPE_INTEGRATIONS] = type_map(options.get(CONF_TYPE_INTEGRATIONS))
    except vol.Invalid:
        # Ungültig gespeichert: lieber keine eigenen Typen als ein Fehler.
        values[CONF_TYPE_INTEGRATIONS] = {}
    try:
        values[CONF_BATTERY_LOW_INTEGRATIONS] = battery_map(options.get(CONF_BATTERY_LOW_INTEGRATIONS))
    except vol.Invalid:
        # Ungültig gespeichert: lieber keine eigenen Schwellen als ein Fehler.
        values[CONF_BATTERY_LOW_INTEGRATIONS] = {}
    for key, source in ((CONF_CHARGE_FULL_INTEGRATIONS, CONF_CHARGE_FULL), (CONF_CHARGE_RISE_INTEGRATIONS, CONF_CHARGE_RISE), (CONF_CHARGE_STALL_INTEGRATIONS, CONF_CHARGE_STALL)):
        try:
            values[key] = charge_map(source)(options.get(key))
        except vol.Invalid:
            values[key] = {}
    try:
        values[CONF_LIVENESS_CONN_INTEGRATIONS] = bool_map(options.get(CONF_LIVENESS_CONN_INTEGRATIONS))
    except vol.Invalid:
        values[CONF_LIVENESS_CONN_INTEGRATIONS] = {}
    try:
        values[CONF_CHARGE_STOP_INTEGRATIONS] = bool_map(options.get(CONF_CHARGE_STOP_INTEGRATIONS))
    except vol.Invalid:
        values[CONF_CHARGE_STOP_INTEGRATIONS] = {}
    try:
        values[CONF_CHARGE_LIVE_INTEGRATIONS] = bool_map(options.get(CONF_CHARGE_LIVE_INTEGRATIONS))
    except vol.Invalid:
        values[CONF_CHARGE_LIVE_INTEGRATIONS] = {}
    try:
        values[CONF_SIGNAL_LOW] = signal_map(options.get(CONF_SIGNAL_LOW))
    except vol.Invalid:
        values[CONF_SIGNAL_LOW] = {}
    try:
        values[CONF_SIGNAL_LOW_INTEGRATIONS] = signal_integrations_map(options.get(CONF_SIGNAL_LOW_INTEGRATIONS))
    except vol.Invalid:
        values[CONF_SIGNAL_LOW_INTEGRATIONS] = {}
    try:
        values[CONF_OFFLINE_INTEGRATIONS] = offline_map(options.get(CONF_OFFLINE_INTEGRATIONS))
    except vol.Invalid:
        # Ungültig gespeichert: lieber überall der globale Wert als ein Fehler.
        values[CONF_OFFLINE_INTEGRATIONS] = {}
    try:
        values[CONF_NOTIFY_DELAY_INTEGRATIONS] = notify_delay_map(options.get(CONF_NOTIFY_DELAY_INTEGRATIONS))
    except vol.Invalid:
        values[CONF_NOTIFY_DELAY_INTEGRATIONS] = {}
    try:
        values[CONF_FLAKY_INTEGRATIONS] = flaky_map(options.get(CONF_FLAKY_INTEGRATIONS))
    except vol.Invalid:
        values[CONF_FLAKY_INTEGRATIONS] = {}
    # Ungültig gespeichert: aus bzw. keine eigenen Werte statt Fehler
    try:
        values[CONF_SILENT_AFTER] = silent_value(options.get(CONF_SILENT_AFTER, SILENT_OFF))
    except vol.Invalid:
        values[CONF_SILENT_AFTER] = SILENT_OFF
    try:
        values[CONF_SILENT_INTEGRATIONS] = silent_map(options.get(CONF_SILENT_INTEGRATIONS))
    except vol.Invalid:
        values[CONF_SILENT_INTEGRATIONS] = {}
    target = str(options.get(CONF_NOTIFY_SERVICE) or "").strip()
    values[CONF_NOTIFY_SERVICE] = target if _NOTIFY_RE.match(target) else NOTIFY_NONE
    # Eigenes Ziel je Reiter (seit 2.18.0): ungültig oder leer = das globale Ziel
    for key in NOTIFY_TOPICS.values():
        own = str(options.get(key) or "").strip()
        values[key] = own if _NOTIFY_RE.match(own) else ""
    for key in (CONF_STATUS_CPU_ENTITY, CONF_STATUS_RAM_ENTITY, CONF_STATUS_DISK_ENTITY):
        sensor = str(options.get(key) or "").strip()
        values[key] = sensor if _SENSOR_RE.match(sensor) else ""
    iface = str(options.get(CONF_STATUS_NET_IFACE) or "").strip()
    values[CONF_STATUS_NET_IFACE] = iface if _IFACE_RE.match(iface) else ""
    task = str(options.get(CONF_AI_TASK) or "").strip()
    values[CONF_AI_TASK] = task if _AI_TASK_RE.match(task) else ""
    try:
        values[CONF_AI_PROMPT] = ai_prompt(options.get(CONF_AI_PROMPT))
    except vol.Invalid:
        # Ungültig gespeichert: lieber der Standard als eine Fehlermeldung.
        values[CONF_AI_PROMPT] = ""
    click = options.get(CONF_NOTIFY_CLICK)
    values[CONF_NOTIFY_CLICK] = click if click in CLICK_TARGETS else CLICK_PANEL
    mode = options.get(CONF_BATTERY_PUSH_MODE)
    values[CONF_BATTERY_PUSH_MODE] = mode if mode in PUSH_MODES else PUSH_INSTANT
    try:
        values[CONF_BATTERY_PUSH_TIME] = push_time(options.get(CONF_BATTERY_PUSH_TIME))
    except vol.Invalid:
        values[CONF_BATTERY_PUSH_TIME] = DEFAULT_BATTERY_PUSH_TIME
    daily = options.get(CONF_BATTERY_PUSH_DAILY)
    values[CONF_BATTERY_PUSH_DAILY] = daily if daily in DAILY_CONTENTS else DAILY_NEW
    # Emoji der Push-Meldungen: None = Standard (ungültig gespeichert gilt der Standard).
    for key in EMOJI_KEYS.values():
        try:
            values[key] = emoji(options.get(key))
        except vol.Invalid:
            values[key] = None
    # Update-Erinnerung (seit 1.29.0)
    kinds = options.get(CONF_UPDATES_KINDS)
    values[CONF_UPDATES_KINDS] = [k for k in UPDATE_KINDS if k in kinds] if isinstance(kinds, list) else list(DEFAULT_UPDATES_KINDS)
    for key in (CONF_UPDATES_EXCLUDE, CONF_UPDATES_INCLUDE):
        values[key] = sorted({u for u in options.get(key) or [] if isinstance(u, str) and _UPDATE_ID_RE.match(u)})
    for key in (CONF_UPDATES_INTEGRATIONS_OFF, CONF_UPDATES_INTEGRATIONS_ON):
        values[key] = sorted({u for u in options.get(key) or [] if isinstance(u, str) and _DOMAIN_RE.match(u)})
    mode = options.get(CONF_UPDATES_MODE)
    values[CONF_UPDATES_MODE] = mode if mode in UPDATES_MODES else UPDATES_DAILY
    try:
        values[CONF_UPDATES_TIME] = push_time(options.get(CONF_UPDATES_TIME))
    except vol.Invalid:
        values[CONF_UPDATES_TIME] = DEFAULT_UPDATES_TIME
    try:
        values[CONF_UPDATE_CHECK_TIME] = push_time(options.get(CONF_UPDATE_CHECK_TIME)) if options.get(CONF_UPDATE_CHECK_TIME) else ""
    except vol.Invalid:
        values[CONF_UPDATE_CHECK_TIME] = ""
    try:
        values[CONF_STATUS_BACKUP_TIME] = push_time(options.get(CONF_STATUS_BACKUP_TIME)) if options.get(CONF_STATUS_BACKUP_TIME) else ""
    except vol.Invalid:
        values[CONF_STATUS_BACKUP_TIME] = ""
    repeat = options.get(CONF_UPDATES_REPEAT)
    values[CONF_UPDATES_REPEAT] = repeat if repeat in UPDATES_REPEATS else "never"
    return values


def current_values(entry: ConfigEntry) -> dict[str, Any]:
    return values_from(entry.options)


def effective(hass: HomeAssistant) -> dict[str, Any]:
    """Wirksame Einstellungen des (einzigen) Eintrags, ohne Eintrag die Standards."""
    entry = next(iter(hass.config_entries.async_entries(DOMAIN)), None)
    return values_from(entry.options if entry else {})


def notify_target(opts: Mapping[str, Any], topic: str) -> str:
    """Ziel der Meldungen eines Reiters (outage, battery, charge, new, updates, routines): das eigene, sonst das globale (seit 2.18.0)."""
    return str(opts.get(NOTIFY_TOPICS[topic]) or "") or opts[CONF_NOTIFY_SERVICE]


def notify_targets(hass: HomeAssistant, current: str, extra: Iterable[str] = ()) -> list[dict[str, Any]]:
    """
    Push-Ziele für Panel und Optionsdialog (wie unifi_dynamic): klassische
    notify-Dienste (auch Gruppen) und notify-Entitäten. "none" steht vorne.
    extra: weitere gewählte Ziele (eigene Ziele der Reiter), die es nicht mehr geben könnte.
    """
    targets: list[dict[str, Any]] = [{"value": NOTIFY_NONE, "kind": "none"}]
    known: set[str] = set()
    # Gruppen (seit 2.248.1): eigene Empfängergruppen und die von Home Assistant tragen "group" ("own" oder "ha"); das Panel stellt sie in der Auswahl zuoberst
    groups = group_services(hass)
    for name in sorted(hass.services.async_services_for_domain("notify")):
        # send_message ist der Dienst der Entitäten, persistent_notification
        # keine Push-Meldung.
        if name in ("send_message", "persistent_notification"):
            continue
        known.add(f"notify.{name}")
        entry = {"value": f"notify.{name}", "kind": "service"}
        if (group := groups.get(f"notify.{name}")) is not None:
            entry["group"] = group
        targets.append(entry)
    for entity_id in sorted(hass.states.async_entity_ids("notify")):
        if entity_id not in known:
            targets.append({"value": entity_id, "kind": "entity"})
    # Ein früher gewähltes Ziel, das es nicht mehr gibt, bleibt wählbar.
    for value in dict.fromkeys([current, *[e for e in extra if e]]):
        if value not in {t["value"] for t in targets}:
            targets.append({"value": value, "kind": "missing"})
    return targets


def signal_default(
    opts: Mapping[str, Any], domain: str | None, connection: str | None, signal: Mapping[str, Any] | None
) -> dict[str, Any]:
    """
    Warnschwelle des Empfangs ohne Einstellung des Geräts (seit 1.17.0):
    erst die Integration, dann der globale Wert, je für die Verbindungsart des
    Geräts. value ist "off", eine Zahl oder None (fester Standard); source
    nennt, woher sie kommt. Eine Zahl gilt nur für die passende Einheit (dBm
    negativ, LQI positiv); sonst zählt die nächste Stufe.
    """
    kind = (signal or {}).get("kind")
    per = opts.get(CONF_SIGNAL_LOW_INTEGRATIONS) or {}

    def fits(value: Any) -> bool:
        return value == SIGNAL_OFF or kind is None or (value < 0) == (kind == "dbm")

    # Labels des Geräts (seit 2.155.0): das strengste (aus, sonst die tiefere Schwelle), vor der Integration
    found = [(k, per[k][connection]) for k in label_keys(domain) if connection and k in per and connection in per[k] and fits(per[k][connection])]
    if found:
        key, value = lowest(found)
        return {"value": value, "source": "label", "label": key}
    tables = (
        ("integration", per.get(domain) or {} if domain else {}),
        ("global", opts.get(CONF_SIGNAL_LOW) or {}),
    )
    for source, table in tables:
        value = table.get(connection) if connection else None
        if value is None:
            continue
        if fits(value):
            return {"value": value, "source": source}
    return {"value": None, "source": None}


def battery_threshold(opts: Mapping[str, Any], domain: str | None) -> int | None:
    """Wirksame Schwelle für ein Gerät der Integration domain; None = Warnung aus."""
    _key, own = pick(opts.get(CONF_BATTERY_LOW_INTEGRATIONS), domain, lowest)
    value = opts[CONF_BATTERY_LOW] if own is None else own
    return None if value == BATTERY_OFF else value


def offline_setting_for(opts: Mapping[str, Any], domain: str | None) -> int | str:
    """Wirksame Einstellung "Ausgefallen nach" für ein Gerät der Integration (Label vor Integration vor global): Minuten, "off" oder "nostatus"."""
    _key, own = pick(opts.get(CONF_OFFLINE_INTEGRATIONS), domain, strictest_time)
    return opts[CONF_OFFLINE_AFTER] if own is None else own


def offline_after_for(opts: Mapping[str, Any], domain: str | None) -> float | None:
    """
    Wirksames "Ausgefallen nach" in Sekunden für ein Gerät der Integration; None = nicht überwacht. Ohne Online-Status ("nostatus") gilt die
    globale Zeit, damit "Erst melden nach" und die übrigen Zeiten weiter rechnen; ob das Gerät einen Status hat, sagt status_off_for.
    """
    value = offline_setting_for(opts, domain)
    if value == MONITOR_OFF:
        return None
    return opts[CONF_OFFLINE_AFTER] * 60 if value == MONITOR_NOSTATUS else value * 60


def status_off_for(opts: Mapping[str, Any], domain: str | None) -> bool:
    """Gilt für ein Gerät der Integration (Label vor Integration vor global) "Ohne Online-Status" (seit 2.156.0)."""
    return offline_setting_for(opts, domain) == MONITOR_NOSTATUS


def liveness_conn_for(opts: Mapping[str, Any], domain: str | None, own: bool | None = None) -> bool:
    """Zählt ein Verbindungssensor als Lebenszeichen (seit 2.184.0): eigene Wahl des Geräts (own), sonst Label (ein Aus gewinnt), Integration, global."""
    if own is not None:
        return own
    _key, value = pick(opts.get(CONF_LIVENESS_CONN_INTEGRATIONS), domain, off_wins)
    return bool(opts[CONF_LIVENESS_CONN]) if value is None else bool(value)


def silent_strictest(found: list[tuple[str, Any]]) -> tuple[str, Any]:
    """Mehrere Labels mit eigener Stille-Zeit: ein Aus (0) gewinnt, sonst die längere Zeit (weniger Ausfälle)."""
    for item in found:
        if item[1] == SILENT_OFF:
            return item
    return max(found, key=lambda kv: kv[1])


def silent_for(opts: Mapping[str, Any], domain: str | None, own: int | None = None) -> int:
    """Wirksames "Ausfall bei Stille" in Minuten, 0 = aus (seit 2.252.0): eigenes des Geräts (own), sonst Label, Integration, global."""
    if own is None:
        _key, own = pick(opts.get(CONF_SILENT_INTEGRATIONS), domain, silent_strictest)
    return int(own) if own is not None else int(opts.get(CONF_SILENT_AFTER) or SILENT_OFF)


def flaky_for(opts: Mapping[str, Any], domain: str | None, own: int | None = None) -> int:
    """Wirksames "Instabil ab" (seit 2.182.0): eigenes des Geräts (own), sonst Label, sonst Integration, sonst das globale."""
    if own is None:
        _key, own = pick(opts.get(CONF_FLAKY_INTEGRATIONS), domain, highest)
    return own if own is not None else opts[CONF_FLAKY_OUTAGES]


def notify_delay_for(opts: Mapping[str, Any], domain: str | None, own: int | None = None, offline_after: float | None = None) -> int:
    """
    Wirksames "Erst melden nach" in Minuten (seit 2.91.0): eigenes des Geräts (own), sonst das der Integration, sonst das globale. Nie kürzer als
    das wirksame "Ausgefallen nach" des Geräts (offline_after, Sekunden; None = nicht überwacht): der Push kommt frühestens, wenn das Gerät als
    ausgefallen gilt.
    """
    if own is None:
        _key, own = pick(opts.get(CONF_NOTIFY_DELAY_INTEGRATIONS), domain, strictest_time)
    value = own if own is not None else opts[CONF_NOTIFY_DELAY]
    if offline_after is not None:
        value = max(value, -(-int(offline_after) // 60))
    return value


def notify_delay_conflicts(options: Mapping[str, Any], before: Mapping[str, Any]) -> list[str]:
    """
    Integrationen, bei denen ein eigenes "Erst melden nach" kürzer ist als das wirksame "Ausgefallen nach" der Integration (seit 2.91.0).
    Geprüft werden nur Integrationen, deren Wert sich gegenüber dem Gespeicherten (before) ändert: ein früher gespeicherter Widerspruch
    soll andere Änderungen nicht blockieren (zur Laufzeit gilt ohnehin der längere Wert, notify_delay_for).
    """
    now = values_from(options)
    old = values_from(before)
    bad = []
    for domain, delay in now[CONF_NOTIFY_DELAY_INTEGRATIONS].items():
        changed = delay != old[CONF_NOTIFY_DELAY_INTEGRATIONS].get(domain) or now[CONF_OFFLINE_INTEGRATIONS].get(domain) != old[CONF_OFFLINE_INTEGRATIONS].get(domain)
        offline = offline_after_for(now, domain)
        if changed and offline is not None and not status_off_for(now, domain) and delay * 60 < offline:
            bad.append(domain)
    return bad


def emoji_for(values: Mapping[str, Any], kind: str) -> str:
    """Wirksames Emoji einer Meldung (Standard, wenn nichts eingestellt ist); "" = keines."""
    own = values.get(EMOJI_KEYS[kind])
    return EMOJI_DEFAULTS[kind] if own is None else own


def limits() -> dict[str, list[int]]:
    """Bereiche der Zahlen für die Prüfung im Panel."""
    return {**{key: list(INT_RANGES[key]) for key, _default in INT_OPTIONS}, CONF_SILENT_AFTER: list(SILENT_RANGE)}


def delay_too_short(options: Mapping[str, Any]) -> bool:
    """
    "Erst melden nach" kürzer als "Ausgefallen nach" (beide gespeichert, wie
    sie gespeichert würden). Ein Wert aus früheren Versionen unter dem
    Bereich (0 = sobald ausgefallen) zählt nicht: er gilt als "Ausgefallen
    nach" (values_from).
    """
    delay = _whole(options.get(CONF_NOTIFY_DELAY))
    low, _high = INT_RANGES[CONF_NOTIFY_DELAY]
    if delay is None or delay < low:
        return False
    return delay < values_from(options)[CONF_OFFLINE_AFTER]


def apply_values(hass: HomeAssistant, entry: ConfigEntry, values: dict[str, Any], *, dry_run: bool = False) -> bool:
    """Prüft und speichert Werte aus dem Panel; True, wenn sich etwas änderte. dry_run: nur prüfen (für die Vorschau der Wiederherstellung)."""
    clean = PANEL_SCHEMA(values)
    options = {**entry.options, **clean}
    if (CONF_NOTIFY_DELAY in clean or CONF_OFFLINE_AFTER in clean) and delay_too_short(options):
        raise vol.Invalid("\"Erst melden nach\" darf nicht kürzer sein als \"Ausgefallen nach\"", path=[CONF_NOTIFY_DELAY])
    if (CONF_NOTIFY_DELAY_INTEGRATIONS in clean or CONF_OFFLINE_INTEGRATIONS in clean) and (bad := notify_delay_conflicts(options, entry.options)):
        raise vol.Invalid(
            f"\"Erst melden nach\" darf nicht kürzer sein als \"Ausgefallen nach\" ({', '.join(bad)})", path=[CONF_NOTIFY_DELAY_INTEGRATIONS]
        )
    # KI-Einschätzung nur einschalten, wenn es eine KI-Aufgabe gibt (seit 2.38.0): sonst scheitert jeder Aufruf mit "no preferred entity".
    # Wer sie schon eingeschaltet hat, bleibt unberührt (sonst liesse sich nichts anderes mehr speichern, wenn die Aufgabe wegfällt).
    if clean.get(CONF_AI_ASSESSMENT) is True and entry.options.get(CONF_AI_ASSESSMENT) is not True:
        from .ai_assessment import ai_ready  # noqa: PLC0415 - ai_assessment braucht options_api

        if not ai_ready(hass, str(options.get(CONF_AI_TASK) or "") or None):
            raise vol.Invalid(
                "Keine KI-Aufgabe ausgewählt: In Home Assistant unter \"KI-Vorschläge\" (/config/ai) bei \"Aufgaben zur Datengenerierung\" "
                "eine KI-Task-Entität wählen, dann lässt sich die KI-Einschätzung einschalten",
                path=[CONF_AI_ASSESSMENT],
            )
    # Pause ausgeschaltet: ein altes "bis" gilt nicht weiter (sonst pausiert die nächste Pause sofort bis zu einer alten Zeit)
    if clean.get(CONF_ROUTINES_PAUSE) is False:
        clean[CONF_ROUTINES_PAUSE_UNTIL] = 0
        options = {**entry.options, **clean}
    if options == dict(entry.options):
        return False
    if dry_run:
        return True
    # Debug-Protokoll: nur die Namen der geänderten Einstellungen, nie die Werte (Push-Ziele, Texte)
    keys = sorted(k for k in clean if entry.options.get(k) != options.get(k))
    hass.config_entries.async_update_entry(entry, options=options)
    activity.record(hass, "debug", "system", "options_saved", "Device Panel", keys=", ".join(keys[:15]) + (f" (+{len(keys) - 15})" if len(keys) > 15 else ""))
    return True
