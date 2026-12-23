"""Integration "Device Panel": Panel mit allen Geräten, Ausfällen und Softwarestand."""

from __future__ import annotations

import asyncio
import contextlib
import inspect
import logging
import shutil
import time
from pathlib import Path
from typing import Any

import voluptuous as vol
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.loader import async_get_integration

from . import activity, backup, options_api, panel_files, push_icon, renames, update_check, updates
from .availability import RANGES, AvailabilityLog
from .availability import ALIVE_KEY as ALIVE_STORE_KEY
from .availability import STORAGE_KEY as AVAILABILITY_STORE_KEY
from .ai_memory import DATA_KEY as AI_MEMORY_DATA_KEY, STORE_KEY as AI_MEMORY_STORE_KEY
from . import battery_library
from .battery_type import MAX_LEN as BATTERY_TYPE_MAX
from .battery import STORE_KEY as BATTERY_STORE_KEY
from .battery import BatteryWatch
from .newdevice import STORE_KEY as NEW_STORE_KEY
from .charge import STORE_KEY as CHARGE_STORE_KEY, ChargeNotifier
from .updates import STORE_KEY as UPDATES_STORE_KEY, UpdateNotifier
from .newdevice import NewDeviceNotifier
from .battery_history import RANGES as BATTERY_RANGES
from .battery_history import async_battery_history, battery_entity
from .favicon import FaviconError, async_fetch_favicon
from .outage import STORE_KEY as NOTIFY_STORE_KEY
from .quiet import STORE_KEY as QUIET_STORE_KEY
from .backup_alert import STORE_KEY as BACKUP_ALERT_STORE_KEY
from .outage import OutageNotifier
from .quiet import QuietManager
from .signal_history import RANGES as SIGNAL_RANGES
from .signal_history import RECENT_KEY as SIGNAL_RECENT_STORE_KEY
from .signal_history import STORAGE_KEY as SIGNAL_STORE_KEY
from .net_peak import STORAGE_KEY as NET_PEAKS_STORE_KEY
from .net_peak import async_setup as async_setup_net_peaks
from .silence import STORAGE_KEY as SILENCE_STORE_KEY
from .silence import SilenceWatch
from .signal_history import SignalLog, async_signal_history, async_signal_listeners
from . import magic
from .magic import STORE_KEY as MAGIC_STORE_KEY
from .magic import MagicPush
from .magic_history import async_history as async_magic_history
from .routines import STORE_KEY as ROUTINES_STORE_KEY
from .routines import RoutineManager
from .protocol import Protocol
from .protocol_ws import COMMANDS as PROTOCOL_COMMANDS
from .storage_ws import COMMANDS as STORAGE_COMMANDS
from .routines_ws import COMMANDS as ROUTINE_COMMANDS
from .status import COMMANDS as STATUS_COMMANDS
from .wizard import COMMANDS as WIZARD_COMMANDS
from .system_stats import COMMANDS as SYSTEM_COMMANDS
from .backup_alert import BackupAlert
from .healthcheck import async_get_healthcheck, async_stop_healthcheck
from .healthcheck_ws import COMMANDS as HEALTHCHECK_COMMANDS
from .recipient_groups import async_get_groups, async_stop_groups
from .recipient_groups import STORE_KEY as RECIPIENT_GROUPS_STORE_KEY
from .recipient_groups_ws import COMMANDS as RECIPIENT_GROUP_COMMANDS
from .status import StatusWatch
from .ai_assessment import ASK_ANSWER_MAX, ASK_MAX, ASK_QUESTION_MAX, AiError, async_ask, async_assess, async_clear, async_last, async_preview
from .ai_prompt import DEFAULT_PROMPT
from .const import (
    CONF_BATTERY_FIELDS,
    CONF_NOTIFY_SERVICE_MAGIC,
    CONF_SHOW_TAB_MAGIC,
    CONF_SHOW_TAB_SWITCHES,
    CONF_TAB_MAGIC_ONLY_USED,
    CONF_TAB_ROUTINES_ONLY_USED,
    CONF_SHOW_TAB_ROUTINES,
    DATA_HEALTHCHECK,
    HEALTHCHECK_STORE_KEY,
    HEALTHLOG_STORE_KEY,
    AI_PROMPT_MAX,
    DATA_PUSHLOG,
    DATA_SUMMARY,
    CONF_STATUS_CPU_MINUTES,
    CONF_STATUS_DISK_MINUTES,
    CONF_STATUS_RAM_MINUTES,
    LEGACY_STATUS_LOAD_MINUTES,
    RENAMED_OPTIONS,
    BATTERY_OFF,
    SIGNAL_DBM_RANGE,
    SIGNAL_LQI_RANGE,
    SIGNAL_OFF,
    CONNECTION_MANUAL,
    CONF_BATTERY_LOW,
    CONF_CHARGE_FULL,
    CONF_CHARGE_RISE,
    CONF_CHARGE_STALL,
    CONF_NOTIFY_SERVICE,
    NOTIFY_TOPICS,
    INT_RANGES,
    CONF_AVAIL_DAYS,
    CONF_AVAIL_MB,
    CONF_SIGNAL_DAYS,
    CONF_SIGNAL_MB,
    DATA_AVAILABILITY,
    DATA_HISTORY_LIMITS,
    DATA_BATTERY,
    DATA_MONITOR_PAUSE,
    DATA_NEW,
    DATA_ACTIVITY,
    DATA_CHARGE,
    DATA_UPDATES,
    DATA_CONNECTION_OVERRIDES,
    DATA_DEVICE_SETTINGS,
    DATA_OUTAGE,
    DATA_QUIET,
    DATA_PANEL_REGISTERED,
    DATA_PUSH_ICONS,
    DATA_PUSH_IMAGE,
    DATA_MAGIC,
    DATA_PROTOCOL,
    DATA_ROUTINES,
    DATA_BACKUP_ALERT,
    DATA_STATUS,
    DATA_SIGNAL,
    DATA_NET_PEAKS,
    DATA_SILENCE,
    DATA_TYPE_OVERRIDES,
    DATA_WS_REGISTERED,
    DEVICE_TYPES,
    DOMAIN,
    EMOJI_DEFAULTS,
    EMOJI_MAX,
    PANEL_DIR,
    PANEL_ELEMENT,
    PANEL_HTML_FILE,
    PANEL_MODULE_URL,
    PANEL_ICON,
    PANEL_PAGE_URL,
    CARD_URL,
    DATA_CARDS,
    PANEL_STATIC_URL_PATH,
    PANEL_TITLE,
    PANEL_URL_PATH,
    PUSH_DIR,
    PUSH_ICON_DIR,
    PUSH_ICON_URL_PATH,
    PUSH_IMAGE_FILE,
    PUSH_IMAGE_URL,
    PUSH_STATIC_URL_PATH,
    STORAGE_VERSION,
)
from .push_log import PUSH_STORE_KEY, PushLog
from .summary import PLATFORMS, SUMMARY_STORE_KEY, SummaryCoordinator
from .device_update import UpdateError, held_until
from .device_update import last_error as update_last_error
from .device_update import async_install as async_install_update
from . import services
from .monitor_pause import MonitorPauseWatch, async_set_pause
from .restart_pending import async_pending as async_restart_needed
from .update_queue import DATA_UPDATE_QUEUE, available as update_available, get_queue as get_update_queue
from .devices import (
    _async_save_devices,
    DATA_DEVICES_STORE,
    DEVICES_STORE_KEY,
    async_catalog,
    async_device_detail,
    async_integration_info,
    async_device_overrides,
    DATA_LIST,
    async_list_devices,
    async_shared_list,
    async_load_type_overrides,
    async_mark_start,
    async_reset_device_settings,
    async_set_connection_override,
    async_set_device_hidden,
    async_set_device_settings,
    async_set_type_override,
    device_battery_threshold,
    async_notify_delay_error,
    CHARGE_WH_MAX,
    device_settings,
    CHARGE_WH_MIN,
    valid_flaky_setting,
    valid_silent_setting,
    valid_notify_delay_setting,
    valid_offline_setting,
    valid_signal_setting,
)

_LOGGER = logging.getLogger(__name__)

DATA_PANEL_FILES = f"{DOMAIN}_panel_files"


def _migrate_options(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Optionen unter ihren alten Namen übernehmen: Timer → Routine (2.55.0), eine Mindestdauer für alle → je Art eine (2.77.0)."""
    old = {key: new for key, new in RENAMED_OPTIONS.items() if key in entry.options}
    legacy = LEGACY_STATUS_LOAD_MINUTES in entry.options
    if not old and not legacy:
        return
    options = {key: value for key, value in entry.options.items() if key not in old and key != LEGACY_STATUS_LOAD_MINUTES}
    for key, new in old.items():
        options.setdefault(new, entry.options[key])
    if legacy:
        for key in (CONF_STATUS_CPU_MINUTES, CONF_STATUS_RAM_MINUTES, CONF_STATUS_DISK_MINUTES):
            options.setdefault(key, entry.options[LEGACY_STATUS_LOAD_MINUTES])
    hass.config_entries.async_update_entry(entry, options=options)


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """
    Einmalige Umstellung bestehender Einträge. 1.2 (2.266.0): Der Batterietyp gehört zum Inhalt der Batterie-Meldung; wer den Inhalt
    schon gespeichert hat, bekommt ihn einmal dazu (abwählbar wie jede Angabe). Danach bleibt die Wahl des Nutzers unangetastet.
    """
    if entry.version > 1:
        return False
    if entry.minor_version < 2:
        options = dict(entry.options)
        fields = options.get(CONF_BATTERY_FIELDS)
        if isinstance(fields, list) and "battery_type" not in fields:
            options[CONF_BATTERY_FIELDS] = [*fields, "battery_type"]
        hass.config_entries.async_update_entry(entry, options=options, minor_version=2)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    try:
        return await _async_setup(hass, entry)
    except (Exception, asyncio.CancelledError):
        # Home Assistant entlädt einen Eintrag nicht, dessen Einrichten gescheitert ist: ohne Abbau liefen die schon gestarteten Teile weiter (auch nach
        # dem Entfernen), und der nächste Versuch übersprünge sie halb eingerichtet
        with contextlib.suppress(Exception):
            await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
        await _async_teardown(hass)
        raise


async def _async_setup(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    async_mark_start(hass)
    _migrate_options(hass, entry)
    # Protokoll (seit 1.38.0): der Eintrag "gestartet" nennt die Version, die gerade läuft.
    integration = await async_get_integration(hass, DOMAIN)
    await activity.async_restore(hass)
    activity.record(hass, "info", "system", "sys_start", "Device Panel", version=str(integration.version))
    # Meldungsprotokoll vor allen Meldungen (seit 2.124.0): auch die erste Meldung nach dem Start gehört hinein
    if DATA_PUSHLOG not in hass.data:
        push_log = PushLog(hass)
        await push_log.async_start()
        hass.data[DATA_PUSHLOG] = push_log
    await _async_register_push_path(hass)
    await _async_register_push_icons(hass)
    await _async_register_panel(hass)
    _async_register_websocket_commands(hass)
    # Typ von Hand und Einstellungen pro Gerät vor dem Protokoll: beide
    # entscheiden mit, was überwacht und gemeldet wird.
    await async_load_type_overrides(hass)
    # Merkliste der letzten Meldungen (seit 2.252.0) vor dem Protokoll: es liest sie bei jeder Prüfung
    if DATA_SILENCE not in hass.data:
        silence_watch = SilenceWatch(hass)
        await silence_watch.async_load()
        hass.data[DATA_SILENCE] = silence_watch
    # Aufzeichnung der Netzwerk-Spitzen (seit 2.253.0): stündlich aus dem Verlauf, bevor der Recorder die Zählerstände löscht
    if DATA_NET_PEAKS not in hass.data:
        entry.async_on_unload(await async_setup_net_peaks(hass))
    # Vor den Verläufen: ändert der Nutzer eine Grenze, während noch eingerichtet wird, gilt sie beim nächsten Speichern als geändert
    hass.data[DATA_HISTORY_LIMITS] = _history_limits(hass)
    if DATA_AVAILABILITY not in hass.data:
        log = AvailabilityLog(hass)
        await log.async_start()
        hass.data[DATA_AVAILABILITY] = log
    # Empfängergruppen (seit 2.248.0): eigene Dienste notify.<name> und vor allen Meldungen, die an sie gehen; ein Fehler hier darf das Panel nicht verhindern
    try:
        await (await async_get_groups(hass)).async_start()
    except Exception:  # noqa: BLE001 - Zusatz: das Panel läuft auch ohne die Gruppen
        _LOGGER.exception("Starting the recipient groups failed; the panel runs without them")
    # Die Ruhezeit zuerst: alle Meldungen laufen durch push.async_push und werden dort gegebenenfalls zurückgehalten
    if DATA_QUIET not in hass.data:
        quiet_manager = QuietManager(hass)
        await quiet_manager.async_start()
        hass.data[DATA_QUIET] = quiet_manager
    if DATA_OUTAGE not in hass.data:
        notifier = OutageNotifier(hass, hass.data[DATA_AVAILABILITY])
        await notifier.async_start()
        hass.data[DATA_OUTAGE] = notifier
    if DATA_MONITOR_PAUSE not in hass.data:
        pause_watch = MonitorPauseWatch(hass)
        await pause_watch.async_start()
        hass.data[DATA_MONITOR_PAUSE] = pause_watch
    if DATA_BATTERY not in hass.data:
        watch = BatteryWatch(hass)
        await watch.async_start()
        hass.data[DATA_BATTERY] = watch
    if DATA_NEW not in hass.data:
        new_devices = NewDeviceNotifier(hass)
        await new_devices.async_start()
        hass.data[DATA_NEW] = new_devices
    if DATA_CHARGE not in hass.data:
        charge_notifier = ChargeNotifier(hass)
        await charge_notifier.async_start()
        hass.data[DATA_CHARGE] = charge_notifier
    if DATA_UPDATES not in hass.data:
        update_notifier = UpdateNotifier(hass)
        await update_notifier.async_start()
        hass.data[DATA_UPDATES] = update_notifier
    if DATA_SIGNAL not in hass.data:
        signal_log = SignalLog(hass)
        await signal_log.async_start()
        hass.data[DATA_SIGNAL] = signal_log
    # Das Protokoll bleibt beim Entladen im Speicher (wie das Aktivitätsprotokoll): ausstehende (verzögerte) Schreibvorgänge dürfen beim
    # Neuladen der Integration nicht verloren gehen.
    if DATA_PROTOCOL not in hass.data:
        protocol_log = Protocol(hass)
        await protocol_log.async_load()
        hass.data[DATA_PROTOCOL] = protocol_log
    if DATA_MAGIC not in hass.data:
        magic_push = MagicPush(hass)
        await magic_push.async_start()
        hass.data[DATA_MAGIC] = magic_push
    if DATA_ROUTINES not in hass.data:
        routine_manager = RoutineManager(hass)
        await routine_manager.async_start()
        hass.data[DATA_ROUTINES] = routine_manager
    # Protokolle von Meldungen und Routinen, die es nicht mehr gibt (zum Beispiel nach einer Wiederherstellung), entfernen
    await hass.data[DATA_PROTOCOL].async_prune({r["id"] for r in hass.data[DATA_MAGIC].rules()} | {r["id"] for r in hass.data[DATA_ROUTINES].routines()})
    # Als Letzter: der Wächter prüft die anderen Teile (status.py)
    if DATA_STATUS not in hass.data:
        status_watch = StatusWatch(hass)
        await status_watch.async_start()
        hass.data[DATA_STATUS] = status_watch
    # Batterietyp aus der Bibliothek (seit 2.264.0): lädt erst nach dem Start und nur bei Bedarf; ein Fehler darf das Panel nicht verhindern
    if battery_library.DATA_KEY not in hass.data:
        try:
            library = battery_library.BatteryLibrary(hass)
            await library.async_start()
            hass.data[battery_library.DATA_KEY] = library
        except Exception:  # noqa: BLE001 - Zusatz: das Panel läuft auch ohne die Bibliothek
            _LOGGER.exception("Starting the battery library failed; the panel runs without it")
    if DATA_BACKUP_ALERT not in hass.data:
        backup_alert = BackupAlert(hass)
        await backup_alert.async_start()
        hass.data[DATA_BACKUP_ALERT] = backup_alert
    # HealthCheck-Dienste (seit 2.236.0): nach Ausfällen, Batterie und Backup-Wächter, deren Zustand sie lesen. Ein Fehler hier darf das Panel nicht verhindern.
    try:
        (await async_get_healthcheck(hass)).async_start()
    except Exception:  # noqa: BLE001 - Zusatz: das Panel läuft auch ohne die Lebenszeichen
        _LOGGER.exception("Starting the health check services failed; the panel runs without them")
    # Eigene Entitäten (seit 2.122.0): ein Fehler hier darf das Panel nicht verhindern, die Entitäten bleiben dann nur nicht verfügbar
    if DATA_SUMMARY not in hass.data:
        summary_coordinator = SummaryCoordinator(hass, entry)
        await summary_coordinator.async_load()
        await summary_coordinator.async_refresh()
        hass.data[DATA_SUMMARY] = summary_coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await update_check.async_load_panel_settings(hass)
    update_check.async_start_daily(hass)
    services.async_register(hass)
    # Umbenannte Entitäten in Magic Push, Routinen und den Lebenszeichen nachführen (seit 2.268.0)
    entry.async_on_unload(renames.async_setup(hass))
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


def _history_limits(hass: HomeAssistant) -> dict[str, tuple[Any, Any]]:
    """Aufbewahrung in Tagen und MB der beiden grossen Verläufe."""
    opts = options_api.effective(hass)
    return {DATA_AVAILABILITY: (opts[CONF_AVAIL_DAYS], opts[CONF_AVAIL_MB]), DATA_SIGNAL: (opts[CONF_SIGNAL_DAYS], opts[CONF_SIGNAL_MB])}


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Optionen geändert (Panel oder Optionsdialog): kein Reload nötig."""
    # Tägliche Prüfung zu einer anderen Uhrzeit: Zeitgeber neu setzen. Ein- und Ausschalten wirkt erst über die Meldung am Schluss
    update_check.async_reschedule_daily(hass)
    # Bibliothek der Batterietypen: eingeschaltet lädt sie gleich (seit 2.264.0)
    if (library := battery_library.get(hass)) is not None:
        library.options_changed()
    # Batterie: Schwelle oder Meldungsart geändert, sofort neu prüfen.
    if (watch := hass.data.get(DATA_BATTERY)) is not None:
        await watch.async_options_changed()
    # Backup-Meldung: ausgeschaltet verwirft eine zurückgehaltene, eine neue Uhrzeit gilt sofort.
    if (backup_alert := hass.data.get(DATA_BACKUP_ALERT)) is not None:
        await backup_alert.async_options_changed()
    # Neue Geräte: ausgeschaltet verwirft Offenes.
    if (new_devices := hass.data.get(DATA_NEW)) is not None:
        await new_devices.async_options_changed()
    # Lademeldung: Geräte neu bestimmen.
    if (charge_notifier := hass.data.get(DATA_CHARGE)) is not None:
        await charge_notifier.async_rebuild()
        # Live-Aktivität: eine geänderte Einstellung oder ein anderes Ziel wirkt sofort (ausschalten beendet sie)
        charge_notifier.live_check()
    # Update-Erinnerung: Zeitpunkt oder Ausschalten.
    if (update_notifier := hass.data.get(DATA_UPDATES)) is not None:
        await update_notifier.async_options_changed()
    # Routinen: das Ende einer befristeten Pause neu planen (seit 2.175.0)
    if (routine_manager := hass.data.get(DATA_ROUTINES)) is not None:
        routine_manager.async_options_changed()
    # Ausfälle: Verzögerung, Integrationen, anhaltende Benachrichtigung.
    if (notifier := hass.data.get(DATA_OUTAGE)) is not None:
        await notifier.async_options_changed()
    # Ruhezeit: geänderte Zeiten oder Auswahl stellen Gehaltenes zu, wenn es nicht mehr gehalten wird.
    if (quiet_manager := hass.data.get(DATA_QUIET)) is not None:
        await quiet_manager.async_options_changed()
    # Grösse der Protokolle (seit 2.105.0): eine tiefere Grenze kürzt sofort
    activity.apply_limits(hass)
    if (protocol_log := hass.data.get(DATA_PROTOCOL)) is not None:
        protocol_log.enforce()
    # Aufbewahrung der Verläufe von Verfügbarkeit und Empfang (seit 2.117.0). Nur bei geänderter Grenze: das Kürzen misst den ganzen Verlauf, bei
    # vielen MB dauert das fast eine halbe Sekunde. Gemerkt wird erst danach: scheitert es, gilt die Grenze beim nächsten Mal weiter als geändert.
    applied = hass.data.setdefault(DATA_HISTORY_LIMITS, {})
    for key, limit in _history_limits(hass).items():
        if applied.get(key) != limit and (history := hass.data.get(key)) is not None:
            history.apply_limits()
            applied[key] = limit
    if (push_log := hass.data.get(DATA_PUSHLOG)) is not None:
        push_log.apply_limits()
    # Meldung "Neue Version" nachführen: zuletzt, denn die Abfrage bei GitHub kann 10 s und mehr dauern und hielte sonst alles Übrige auf
    await update_check.async_refresh_issue(hass)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    await _async_teardown(hass)
    return True


async def _async_teardown(hass: HomeAssistant) -> None:
    """Alle laufenden Teile stoppen und Offenes schreiben: beim Entladen und nach einem gescheiterten Einrichten (dann fehlen spätere Teile)."""
    hass.data.pop(DATA_SUMMARY, None)
    services.async_unregister(hass)
    if hass.data.pop(DATA_PANEL_REGISTERED, None):
        frontend.async_remove_panel(hass, PANEL_URL_PATH)
    if (notifier := hass.data.pop(DATA_OUTAGE, None)) is not None:
        await notifier.async_stop()
    if (quiet_manager := hass.data.pop(DATA_QUIET, None)) is not None:
        await quiet_manager.async_stop()
    if (log := hass.data.pop(DATA_AVAILABILITY, None)) is not None:
        await log.async_stop()
    if (silence_watch := hass.data.pop(DATA_SILENCE, None)) is not None:
        await silence_watch.async_save()
    if (net_peaks := hass.data.pop(DATA_NET_PEAKS, None)) is not None:
        await net_peaks.async_save()
    if (new_devices := hass.data.pop(DATA_NEW, None)) is not None:
        await new_devices.async_stop()
    if (update_queue := hass.data.pop(DATA_UPDATE_QUEUE, None)) is not None:
        update_queue.stop()
    if (update_notifier := hass.data.pop(DATA_UPDATES, None)) is not None:
        await update_notifier.async_stop()
    if (charge_notifier := hass.data.pop(DATA_CHARGE, None)) is not None:
        await charge_notifier.async_stop()
    if (pause_watch := hass.data.pop(DATA_MONITOR_PAUSE, None)) is not None:
        await pause_watch.async_stop()
    if (watch := hass.data.pop(DATA_BATTERY, None)) is not None:
        await watch.async_stop()
    if (signal_log := hass.data.pop(DATA_SIGNAL, None)) is not None:
        await signal_log.async_stop()
    if (magic_push := hass.data.pop(DATA_MAGIC, None)) is not None:
        await magic_push.async_stop()
    await async_stop_healthcheck(hass)
    await async_stop_groups(hass)
    if (backup_alert := hass.data.pop(DATA_BACKUP_ALERT, None)) is not None:
        await backup_alert.async_stop()
    if (status_watch := hass.data.pop(DATA_STATUS, None)) is not None:
        await status_watch.async_stop()
    if (push_log := hass.data.pop(DATA_PUSHLOG, None)) is not None:
        await push_log.async_stop()
    if (routine_manager := hass.data.pop(DATA_ROUTINES, None)) is not None:
        await routine_manager.async_stop()
    update_check.async_stop_daily(hass)
    hass.data.pop(DATA_LIST, None)
    if (library := hass.data.pop(battery_library.DATA_KEY, None)) is not None:
        await library.async_stop()
    # Letzte KI-Einschätzungen: bleiben im Speicher, Offenes wird jetzt geschrieben
    if (ai_memory := hass.data.get(AI_MEMORY_DATA_KEY)) is not None:
        await ai_memory.async_flush()
    activity.record(hass, "debug", "system", "sys_stop", "Device Panel")
    # Das Protokoll (und der Debug-Schalter) bleibt beim Entladen stehen: ein Neuladen der Integration
    # hätte sonst den Debug-Modus ausgeschaltet. Der Schalter gilt 48 Stunden, auch über Neustarts
    # von HA (siehe activity.async_restore; entfernt wird er in async_remove_entry).


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """
    Integration entfernt: ihre eigenen Dateien löschen (Entscheid des Nutzers,
    2026-10-02), damit nichts zurückbleibt. Verfügbarkeitsprotokoll,
    Einstellungen pro Gerät (Typ, Verbindungsart, Batterie, Meldungen),
    gemeldete Ausfälle und Batterien, Empfangsverlauf, HealthCheck-Dienste
    (ihre Ping-Adressen sind geheim), zurückgehaltene Meldungen, gemeinsame
    Panel-Einstellungen. HA ruft
    das erst nach dem Entladen auf; dort wurde alles Ausstehende geschrieben.
    """
    await activity.async_forget(hass)
    if (protocol_log := hass.data.pop(DATA_PROTOCOL, None)) is None:
        protocol_log = Protocol(hass)
        await protocol_log.async_load()
    await protocol_log.async_remove_all()
    for key in (push_icon.STORE_KEY, AVAILABILITY_STORE_KEY, ALIVE_STORE_KEY, SIGNAL_RECENT_STORE_KEY, SILENCE_STORE_KEY, NET_PEAKS_STORE_KEY, DEVICES_STORE_KEY, NOTIFY_STORE_KEY, BATTERY_STORE_KEY, NEW_STORE_KEY, UPDATES_STORE_KEY, CHARGE_STORE_KEY, SIGNAL_STORE_KEY, MAGIC_STORE_KEY, RECIPIENT_GROUPS_STORE_KEY, ROUTINES_STORE_KEY, AI_MEMORY_STORE_KEY, SUMMARY_STORE_KEY, PUSH_STORE_KEY, HEALTHCHECK_STORE_KEY, HEALTHLOG_STORE_KEY, QUIET_STORE_KEY, BACKUP_ALERT_STORE_KEY, update_check.PANEL_STORE_KEY):
        await Store(hass, STORAGE_VERSION, key).async_remove()
    # Komprimierte Panel-Dateien (seit 2.268.0)
    await hass.async_add_executor_job(lambda: shutil.rmtree(_panel_cache(hass), ignore_errors=True))
    # Gespeicherte Bibliothek der Batterietypen (seit 2.264.0)
    await Store(hass, battery_library.STORE_VERSION, battery_library.STORE_KEY).async_remove()
    # Heruntergeladene Icons der Meldungen; der statische Pfad bleibt bis zum
    # Neustart angemeldet, der Ordner wird bei Bedarf neu angelegt.
    await hass.async_add_executor_job(lambda: shutil.rmtree(_icon_dir(hass), ignore_errors=True))
    if isinstance(state := hass.data.get(DATA_PUSH_ICONS), dict):
        state["missing"].clear()
    # Geladene Stände vergessen: ein neues Einrichten ohne Neustart beginnt leer.
    for key in (DATA_ACTIVITY, DATA_TYPE_OVERRIDES, DATA_DEVICE_SETTINGS, DATA_CONNECTION_OVERRIDES, AI_MEMORY_DATA_KEY, update_check.PANEL_DATA_KEY, DATA_DEVICES_STORE, update_check.PANEL_STORE_DATA_KEY):
        hass.data.pop(key, None)


# ---------------------------------------------------------------------------
# Mitgeliefertes Bild für Push-Meldungen
# ---------------------------------------------------------------------------


async def _async_register_push_path(hass: HomeAssistant) -> None:
    """
    Macht den Ordner push/ unter PUSH_STATIC_URL_PATH abrufbar.

    Statische Pfade werden ohne Authentifizierung ausgeliefert, genau wie
    /local/. Nur so kann die Companion-App das Bild einer Push-Meldung laden.
    Läuft einmal pro Home-Assistant-Instanz; der Merker bleibt beim Entladen
    stehen, weil HA statische Pfade nicht wieder abmelden kann.
    """
    if DATA_PUSH_IMAGE in hass.data:
        return

    push_path = Path(__file__).parent / PUSH_DIR
    if not await hass.async_add_executor_job((push_path / PUSH_IMAGE_FILE).is_file):
        hass.data[DATA_PUSH_IMAGE] = None
        _LOGGER.debug("%s fehlt, Push-Meldungen kommen ohne Bild", PUSH_IMAGE_FILE)
        return

    try:
        await hass.http.async_register_static_paths(
            [StaticPathConfig(PUSH_STATIC_URL_PATH, str(push_path), True)]
        )
    except Exception as err:  # noqa: BLE001 - das Bild ist nur Kosmetik
        hass.data[DATA_PUSH_IMAGE] = None
        _LOGGER.warning(
            "Statischer Pfad %s konnte nicht registriert werden (%s), "
            "Push-Meldungen kommen ohne Bild",
            PUSH_STATIC_URL_PATH,
            err,
        )
        return

    hass.data[DATA_PUSH_IMAGE] = PUSH_IMAGE_URL


def _icon_dir(hass: HomeAssistant) -> Path:
    return Path(hass.config.path(".storage", PUSH_ICON_DIR))


async def _async_register_push_icons(hass: HomeAssistant) -> None:
    """
    Macht den Ordner mit den Integrations-Icons der Meldungen abrufbar (wie
    push/, aber beschreibbar und ohne Zwischenspeicher-Kopfzeilen). Läuft
    einmal pro Home-Assistant-Instanz; schlägt es fehl, bleibt es beim
    Device-Panel-Icon.
    """
    if DATA_PUSH_ICONS in hass.data:
        return
    folder = _icon_dir(hass)
    try:
        await hass.async_add_executor_job(lambda: folder.mkdir(parents=True, exist_ok=True))
        secret = await push_icon.async_secret(hass)
        await hass.async_add_executor_job(push_icon.remove_plain, folder)
        await hass.http.async_register_static_paths([StaticPathConfig(PUSH_ICON_URL_PATH, str(folder), False)])
    except Exception as err:  # noqa: BLE001 - die Icons sind nur Kosmetik
        hass.data[DATA_PUSH_ICONS] = None
        _LOGGER.warning(
            "Statischer Pfad %s konnte nicht registriert werden (%s), "
            "Push-Meldungen zeigen das Device-Panel-Icon",
            PUSH_ICON_URL_PATH,
            err,
        )
        return
    hass.data[DATA_PUSH_ICONS] = {"dir": folder, "lock": asyncio.Lock(), "missing": {}, "secret": secret}


def _panel_cache(hass: HomeAssistant) -> Path:
    """Ordner der komprimierten Panel-Dateien (panel_files.py)."""
    return Path(hass.config.path(".cache", DOMAIN))


def _register_cards(hass: HomeAssistant) -> None:
    """Dashboard-Karten anmelden (seit 2.216.0): HA bindet das Modul beim Laden der Seite ein, dann erscheinen die Karten im Auswahldialog.

    Zusatz: ein Fehler hier darf die Integration nie mitnehmen. Die Adresse wird nur einmal je Lauf von HA angemeldet (sie lässt sich nicht abmelden).
    """
    if hass.data.get(DATA_CARDS):
        return
    try:
        frontend.add_extra_js_url(hass, CARD_URL)
        hass.data[DATA_CARDS] = True
    except Exception:  # noqa: BLE001
        _LOGGER.exception("Die Dashboard-Karten konnten nicht angemeldet werden; das Panel läuft weiter")


def handles_safe_area() -> bool:
    """Kennt diese Version von Home Assistant eigene Panels, die die Abstände selbst freihalten (ab 2026.9)? Im Zweifel nein: dann iframe-Panel."""
    try:
        return "handle_safe_area" in inspect.signature(panel_custom.async_register_panel).parameters
    except (TypeError, ValueError):
        return False


async def _async_register_panel(hass: HomeAssistant) -> None:
    """
    Eigenes Panel (seit 2.259.0) oder eingebautes iframe-Panel. Ein iframe-Panel lässt Home Assistant absichtlich über dem Home-Balken enden
    (der dunkle Streifen unten). Ab Home Assistant 2026.9 gibt es panel_custom mit handle_safe_area: das Panel läuft weiter in einem eigenen
    Dokument (embed_iframe: eigene Stile, eigenes Scrollen), Home Assistant zeichnet aber keinen Kopf und hält keinen Abstand frei; das Panel
    zeichnet seinen Menüknopf selbst und reicht bis an den unteren Rand. Ältere Versionen behalten das iframe-Panel wie bisher.
    """
    if hass.data.get(DATA_PANEL_REGISTERED):
        return
    panel_dir = Path(__file__).parent / PANEL_DIR
    if not await hass.async_add_executor_job((panel_dir / PANEL_HTML_FILE).is_file):
        _LOGGER.warning("%s fehlt, Panel wird nicht registriert", PANEL_HTML_FILE)
        return
    # Der Pfad gilt, bis Home Assistant neu startet: nach einem Reload nicht nochmals vorbereiten (das räumte den benutzten Ordner weg)
    cache = _panel_cache(hass)
    if (served := hass.data.get(DATA_PANEL_FILES)) is not None:
        # Entfernt und ohne Neustart wieder eingerichtet: der angemeldete Ordner wurde gelöscht
        await hass.async_add_executor_job(panel_files.restore, panel_dir, served)
    else:
        served = await hass.async_add_executor_job(panel_files.prepare, panel_dir, cache)
        try:
            await hass.http.async_register_static_paths([StaticPathConfig(PANEL_STATIC_URL_PATH, str(served), True)])
        except RuntimeError:
            pass
        hass.data[DATA_PANEL_FILES] = served
    _register_cards(hass)
    if handles_safe_area():
        await panel_custom.async_register_panel(
            hass,
            frontend_url_path=PANEL_URL_PATH,
            webcomponent_name=PANEL_ELEMENT,
            sidebar_title=PANEL_TITLE,
            sidebar_icon=PANEL_ICON,
            module_url=PANEL_MODULE_URL,
            embed_iframe=True,
            require_admin=True,
            handle_safe_area=True,
        )
    else:
        frontend.async_register_built_in_panel(
            hass,
            component_name="iframe",
            sidebar_title=PANEL_TITLE,
            sidebar_icon=PANEL_ICON,
            frontend_url_path=PANEL_URL_PATH,
            config={"url": PANEL_PAGE_URL},
            require_admin=True,
        )
    hass.data[DATA_PANEL_REGISTERED] = True


# ---------------------------------------------------------------------------
# WebSocket
# ---------------------------------------------------------------------------


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/quick_state"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_quick_state(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """
    Nur das, was der Launcher schnell braucht (seit 2.258.0): die Zahl der offenen Updates und die Integrationen mit ausstehendem Neustart, frisch
    gelesen (ohne den Zwischenspeicher der Geräteliste). Das Panel fragt es alle 3 Sekunden, solange der Launcher oder ein Update offen ist; die
    ganze Geräteliste dafür so oft zu holen wäre unnötig schwer.
    """
    connection.send_result(
        msg["id"], {"updates": len(update_available(hass)), "restart_needed": await async_restart_needed(hass)}
    )


# shared: Abfrage im Takt; ohne es (nach einer Änderung, ältere Panel-Fassungen) kommt immer der Stand von jetzt
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/list_devices", vol.Optional("shared", default=False): bool})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_list_devices(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Alle Geräte mit Status, Verbindung, Empfang, Batterie und Softwarestand."""
    if msg["shared"]:
        # Eigene Kopie: die Felder unten gehören nicht in das geteilte Ergebnis. Die Uhrzeit muss von jetzt sein, das Panel stellt seine Uhr danach
        result = {**await async_shared_list(hass), "now": dt_util.utcnow().isoformat()}
    else:
        result = await async_list_devices(hass, hass.data.get(DATA_AVAILABILITY))
    # Zahl der offenen, startbaren Updates für den Launcher (App "Updates", seit 2.188.0: auch Apps, HACS und Home Assistant)
    result["updates"] = len(update_available(hass))
    # Integrationen, die nach einem Update einen Neustart brauchen (seit 2.254.0): der Punkt am Launcher und die Pille "Neustart" hängen nicht mehr
    # an der Update-Entität von HACS bzw. dem Marketplace und gelten auch für andere Integrationen (die App "Updates" zeigte es bisher allein)
    result["restart_needed"] = await async_restart_needed(hass, cached=True)
    # Dienste mit einem Fehler (seit 2.241.0): rote Zeile unter dem Ausfall-Puls und Abschnitt "Dienste" im Fenster; nur Administratoren, leer ohne Fehler
    healthcheck = hass.data.get(DATA_HEALTHCHECK)
    result["health"] = healthcheck.overview() if healthcheck is not None else []
    # Alle Dienste mit Zustand (seit 2.245.0): das Herz in der Ecke der Kachel "Verfügbarkeit" erscheint nur, wenn es einen gibt
    result["health_services"] = healthcheck.states() if healthcheck is not None else []
    # Geräte mit Routinen (seit 2.244.0): der Reiter "Routinen" im Geräte-Fenster erscheint nur bei ihnen (Routinen richtet man zentral ein)
    routines_manager = hass.data.get(DATA_ROUTINES)
    result["routine_devices"] = routines_manager.device_ids() if routines_manager is not None else []
    # Reiter im Geräte-Fenster (seit 2.244.0, global)
    tabs = options_api.effective(hass)
    result["show_tab_routines"] = tabs[CONF_SHOW_TAB_ROUTINES]
    result["show_tab_magic"] = tabs[CONF_SHOW_TAB_MAGIC]
    # Reiter "Schalter" (seit 2.251.0): Standard aus
    result["show_tab_switches"] = tabs[CONF_SHOW_TAB_SWITCHES]
    # Reiter nur bei Geräten, die vorkommen (seit 2.246.0): Schalter je Reiter und die Geräte mit Meldungen
    result["tab_routines_only_used"] = tabs[CONF_TAB_ROUTINES_ONLY_USED]
    result["tab_magic_only_used"] = tabs[CONF_TAB_MAGIC_ONLY_USED]
    magic_push = hass.data.get(DATA_MAGIC)
    result["magic_devices"] = magic_push.device_ids() if magic_push is not None else []
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/updates_list"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_updates_list(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """App "Updates": offene Updates, der Stand der Warteschlange und Integrationen, die einen Neustart brauchen (seit 2.212.0)."""
    connection.send_result(
        msg["id"],
        {"available": update_available(hass), "queue": get_update_queue(hass).snapshot(), "restart_after": get_update_queue(hass).restart_after, "restart_needed": await async_restart_needed(hass)},
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/updates_start",
        vol.Required("entity_ids"): vol.All([str], vol.Length(max=500)),
        vol.Optional("backup", default=False): bool,
        vol.Optional("restart_after", default=False): bool,
    }
)
@websocket_api.require_admin
@callback
def _ws_updates_start(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Gewählte Geräte-Updates einreihen und starten (höchstens drei gleichzeitig, eines je Integration)."""
    connection.send_result(msg["id"], {"queue": get_update_queue(hass).enqueue(msg["entity_ids"], msg["backup"], msg["restart_after"], connection.context(msg)), "restart_after": get_update_queue(hass).restart_after})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/update_status", vol.Required("entity_id"): str})
@websocket_api.require_admin
@callback
def _ws_update_status(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Update-Fenster eines Geräts: der Fehlertext der Integration, falls sie das Update abgelehnt oder mit einem Fehler beendet hat."""
    connection.send_result(msg["id"], {"error": update_last_error(hass, msg["entity_id"])})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/update_install",
        vol.Required("device_id"): str,
        vol.Required("entity_id"): str,
        vol.Optional("backup", default=False): bool,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_update_install(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Update eines Geräts starten (nur Administratoren); die Ausfall-Meldungen des Geräts ruhen währenddessen."""
    try:
        async_install_update(hass, msg["device_id"], msg["entity_id"], msg["backup"], context=connection.context(msg))
    except UpdateError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    connection.send_result(msg["id"], {"hold_until": held_until(hass, msg["device_id"])})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/device", vol.Required("device_id"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_device(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Details für das Geräte-Popup."""
    detail = await async_device_detail(hass, msg["device_id"], hass.data.get(DATA_AVAILABILITY))
    if detail is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "device not found")
        return
    connection.send_result(msg["id"], detail)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/availability",
        vol.Required("device_id"): str,
        vol.Optional("range", default="24h"): vol.In(list(RANGES)),
    }
)
@websocket_api.require_admin
@callback
def _ws_availability(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Verlauf für das Statistik-Fenster."""
    log: AvailabilityLog | None = hass.data.get(DATA_AVAILABILITY)
    if log is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "availability log not running")
        return
    connection.send_result(msg["id"], log.history(msg["device_id"], msg["range"]))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/battery_history",
        vol.Required("device_id"): str,
        vol.Optional("range", default="24h"): vol.In(list(BATTERY_RANGES)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_battery_history(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Batterie-Verlauf für das Fenster "Batterie" (seit 0.22.0)."""
    device = dr.async_get(hass).async_get(msg["device_id"])
    if device is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "device not found")
        return
    entity_id = battery_entity(hass, er.async_entries_for_device(er.async_get(hass), device.id))
    if entity_id is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "no battery level")
        return
    threshold = device_battery_threshold(hass, options_api.effective(hass), device)
    opts = options_api.effective(hass)
    charging = ChargeNotifier.rechargeable(opts, hass, device)
    connection.send_result(msg["id"], await async_battery_history(hass, entity_id, msg["range"], threshold, charging=charging))


def _magic(hass: HomeAssistant) -> MagicPush | None:
    return hass.data.get(DATA_MAGIC)


def _magic_error(connection: websocket_api.ActiveConnection, msg: dict[str, Any], err: vol.Invalid) -> None:
    connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err.msg if hasattr(err, "msg") else err))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/magic_get", vol.Required("device_id"): str})
@websocket_api.require_admin
@callback
def _ws_magic_get(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Magic Push eines Geräts: Meldungen, wählbare Entitäten, Empfänger (seit 2.6.0)."""
    push_rules = _magic(hass)
    if push_rules is None or dr.async_get(hass).async_get(msg["device_id"]) is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "device not found")
        return
    rules = push_rules.rules(msg["device_id"])
    default = options_api.effective(hass)[CONF_NOTIFY_SERVICE]
    new_target = options_api.effective(hass)[CONF_NOTIFY_SERVICE_MAGIC]
    connection.send_result(
        msg["id"],
        {
            "rules": [magic.rule_payload(hass, push_rules, r) for r in rules],
            "entities": (own := magic.entities_payload(hass, msg["device_id"])),
            # Freie Entitäten der Meldungen (nicht von diesem Gerät): ihre Angaben für Sätze und Texte
            "extra_entities": [
                magic.entity_descriptor(hass, eid)
                for eid in sorted({e for r in rules for e in magic.rule_entities(r)} - {e["entity_id"] for e in own})
                if hass.states.get(eid) is not None or er.async_get(hass).async_get(eid) is not None
            ],
            "targets": magic.targets_payload(hass, [r["target"] for r in rules if r.get("target")] + ([new_target] if new_target else [])),
            "default_target": default,
            # Standard-Empfänger neuer Meldungen (seit 2.244.0): leer = das globale Ziel (die Meldung folgt ihm weiter)
            "new_target": new_target,
            "limits": {"per_device": magic.MAX_PER_DEVICE, "name": magic.NAME_MAX, "text": magic.TEXT_MAX, "for": magic.FOR_MAX, "repeat": magic.REPEAT_MAX, "leaves": magic.MAX_LEAVES, "groups": magic.MAX_GROUPS},
            "variables": {"common": magic.VARIABLES_COMMON, **magic.VARIABLES},
        },
    )


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/magic_list"})
@websocket_api.require_admin
@callback
def _ws_magic_list(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Alle Meldungen aller Geräte (seit 2.10.0, Reiter "Magic Push" in den Einstellungen), mit Gerät und Entität."""
    push_rules = _magic(hass)
    if push_rules is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "integration not set up")
        return
    devices = dr.async_get(hass)
    entities: dict[str, dict[str, Any] | None] = {}
    out: list[dict[str, Any]] = []
    for rule in push_rules.rules():
        device = devices.async_get(rule["device_id"])
        if device is None:
            continue
        for entity_id in magic.rule_entities(rule):
            if entity_id not in entities:
                entities[entity_id] = (
                    magic.entity_descriptor(hass, entity_id)
                    if hass.states.get(entity_id) is not None or er.async_get(hass).async_get(entity_id) is not None
                    else None
                )
        found = entities.get(rule["entity_id"])
        payload = magic.rule_payload(hass, push_rules, rule)
        payload["device_name"] = device.name_by_user or device.name or ""
        brief = ("name", "domain", "device_class", "kind", "unit", "options")
        payload["entity"] = {k: found[k] for k in brief} if found else None
        # Alle Entitäten der Bedingungen (seit 2.15.0), damit die Übersicht den ganzen Satz bilden kann
        payload["leaf_entities"] = {eid: {k: d[k] for k in brief} for eid in magic.rule_entities(rule) if (d := entities.get(eid))}
        out.append(payload)
    connection.send_result(msg["id"], {"rules": out})


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/magic_entity_search", vol.Optional("query", default=""): vol.All(str, vol.Length(max=80))}
)
@websocket_api.require_admin
@callback
def _ws_magic_entity_search(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Freie Entität (seit 2.10.0): Suche in allen Entitäten von Home Assistant."""
    connection.send_result(msg["id"], {"entities": magic.search_entities(hass, msg["query"])})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/magic_save", vol.Required("rule"): dict})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_magic_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Meldung anlegen oder ändern (mit id)."""
    push_rules = _magic(hass)
    if push_rules is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "integration not set up")
        return
    try:
        rule = await push_rules.async_save_rule(msg["rule"])
    except vol.Invalid as err:
        _magic_error(connection, msg, err)
        return
    connection.send_result(msg["id"], {"rule": magic.rule_payload(hass, push_rules, rule)})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/magic_delete", vol.Required("rule_id"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_magic_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    push_rules = _magic(hass)
    if push_rules is None or not await push_rules.async_delete_rule(msg["rule_id"]):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "rule not found")
        return
    connection.send_result(msg["id"], {"deleted": msg["rule_id"]})


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/magic_enable", vol.Required("rule_id"): str, vol.Required("enabled"): bool}
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_magic_enable(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    push_rules = _magic(hass)
    rule = await push_rules.async_set_enabled(msg["rule_id"], msg["enabled"]) if push_rules is not None else None
    if rule is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "rule not found")
        return
    connection.send_result(msg["id"], {"rule": magic.rule_payload(hass, push_rules, rule)})  # type: ignore[arg-type]


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/magic_preview", vol.Required("rule"): dict, vol.Optional("which", default="main"): vol.In(("main", "recover"))}
)
@websocket_api.require_admin
@callback
def _ws_magic_preview(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Vorschau der Meldung mit dem jetzigen Wert (auch für einen noch unvollständigen Entwurf)."""
    push_rules = _magic(hass)
    if push_rules is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "integration not set up")
        return
    try:
        title, message = push_rules.preview_raw(msg["rule"], msg["which"])
        actions = push_rules.preview_actions(msg["rule"]) if msg["which"] == "main" and title else []
    except vol.Invalid as err:
        _magic_error(connection, msg, err)
        return
    connection.send_result(msg["id"], {"title": title, "message": message, "actions": actions})


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/magic_test", vol.Required("rule"): dict, vol.Optional("which", default="main"): vol.In(("main", "recover"))}
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_magic_test(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Test: eine echte Meldung mit dem jetzigen Wert an den gewählten Empfänger."""
    push_rules = _magic(hass)
    if push_rules is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "integration not set up")
        return
    try:
        sent = await push_rules.async_test(msg["rule"], msg["which"])
    except vol.Invalid as err:
        _magic_error(connection, msg, err)
        return
    connection.send_result(msg["id"], {"sent": sent})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/magic_history",
        vol.Required("entity_id"): vol.Any("", vol.All(str, vol.Match(magic._ENTITY_RE))),
        vol.Required("kind"): vol.In(magic.KINDS),
        vol.Optional("value"): vol.Any(None, str, int, float),
        vol.Optional("for_s", default=0): vol.All(int, vol.Range(min=0, max=magic.FOR_MAX)),
        vol.Optional("reset_value"): vol.Any(None, str, int, float),
        # Mehrere verknüpfte Bedingungen (seit 2.15.0): Baum statt der einen Bedingung
        vol.Optional("conditions"): vol.Any(None, dict),
        # Zurücksetzen erst nach Dauer (seit 2.17.0)
        vol.Optional("reset_for_s", default=0): vol.All(int, vol.Range(min=0, max=magic.FOR_MAX)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_magic_history(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Rückblick: wie oft wäre die Meldung in den letzten 24 Stunden gekommen?"""
    try:
        result = await async_magic_history(
            hass, msg["entity_id"], msg["kind"], msg.get("value"), msg["for_s"], reset_value=msg.get("reset_value"), conditions=msg.get("conditions"), reset_for_s=msg["reset_for_s"]
        )
    except vol.Invalid as err:
        _magic_error(connection, msg, err)
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/signal_listeners", vol.Required("device_id"): str})
@websocket_api.require_admin
@callback
def _ws_signal_listeners(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Wer das Bluetooth-Gerät gerade hört, für die Live-Zeile im Fenster "Empfang" (seit 2.109.0); das Panel fragt alle paar Sekunden."""
    device = dr.async_get(hass).async_get(msg["device_id"])
    if device is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "device not found")
        return
    connection.send_result(msg["id"], {"listeners": async_signal_listeners(hass, device)})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/signal_history",
        vol.Required("device_id"): str,
        vol.Optional("range", default="24h"): vol.In(list(SIGNAL_RANGES)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_signal_history(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Empfangsverlauf für das Fenster "Empfang" (seit 0.24.0)."""
    device = dr.async_get(hass).async_get(msg["device_id"])
    if device is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "device not found")
        return
    connection.send_result(msg["id"], await async_signal_history(hass, hass.data.get(DATA_SIGNAL), device, msg["range"]))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/version",
        vol.Optional("force", default=False): bool,
        vol.Optional("prerelease", default=False): bool,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_version(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """
    Installierte und neueste veröffentlichte Version (GitHub). Mit
    prerelease auch die neueste Vorabversion, sofern sie neuer ist als das
    stabile Release und die installierte Version.
    """
    installed = await update_check.async_installed_version(hass)
    release = await update_check.async_latest_release(hass, force=msg["force"])
    # Meldung unter "Reparaturen" gleich mitziehen (z. B. nach dem Update weg).
    await update_check.async_refresh_issue(hass, release)
    result: dict[str, Any] = {
        "installed": installed,
        **release,
        "prerelease": None,
        "prerelease_url": None,
        "installed_prerelease": await update_check.async_installed_prerelease(hass, installed, force=msg["force"]),
        "panel": update_check.panel_settings(hass),
    }
    if msg["prerelease"]:
        pre = await update_check.async_latest_prerelease(hass, force=msg["force"])
        candidate = pre.get("prerelease")
        if (
            candidate
            and update_check.compare_versions(candidate, release.get("latest")) > 0
            and update_check.compare_versions(candidate, installed) > 0
        ):
            result["prerelease"] = candidate
            result["prerelease_url"] = pre.get("prerelease_url")
        if pre.get("error") and not result.get("error"):
            result["error"] = pre["error"]
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/release_notes",
        # Kommt in den Pfad der Abfrage: nur Versionsnummern, keine freien Texte.
        vol.Optional("installed"): vol.Any(None, vol.All(str, vol.Match(update_check.VERSION_ARG))),
        vol.Required("latest"): vol.All(str, vol.Match(update_check.VERSION_ARG)),
        vol.Optional("language", default="en"): vol.In(("de", "en")),
        vol.Optional("force", default=False): bool,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_release_notes(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Release Notes der Versionen nach der installierten bis zur neuesten (Fenster im Panel, seit 2.3.0)."""
    result = await update_check.async_release_notes(
        hass, msg.get("installed"), msg["latest"], msg["language"], force=msg["force"]
    )
    connection.send_result(msg["id"], {k: v for k, v in result.items() if k != "checked_at"})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/set_panel",
        vol.Optional("prerelease"): bool,
        vol.Optional("auto_update"): bool,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_set_panel(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Gemeinsame Panel-Einstellungen der Instanz speichern (Vorabversionen, automatisch installieren)."""
    values = {k: msg[k] for k in ("prerelease", "auto_update") if k in msg}
    connection.send_result(msg["id"], await update_check.async_set_panel_settings(hass, values))


def _entry(hass: HomeAssistant) -> ConfigEntry | None:
    """Der einzige Eintrag (single_config_entry)."""
    return next(iter(hass.config_entries.async_entries(DOMAIN)), None)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/backup_export", vol.Required("sections"): [vol.In(backup.SECTIONS)]})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_backup_export(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Sicherung der gewählten Bereiche (seit 2.98.0); das Panel speichert sie als Datei."""
    file = await backup.async_export(hass, msg["sections"])
    activity.record(hass, "debug", "system", "backup_exported", "Device Panel", sections=", ".join(file["sections"]))
    connection.send_result(msg["id"], {"file": file})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/charges", vol.Required("device_id"): str})
@websocket_api.require_admin
@callback
def _ws_charges(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Die aufgezeichneten Ladungen eines Geräts (seit 2.204.0): Kurve, mit Akku-Kapazität auch Leistung, Durchschnitt und Spitze."""
    watcher = hass.data.get(DATA_CHARGE)
    wh = device_settings(hass).get("charge_wh", {}).get(msg["device_id"])
    connection.send_result(msg["id"], {"charges": watcher.charges_view(msg["device_id"], wh) if watcher is not None else [], "wh": wh})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/backup_import",
        vol.Required("data"): dict,
        vol.Optional("sections"): [vol.In(backup.SECTIONS)],
        # Vorschau ohne Schreiben (Standard); "replace" stellt den Zustand der Sicherung genau her (Rückgängig)
        vol.Optional("dry_run", default=True): bool,
        vol.Optional("replace", default=False): bool,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_backup_import(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Sicherung wiederherstellen oder nur die Vorschau davon (seit 2.98.0)."""
    try:
        report = await backup.async_import(hass, msg["data"], msg.get("sections"), dry_run=msg["dry_run"], replace=msg["replace"])
    except vol.Invalid as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err.msg))
        return
    if not msg["dry_run"]:
        totals = report["totals"]
        activity.record(hass, "info", "system", "backup_restored", "Device Panel", changed=totals["changed"], skipped=totals["skipped"])
    connection.send_result(msg["id"], report)


async def _updates_catalog(hass: HomeAssistant) -> list[dict[str, Any]]:
    """update-Entitäten für die Einstellungen und den Assistenten, mit dem Anzeigenamen ihrer Integration (Plattform)."""
    items = updates.catalog(hass)
    info = await async_integration_info(hass, {i["platform"] for i in items if i.get("platform")})
    for item in items:
        platform = item.get("platform")
        item["platform_name"] = info.get(platform, {}).get("name", platform) if platform else None
    return items


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/get_options"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_get_options(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """
    Einstellungen, dieselben Werte wie im Optionsdialog, dazu die
    Panel-Einstellungen, für die Ausschlüsse alle Integrationen und Typen
    mit der Zahl ihrer Geräte, die Bereiche der Zahlen und die Geräte mit
    eigener Einstellung (zum Zurücksetzen).
    """
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "integration not set up")
        return
    connection.send_result(
        msg["id"],
        {
            "values": options_api.current_values(entry),
            "panel": update_check.panel_settings(hass),
            "catalog": {**await async_catalog(hass), "updates": await _updates_catalog(hass)},
            "limits": options_api.limits(),
            "notify_targets": options_api.notify_targets(
                hass,
                options_api.current_values(entry)[CONF_NOTIFY_SERVICE],
                [options_api.current_values(entry)[key] for key in NOTIFY_TOPICS.values()],
            ),
            "overrides": await async_device_overrides(hass),
            # Standard-Prompt für den Profi-Modus (Anzeigen, Kopieren, Zurücksetzen).
            "ai_prompt_default": DEFAULT_PROMPT,
            # Emoji der Push-Meldungen: Standard und Höchstzahl der Zeichen (seit 2.2.0).
            "emoji_defaults": EMOJI_DEFAULTS,
            "emoji_max": EMOJI_MAX,
            # Bibliothek der Batterietypen (seit 2.264.0): Stand für den Schalter im Reiter "Batterie"
            "battery_library": library.info() if (library := battery_library.get(hass)) is not None else None,
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/battery_library_search",
        vol.Required("query"): vol.All(str, vol.Length(max=100)),
        vol.Optional("manufacturer"): vol.Any(None, vol.All(str, vol.Length(max=200))),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_battery_library_search(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """
    Öffentliche Bibliothek durchsuchen (seit 2.267.0, Geräte-Fenster › Einstellungen › Batterie): passt Hersteller oder Modell eines Geräts
    nicht, wählt man den Eintrag selbst; das Panel setzt dessen Typ als eigenen Wert. Ist noch nichts geladen (zum Beispiel weil Battery Notes
    installiert ist), lädt die Suche die Bibliothek einmal, solange der Schalter an ist.
    """
    library = battery_library.get(hass)
    if library is None:
        connection.send_result(msg["id"], {"enabled": False, "count": 0, "items": [], "total": 0, "error": None})
        return
    await library.async_ensure_loaded()
    items, total = library.search(msg["query"], msg.get("manufacturer")) if library.enabled() else ([], 0)
    connection.send_result(
        msg["id"], {"enabled": library.enabled(), "count": library.count, "items": items, "total": total, "error": library.error}
    )


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/set_options", vol.Required("values"): dict})
@websocket_api.require_admin
@callback
def _ws_set_options(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Speichert Einstellungen aus dem Panel in die Options des Eintrags."""
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "integration not set up")
        return
    try:
        changed = options_api.apply_values(hass, entry, msg["values"])
    except vol.Invalid as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    connection.send_result(msg["id"], {"changed": changed})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/set_device_type",
        vol.Required("device_id"): str,
        vol.Required("device_type"): vol.Any(None, vol.In(DEVICE_TYPES)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_set_device_type(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Typ eines Geräts von Hand setzen (None: wieder erkennen lassen)."""
    if dr.async_get(hass).async_get(msg["device_id"]) is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "device not found")
        return
    await async_set_type_override(hass, msg["device_id"], msg["device_type"])
    device = dr.async_get(hass).async_get(msg["device_id"])
    activity.record(hass, "debug", "system", "device_type_saved", (device.name_by_user or device.name or "") if device else "", msg["device_id"], value=str(msg["device_type"] or "automatisch"))
    connection.send_result(msg["id"], {"device_type": msg["device_type"]})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/set_device_connection",
        vol.Required("device_id"): str,
        # None: wieder erkennen lassen.
        vol.Required("connection"): vol.Any(None, vol.In(CONNECTION_MANUAL)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_set_device_connection(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Verbindungsart eines Geräts von Hand setzen (wenn die Erkennung danebenliegt)."""
    if dr.async_get(hass).async_get(msg["device_id"]) is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "device not found")
        return
    await async_set_connection_override(hass, msg["device_id"], msg["connection"])
    connection.send_result(msg["id"], {"connection": msg["connection"]})


def _offline_setting(value: Any) -> Any:
    """"Ausgefallen nach" des Geräts: "off" oder Minuten (True zählt nicht als Zahl)."""
    if not valid_offline_setting(value):
        raise vol.Invalid("off oder ganze Minuten von 1 bis 1440 erwartet")
    return value


def _notify_delay_setting(value: Any) -> Any:
    """"Erst melden nach" des Geräts (seit 2.91.0): ganze Minuten von 1 bis 1440 (True zählt nicht als Zahl)."""
    if not valid_notify_delay_setting(value):
        raise vol.Invalid("ganze Minuten von 1 bis 1440 erwartet")
    return value


def _pause_future(value: dict[str, Any]) -> dict[str, Any]:
    """Pause bis ein Datum (seit 2.214.0): das Ende muss in der Zukunft liegen."""
    if value["until"] <= time.time():
        raise vol.Invalid("Ende liegt nicht in der Zukunft")
    return value


def _silent_setting(value: Any) -> Any:
    """"Ausfall bei Stille" des Geräts (seit 2.252.0): 0 (aus für dieses Gerät) oder Minuten von 10 bis 525600."""
    if not valid_silent_setting(value):
        raise vol.Invalid("0 oder ganze Zahl von 10 bis 525600 erwartet")
    return value


def _flaky_setting(value: Any) -> Any:
    """"Instabil ab" des Geräts (seit 2.182.0): ganze Zahl von 2 bis 50 Unterbrüche in 24 Std."""
    if not valid_flaky_setting(value):
        raise vol.Invalid("ganze Zahl von 2 bis 50 erwartet")
    return value


def _signal_setting(value: Any) -> Any:
    """Empfang-Warnung: "off" oder ganze Zahl (kein bool) im Bereich für dBm oder LQI."""
    if not valid_signal_setting(value):
        raise vol.Invalid(
            f"signal: {SIGNAL_OFF!r} oder {SIGNAL_DBM_RANGE[0]}..{SIGNAL_DBM_RANGE[1]} dBm"
            f" bzw. {SIGNAL_LQI_RANGE[0]}..{SIGNAL_LQI_RANGE[1]} LQI"
        )
    return value


# Angaben von set_device_settings (ein Gerät) und set_devices_settings (viele auf einmal)
_DEVICE_SETTING_FIELDS = {
    # None = globaler Wert, "off" = Warnung aus, Zahl = eigene Schwelle.
    vol.Optional("battery"): vol.Any(None, BATTERY_OFF, vol.All(int, vol.Range(*INT_RANGES[CONF_BATTERY_LOW]))),
    # False = Ausfall- und Online-Meldungen für dieses Gerät aus.
    vol.Optional("notify"): bool,
    # Empfang-Warnung: None = Standard, "off" = aus, Zahl = schwach unter
    # (dBm negativ, LQI positiv).
    vol.Optional("signal"): vol.Any(None, _signal_setting),
    # "Ausgefallen nach": None = Integration bzw. global, "off" = nicht
    # überwachen, Zahl = Minuten.
    vol.Optional("offline"): vol.Any(None, _offline_setting),
    # "Erst melden nach" (seit 2.91.0): None = Integration bzw. global, Zahl = Minuten.
    vol.Optional("notify_delay"): vol.Any(None, _notify_delay_setting),
    # "Instabil ab" (seit 2.182.0): None = Label, Integration bzw. global, Zahl = Unterbrüche in 24 Std.
    vol.Optional("flaky"): vol.Any(None, _flaky_setting),
    # "Ausfall bei Stille" des Geräts (seit 2.252.0): None = Label, Integration bzw. global
    vol.Optional("silent"): vol.Any(None, _silent_setting),
    # "Verbindungssensor zählt" des Geräts (seit 2.184.0): None = Label, Integration bzw. global, sonst ein oder aus.
    vol.Optional("liveness_conn"): vol.Any(None, bool),
    # Lademeldung (seit 1.30.0): None = Integration, True/False = am Gerät.
    vol.Optional("charge"): vol.Any(None, bool),
    # Eigenes "Voll ab" und eigener Anstieg der Lademeldung (seit 1.35.0): None = global.
    vol.Optional("charge_full"): vol.Any(None, vol.All(int, vol.Range(*INT_RANGES[CONF_CHARGE_FULL]))),
    vol.Optional("charge_rise"): vol.Any(None, vol.All(int, vol.Range(*INT_RANGES[CONF_CHARGE_RISE]))),
    # "Ladung beendet nach" und Push bei beendeter Ladung (seit 1.41.0): None = Integration bzw. global.
    vol.Optional("charge_stall"): vol.Any(None, vol.All(int, vol.Range(*INT_RANGES[CONF_CHARGE_STALL]))),
    vol.Optional("charge_stop"): vol.Any(None, bool),
    # Live-Aktivität beim Laden (seit 2.19.0): None = Integration bzw. global.
    vol.Optional("charge_live"): vol.Any(None, bool),
    # Akku-Kapazität in Wh (seit 2.203.0): None = nicht angegeben; nur am Gerät.
    vol.Optional("charge_wh"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=CHARGE_WH_MIN, max=CHARGE_WH_MAX))),
    # Ladungen aufzeichnen (seit 2.207.0): None = automatisch (ladefähige Geräte), True = ein, False = aus; nur am Gerät.
    vol.Optional("charge_rec"): vol.Any(None, bool),
    # Eigener Batterietyp (seit 2.263.0): None oder leer = keiner (dann gilt Battery Notes); nur am Gerät.
    vol.Optional("battery_type"): vol.Any(None, vol.All(str, vol.Length(max=BATTERY_TYPE_MAX), vol.Match(r"^[^\x00-\x1f\x7f]*$"))),
    # Pause der Überwachung (seit 2.214.0): None = keine, "date" mit Zeit (Sekunden, in der Zukunft) oder "online" (bis das Gerät wieder erreichbar ist); nur am Gerät.
    vol.Optional("monitor_pause"): vol.Any(
        None,
        vol.All({vol.Required("mode"): "date", vol.Required("until"): vol.All(vol.Coerce(float), vol.Range(min=1, max=4_102_444_800))}, _pause_future),
        {vol.Required("mode"): "online"},
    ),
    # Entitäten, die am Gerät nicht als Lebenszeichen zählen (seit 2.165.0): None oder leer = alle zählen.
    vol.Optional("liveness_exclude"): vol.Any(None, vol.All([str], vol.Length(max=500))),
}
_DEVICE_SETTING_KEYS = tuple(str(key.schema) for key in _DEVICE_SETTING_FIELDS)


async def _save_device_settings(hass: HomeAssistant, device_id: str, changes: dict[str, Any], save: bool = True) -> None:
    """Geprüfte Einstellungen eines Geräts speichern, mit Eintrag im Protokoll."""
    # Pause der Überwachung (seit 2.214.0): mit Eintrag im Protokoll
    if "monitor_pause" in changes:
        await async_set_pause(hass, device_id, changes.pop("monitor_pause"))
    if changes:
        await async_set_device_settings(hass, device_id, save=save, **changes)
    device = dr.async_get(hass).async_get(device_id)
    activity.record(hass, "debug", "system", "device_settings_saved", (device.name_by_user or device.name or "") if device else "", device_id, keys=", ".join(sorted(changes)))


async def _after_device_settings(hass: HomeAssistant, keys: set[str]) -> None:
    """Batterie-Warnung und Lademeldung sofort nachführen (Push, anhaltende Benachrichtigung): beide gehen über alle Geräte."""
    if "battery" in keys and (watch := hass.data.get(DATA_BATTERY)) is not None:
        await watch.async_check()
    if keys & {"charge", "charge_live"} and (charge := hass.data.get(DATA_CHARGE)) is not None:
        await charge.async_rebuild()
        charge.live_check()


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/set_device_settings", vol.Required("device_id"): str, **_DEVICE_SETTING_FIELDS})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_set_device_settings(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Einstellungen eines Geräts (Popup), gelten sofort."""
    if dr.async_get(hass).async_get(msg["device_id"]) is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "device not found")
        return
    changes = {k: msg[k] for k in _DEVICE_SETTING_KEYS if k in msg}
    # "Erst melden nach" des Geräts nie kürzer als sein "Ausgefallen nach" (seit 2.91.0, wie global und pro Integration): Fehler, nichts gespeichert
    if error := await async_notify_delay_error(hass, msg["device_id"], changes):
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, error)
        return
    await _save_device_settings(hass, msg["device_id"], changes)
    await _after_device_settings(hass, set(changes))
    connection.send_result(msg["id"], changes)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/set_devices_settings",
        vol.Required("items"): vol.All([vol.Schema({vol.Required("device_id"): str, **_DEVICE_SETTING_FIELDS})], vol.Length(max=500)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_set_devices_settings(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Einstellungen vieler Geräte auf einmal (Einrichtungsassistent, seit 2.268.0): zuerst alles prüfen, dann einmal schreiben und einmal nachführen."""
    registry = dr.async_get(hass)
    # Ein inzwischen entferntes Gerät hält die übrigen nicht auf
    items = [(i["device_id"], {k: i[k] for k in _DEVICE_SETTING_KEYS if k in i}) for i in msg["items"] if registry.async_get(i["device_id"]) is not None]
    for device_id, changes in items:
        if error := await async_notify_delay_error(hass, device_id, changes):
            connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, error)
            return
    keys: set[str] = set()
    for device_id, changes in items:
        keys |= set(changes)
        await _save_device_settings(hass, device_id, changes, save=False)
    await _async_save_devices(hass)
    await _after_device_settings(hass, keys)
    connection.send_result(msg["id"], {"saved": len(items)})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/ai_assess",
        vol.Required("device_id"): str,
        # Sprache der Antwort: die des Panels.
        vol.Optional("language", default="en"): vol.In(("de", "en")),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_ai_assess(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """KI-Einschätzung eines Geräts (Popup), nur mit eingeschalteter Option und nur auf Knopfdruck."""
    try:
        result = await async_assess(hass, msg["device_id"], msg["language"], hass.data.get(DATA_AVAILABILITY))
    except AiError as err:
        connection.send_error(msg["id"], err.code, str(err))
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/ai_ask",
        vol.Required("device_id"): str,
        vol.Required("question"): vol.All(str, vol.Length(min=1, max=ASK_QUESTION_MAX)),
        vol.Optional("language", default="en"): vol.In(("de", "en")),
        # bisherige Rückfragen dieser Einschätzung (aus dem Panel); mehr als ASK_MAX gibt es nicht
        vol.Optional("history", default=[]): vol.All(
            [{vol.Required("q"): vol.All(str, vol.Length(max=ASK_QUESTION_MAX)), vol.Required("a"): vol.All(str, vol.Length(max=ASK_ANSWER_MAX))}],
            vol.Length(max=ASK_MAX),
        ),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_ai_ask(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Rückfrage zur KI-Einschätzung eines Geräts (Pop-up): nur mit eingeschalteter Option und nur auf Knopfdruck, höchstens drei je Einschätzung."""
    try:
        result = await async_ask(hass, msg["device_id"], msg["question"], msg["language"], msg["history"], hass.data.get(DATA_AVAILABILITY))
    except AiError as err:
        connection.send_error(msg["id"], err.code, str(err))
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/ai_last", vol.Required("device_id"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_ai_last(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Die gemerkte letzte KI-Einschätzung eines Geräts (Pop-up beim Öffnen); None, wenn es keine gibt. Fragt die KI nicht."""
    connection.send_result(msg["id"], await async_last(hass, msg["device_id"]))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/ai_clear", vol.Required("device_id"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_ai_clear(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Die gemerkte KI-Einschätzung eines Geräts entfernen (Knopf "Entfernen" im Pop-up, seit 2.86.0); True, wenn eine da war."""
    connection.send_result(msg["id"], await async_clear(hass, msg["device_id"]))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/ai_prompt_preview",
        vol.Required("device_id"): str,
        vol.Optional("language", default="en"): vol.In(("de", "en")),
        # Entwurf aus dem Fenster "Prompt bearbeiten"; leer = gespeicherter Prompt.
        vol.Optional("prompt", default=""): vol.All(str, vol.Length(max=AI_PROMPT_MAX)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_ai_prompt_preview(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Vorschau des Prompts mit den Fakten eines Geräts (Profi-Modus); schickt nichts an die KI."""
    try:
        result = await async_preview(hass, msg["device_id"], msg["language"], msg["prompt"], hass.data.get(DATA_AVAILABILITY))
    except AiError as err:
        connection.send_error(msg["id"], err.code, str(err))
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/hide_device",
        vol.Required("device_id"): str,
        vol.Required("hidden"): bool,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_hide_device(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """
    Gerät aus- oder einblenden (Popup, "Rückgängig"); gilt für alle Benutzer
    und beendet die Überwachung. Einblenden geht auch für gelöschte Geräte.
    """
    if msg["hidden"] and dr.async_get(hass).async_get(msg["device_id"]) is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "device not found")
        return
    changed = await async_set_device_hidden(hass, msg["device_id"], msg["hidden"])
    connection.send_result(msg["id"], {"hidden": msg["hidden"], "changed": changed})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/rename_device",
        vol.Required("device_id"): str,
        # Leer = zurück auf den Namen der Integration.
        vol.Required("name"): vol.All(str, vol.Length(max=255)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_rename_device(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """
    Gerät in Home Assistant umbenennen (Popup, nur auf Knopfdruck): setzt
    name_by_user im Geräte-Register, also wie die Geräteseite von HA. Der Name der
    Integration bleibt erhalten, ein leerer Name stellt ihn wieder her. Entitäts-IDs
    ändern sich nicht.
    """
    registry = dr.async_get(hass)
    if registry.async_get(msg["device_id"]) is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "device not found")
        return
    name = msg["name"].strip() or None
    device = registry.async_update_device(msg["device_id"], name_by_user=name)
    connection.send_result(
        msg["id"],
        {"name": (device.name_by_user or device.name) if device else name, "name_custom": device.name_by_user if device else name},
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/reset_device_settings",
        # Geräte, deren Batterie-Warnung bzw. Meldungen auf den globalen Wert
        # zurückgehen (Einstellungen, beim Speichern).
        vol.Optional("battery", default=[]): [str],
        vol.Optional("notify", default=[]): [str],
        # Verbindungsart von Hand: zurück auf Integration bzw. Erkennung.
        vol.Optional("connection", default=[]): [str],
        # Empfang-Warnung: zurück auf den Standard.
        vol.Optional("signal", default=[]): [str],
        # "Ausgefallen nach" des Geräts: zurück auf Integration bzw. global.
        vol.Optional("offline", default=[]): [str],
        # "Erst melden nach" des Geräts (seit 2.91.0): zurück auf Integration bzw. global.
        vol.Optional("notify_delay", default=[]): [str],
        # "Instabil ab" des Geräts (seit 2.182.0): zurück auf Label, Integration bzw. global.
        vol.Optional("flaky", default=[]): [str],
        # "Verbindungssensor zählt" des Geräts (seit 2.184.0): zurück auf Label, Integration bzw. global.
        vol.Optional("liveness_conn", default=[]): [str],
        # "Ausfall bei Stille" des Geräts (seit 2.252.0): zurück auf Label, Integration bzw. global.
        vol.Optional("silent", default=[]): [str],
        # Lademeldung des Geräts: alle eigenen Werte zurück auf Integration bzw. global.
        vol.Optional("charge", default=[]): [str],
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_reset_device_settings(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Einstellungen pro Gerät zurücksetzen, gibt die Zahl der Geräte zurück."""
    done = await async_reset_device_settings(hass, msg["battery"], msg["notify"], msg["connection"], msg["signal"], msg["offline"], msg["charge"], msg["notify_delay"], msg["flaky"], msg["liveness_conn"], msg["silent"])
    # Batterie-Warnung sofort nachführen (Push, anhaltende Benachrichtigung).
    if done["battery"] and (watch := hass.data.get(DATA_BATTERY)) is not None:
        await watch.async_check()
    connection.send_result(msg["id"], done)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/set_log", vol.Required("debug"): bool})
@websocket_api.require_admin
@callback
def _ws_set_log(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Debug-Einträge aufzeichnen oder nicht (an: 48 Stunden, auch über Neustarts von HA)."""
    activity.set_debug(hass, msg["debug"])
    connection.send_result(msg["id"], activity.snapshot(hass))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/fetch_favicon", vol.Required("url"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_fetch_favicon(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Favicon einer Seite für eine eigene App im Launcher holen (seit 2.33.0): Data-URI oder Fehlercode (siehe favicon.py)."""
    try:
        icon = await async_fetch_favicon(hass, msg["url"])
    except FaviconError as err:
        connection.send_error(msg["id"], err.code, err.code)
        return
    connection.send_result(msg["id"], {"icon": icon})


_ACTION_TARGET = vol.All(str, vol.Match(r"^([a-z0-9_]+\.[a-z0-9_]+|[a-z0-9_]+(/[a-z0-9_]+)+)$"), vol.Length(max=80))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/log_launcher_action",
        vol.Required("name"): vol.All(str, vol.Length(max=80)),
        vol.Required("target"): _ACTION_TARGET,
        vol.Required("ok"): bool,
        vol.Optional("error", default=""): vol.All(str, vol.Length(max=300)),
    }
)
@websocket_api.require_admin
@callback
def _ws_log_launcher_action(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Ergebnis einer Aktion im App-Launcher ins Log des Panels schreiben (seit 2.115.0): ausgeführt oder fehlgeschlagen mit Grund."""
    if msg["ok"]:
        activity.record(hass, "info", "launcher", "launcher_run_ok", msg["name"], None, target=msg["target"])
    else:
        activity.record(hass, "warning", "launcher", "launcher_run_failed", msg["name"], None, target=msg["target"], error=msg["error"] or "?")
    connection.send_result(msg["id"])


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/clear_log"})
@websocket_api.require_admin
@callback
def _ws_clear_log(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    activity.clear(hass)
    connection.send_result(msg["id"], activity.snapshot(hass))


@callback
def _async_register_websocket_commands(hass: HomeAssistant) -> None:
    if hass.data.get(DATA_WS_REGISTERED):
        return
    hass.data[DATA_WS_REGISTERED] = True
    websocket_api.async_register_command(hass, _ws_list_devices)
    websocket_api.async_register_command(hass, _ws_battery_library_search)
    websocket_api.async_register_command(hass, _ws_quick_state)
    websocket_api.async_register_command(hass, _ws_ai_assess)
    websocket_api.async_register_command(hass, _ws_ai_ask)
    websocket_api.async_register_command(hass, _ws_ai_last)
    websocket_api.async_register_command(hass, _ws_ai_clear)
    websocket_api.async_register_command(hass, _ws_ai_prompt_preview)
    websocket_api.async_register_command(hass, _ws_device)
    websocket_api.async_register_command(hass, _ws_update_install)
    websocket_api.async_register_command(hass, _ws_update_status)
    websocket_api.async_register_command(hass, _ws_updates_list)
    websocket_api.async_register_command(hass, _ws_updates_start)
    websocket_api.async_register_command(hass, _ws_availability)
    websocket_api.async_register_command(hass, _ws_battery_history)
    websocket_api.async_register_command(hass, _ws_fetch_favicon)
    websocket_api.async_register_command(hass, _ws_version)
    websocket_api.async_register_command(hass, _ws_release_notes)
    websocket_api.async_register_command(hass, _ws_set_panel)
    for command in (_ws_magic_get, _ws_magic_list, _ws_magic_entity_search, _ws_magic_save, _ws_magic_delete, _ws_magic_enable, _ws_magic_preview, _ws_magic_test, _ws_magic_history):
        websocket_api.async_register_command(hass, command)
    for command in (*ROUTINE_COMMANDS, *PROTOCOL_COMMANDS, *STORAGE_COMMANDS, *STATUS_COMMANDS, *SYSTEM_COMMANDS, *WIZARD_COMMANDS, *HEALTHCHECK_COMMANDS, *RECIPIENT_GROUP_COMMANDS):
        websocket_api.async_register_command(hass, command)
    websocket_api.async_register_command(hass, _ws_get_options)
    websocket_api.async_register_command(hass, _ws_charges)
    websocket_api.async_register_command(hass, _ws_backup_export)
    websocket_api.async_register_command(hass, _ws_backup_import)
    websocket_api.async_register_command(hass, _ws_set_options)
    websocket_api.async_register_command(hass, _ws_set_device_type)
    websocket_api.async_register_command(hass, _ws_set_device_connection)
    websocket_api.async_register_command(hass, _ws_set_device_settings)
    websocket_api.async_register_command(hass, _ws_set_devices_settings)
    websocket_api.async_register_command(hass, _ws_reset_device_settings)
    websocket_api.async_register_command(hass, _ws_hide_device)
    websocket_api.async_register_command(hass, _ws_rename_device)
    websocket_api.async_register_command(hass, _ws_signal_history)
    websocket_api.async_register_command(hass, _ws_signal_listeners)
    websocket_api.async_register_command(hass, _ws_set_log)
    websocket_api.async_register_command(hass, _ws_clear_log)
    websocket_api.async_register_command(hass, _ws_log_launcher_action)
