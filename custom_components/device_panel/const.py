"""Konstanten der Integration "Device Panel"."""

from __future__ import annotations

DOMAIN = "device_panel"

# Panel: eigenes Panel ab Home Assistant 2026.9, davor ein eingebautes iframe-Panel (siehe docs/LEARNINGS.md).
PANEL_URL_PATH = "device-panel"
PANEL_TITLE = "Device Panel"
PANEL_ICON = "mdi:home-analytics"
PANEL_DIR = "panel"
PANEL_HTML_FILE = "panel.html"
STATIC_URL_PATH = f"/{DOMAIN}"
PANEL_STATIC_URL_PATH = f"{STATIC_URL_PATH}/panel"
# Cache-Buster: bei jeder Änderung unter panel/ von Hand erhöhen.
PANEL_VERSION = "599"
PANEL_PAGE_URL = f"{PANEL_STATIC_URL_PATH}/{PANEL_HTML_FILE}?v={PANEL_VERSION}"
# Einstieg des eigenen Panels (seit 2.259.0, Home Assistant ab 2026.9)
PANEL_ENTRY_FILE = "entry.js"
PANEL_MODULE_URL = f"{PANEL_STATIC_URL_PATH}/{PANEL_ENTRY_FILE}?v={PANEL_VERSION}"
PANEL_ELEMENT = "device-panel"
# Dashboard-Karten (seit 2.216.0): ES-Modul im Ordner des Panels; ?v= ist der Cache-Buster
CARD_URL = f"{PANEL_STATIC_URL_PATH}/card.js?v={PANEL_VERSION}"
DATA_CARDS = f"{DOMAIN}_cards"

# Mitgeliefertes Bild für Push-Meldungen (Companion-App, "icon_url"), wie in
# unifi_dynamic. Der Ordner push/ wird beim Setup als statischer Pfad
# registriert und ist damit ohne Anmeldung abrufbar, wie /local/. Nur so kann
# die Companion-App das Bild laden. Nichts zu konfigurieren. brand/ ist der
# Ordner, in dem eine Integration ihr Icon mitbringt (push_icon.py).
BRAND_DIR = "brand"
# Eigenes Bild mit Rand: iOS schneidet das Bild einer Push-Meldung in ein
# abgerundetes Quadrat, das knapp zugeschnittene Brand-Icon verlor die Ecken.
PUSH_DIR = "push"
PUSH_IMAGE_FILE = "icon.png"
PUSH_STATIC_URL_PATH = f"{STATIC_URL_PATH}/{PUSH_DIR}"
PUSH_IMAGE_URL = f"{PUSH_STATIC_URL_PATH}/{PUSH_IMAGE_FILE}"
# Icons der Integrationen als Bild der Meldung (push_icon.py). Der Ordner
# liegt unter .storage, weil er zur Laufzeit beschrieben wird; er wird
# ohne Zwischenspeicher-Kopfzeilen ausgeliefert, damit ein ausgetauschtes Icon
# ankommt.
PUSH_ICON_DIR = "device_panel_icons"
PUSH_ICON_URL_PATH = f"{STATIC_URL_PATH}/icons"
BRANDS_CDN_URL = "https://brands.home-assistant.io"

# Emoji vor dem Titel einer Push-Meldung (seit 2.2.0), je Meldung einstellbar.
# Gespeichert wird nur, was vom Standard abweicht: None (Standard), "" (ohne
# Emoji) oder höchstens EMOJI_MAX Zeichen. Die anhaltenden Benachrichtigungen
# in Home Assistant behalten ihr Emoji.
EMOJI_MAX = 3
EMOJI_DEFAULTS: dict[str, str] = {
    "outage": "🔴",
    "group": "🚨",
    "online": "🟢",
    "battery": "🪫",
    "charge": "🔋",
    "charge_stop": "🔌",
    "new": "✨",
    "updates": "⬆️",
}
EMOJI_KEYS: dict[str, str] = {kind: f"emoji_{kind}" for kind in EMOJI_DEFAULTS}

DATA_PANEL_REGISTERED = f"{DOMAIN}_panel_registered"
# URL des Push-Bilds oder None, wenn es nicht bereitgestellt werden konnte.
DATA_PUSH_IMAGE = f"{DOMAIN}_push_image"
# Ordner, Sperre und Merkliste der Integrations-Icons oder None, wenn der
# statische Pfad nicht bereitgestellt werden konnte (push_icon.py).
DATA_PUSH_ICONS = f"{DOMAIN}_push_icons"
DATA_WS_REGISTERED = f"{DOMAIN}_ws_registered"
# Zeitpunkt, an dem die Integration beim Start von HA geladen wurde.
DATA_STARTED_AT = f"{DOMAIN}_started_at"
# Protokoll der Integration (activity.py, seit 1.38.0; seit 2.47.0 auch gespeichert).
DATA_ACTIVITY = f"{DOMAIN}_activity"

# Ausfall-Erkennung (Optionen, docs/CONCEPT.md, "Überwachung einstellen"):
# ausgefallen erst nach 2 Min. ohne Lebenszeichen; instabil ab 3 Unterbrüchen
# in 24 Std. bei einem Gerät, das gerade online ist; Anlaufphase von 5 Min.
# nach dem Start. Zeiten in Minuten, Bereiche (min, max) gelten für Panel und
# Optionsdialog.
CONF_OFFLINE_AFTER = "offline_after"
DEFAULT_OFFLINE_AFTER = 2
CONF_FLAKY_OUTAGES = "flaky_outages"
DEFAULT_FLAKY_OUTAGES = 3
CONF_STARTUP_GRACE = "startup_grace"
DEFAULT_STARTUP_GRACE = 5
# Batterie (Optionen): gilt bis "Schwach ab" (Prozent) als schwach; Meldung
# wahlweise als Push, als anhaltende Benachrichtigung in HA, beides oder
# keines (Standard: keines, damit ein Update nicht ungefragt meldet).
CONF_BATTERY_LOW = "battery_low"
DEFAULT_BATTERY_LOW = 15
CONF_BATTERY_PUSH = "battery_push"
CONF_BATTERY_PERSISTENT = "battery_persistent"
# Batterietyp aus der offenen Bibliothek von Battery Notes laden (seit 2.264.0, Standard an; nur ohne installiertes Battery Notes)
CONF_BATTERY_LIBRARY = "battery_library"
# Eigene Schwelle pro Integration {Domain: Prozent}, gleicher Bereich wie
# "Schwach ab"; ohne Eintrag gilt der globale Wert. Massgebend ist
# die primäre Integration des Geräts.
CONF_BATTERY_LOW_INTEGRATIONS = "battery_low_integrations"
# Eigenes "Ausgefallen nach" pro Integration {Domain: Minuten oder "off"};
# ohne Eintrag gilt der globale Wert. "off" = Geräte der Integration bleiben
# sichtbar, werden aber nicht überwacht (keine Ausfälle, Statistik, Meldungen).
# Der Bereich ist weiter als beim globalen Wert: Geräte, die nur einmal am
# Tag melden, brauchen Stunden.
CONF_OFFLINE_INTEGRATIONS = "offline_after_integrations"
OFFLINE_INTEGRATION_RANGE = (1, 1440)
# "Erst melden nach" pro Integration (seit 2.91.0): {Domain: Minuten}, gleicher Bereich wie "Ausgefallen nach" der Integration; ohne Eintrag
# gilt der globale Wert. Ein Gerät kann es zusätzlich selbst setzen (Geräteeinstellung "notify_delay").
CONF_NOTIFY_DELAY_INTEGRATIONS = "notify_delay_integrations"
# "Instabil ab" (CONF_FLAKY_OUTAGES) pro Integration und pro Label (seit 2.182.0): {Domain oder "label:<ID>": Zahl der Unterbrüche in 24 Std.}; ohne Eintrag
# gilt der globale Wert. Ein Gerät kann es zusätzlich selbst setzen (Geräteeinstellung "flaky"). Wirksam: Gerät > Label > Integration > global.
CONF_FLAKY_INTEGRATIONS = "flaky_outages_integrations"
# "Verbindungssensor zählt" (seit 2.184.0): ob ein Verbindungssensor (binary_sensor, Geräteklasse connectivity, zum Beispiel "Cloud" bei Shelly) allein
# über den Ausfall eines Geräts entscheidet (Standard, wie bisher) oder nicht zählt; dann gelten die übrigen Entitäten. Global (CONF_LIVENESS_CONN), pro
# Integration und Label {Domain oder "label:<ID>": bool} und pro Gerät (Geräteeinstellung "liveness_conn"). Wirksam: Gerät > Label > Integration > global.
CONF_LIVENESS_CONN = "liveness_connectivity"
# "Ausfall bei Stille" (seit 2.252.0, Issue #9): ein Gerät gilt als ausgefallen, wenn keine seiner Lebenszeichen-Entitäten länger als so viele Minuten
# etwas gemeldet hat (auch wenn nichts "nicht verfügbar" ist). 0 = aus (Standard). Global (CONF_SILENT_AFTER), pro Integration und Label
# {Domain oder "label:<ID>": Minuten oder 0 für aus} und pro Gerät (Geräteeinstellung "silent"). Wirksam: Gerät > Label > Integration > global;
# bei mehreren Labels gewinnt ein Aus, sonst die längere Zeit. Die letzte Meldung je Entität führt silence.py (über Neustarts hinweg).
CONF_SILENT_AFTER = "silent_after"
CONF_SILENT_INTEGRATIONS = "silent_after_integrations"
SILENT_OFF = 0
# 10 Minuten bis 12 Monate (ein Monat = 30 Tage)
SILENT_RANGE = (10, 525600)
DATA_SILENCE = f"{DOMAIN}_silence"
# Aufzeichnung der Netzwerk-Spitzen je Stunde (seit 2.253.0, net_peak.py)
DATA_NET_PEAKS = f"{DOMAIN}_net_peaks"
CONF_LIVENESS_CONN_INTEGRATIONS = "liveness_connectivity_integrations"
MONITOR_OFF = "off"
# "Ohne Online-Status" (seit 2.156.0): das Gerät bleibt überwacht (Batterie, Laden, Empfang), aber ohne Ausfälle, Ausfall-Statistik und Ausfall-Meldungen;
# steht in denselben Zuordnungen und Einstellungen wie "off" und ist strenger als jede Zeit, aber weniger streng als "off"
MONITOR_NOSTATUS = "nostatus"
# Push erst nach so vielen Minuten Ausfall; kurze Aussetzer lösen dann weder
# Ausfall- noch Online-Meldung aus. Seit 0.34.0 (Wunsch des Nutzers) nie
# kürzer als das globale "Ausgefallen nach": vorher gilt ein Gerät nicht als
# ausgefallen, ein kürzerer Wert wirkte nicht und führte in die Irre. Früher
# gespeicherte kürzere Werte (auch 0 = "sobald ausgefallen") gelten als
# "Ausgefallen nach" (options_api.values_from); neu Speichern lehnt sie ab.
CONF_NOTIFY_DELAY = "notify_delay"
# Ab so vielen Geräten derselben Integration eine gemeinsame Meldung (seit 2.94.0; vorher fest 3, ohne Bezug zur Integration)
CONF_NOTIFY_GROUP_MIN = "notify_group_min"
DEFAULT_NOTIFY_GROUP_MIN = 3
DEFAULT_NOTIFY_DELAY = DEFAULT_OFFLINE_AFTER
# Push bei neuen Geräten (seit 1.24.0): ein neues Gerät im Geräte-Register meldet
# das Panel nach dem Sammelfenster (Minuten, CONF_NEW_WINDOW) in einer Meldung mit
# allen, die inzwischen dazukamen; erst Geräte, die nach dem Einschalten entstehen.
CONF_NOTIFY_NEW = "notify_new"
CONF_NEW_WINDOW = "new_window"
DEFAULT_NEW_WINDOW = 5
# Inhalt der Meldung (der Name steht im Titel), in dieser Reihenfolge.
CONF_NEW_FIELDS = "new_fields"
NEW_FIELDS = ("area", "integration", "connection", "model")
DEFAULT_NEW_FIELDS = ("area", "integration")
# Integrationen, deren neue Geräte nicht gemeldet werden (Override pro Integration).
CONF_NEW_EXCLUDE = "new_exclude_integrations"
# Anhaltende Benachrichtigung in HA mit den zuletzt gefundenen Geräten.
CONF_NEW_PERSISTENT = "new_persistent"
NEW_RECENT_MAX = 10
DATA_NEW = f"{DOMAIN}_new"
PERSISTENT_NEW_ID = f"{DOMAIN}_new"
# Update-Erinnerung (seit 1.29.0, Reiter "Updates" in "Überwachung und Meldungen"): ersetzt
# die Automationen mit Zähler und Hilfsentität. Hört auf die update-Entitäten von HA und
# meldet neue Updates sofort (nach dem Sammelfenster), täglich oder wöchentlich (Montag).
CONF_NOTIFY_UPDATES = "notify_updates"
CONF_UPDATES_MODE = "updates_mode"
UPDATES_INSTANT = "instant"
UPDATES_DAILY = "daily"
UPDATES_WEEKLY = "weekly"
UPDATES_MODES = (UPDATES_INSTANT, UPDATES_DAILY, UPDATES_WEEKLY)
CONF_UPDATES_TIME = "updates_time"
DEFAULT_UPDATES_TIME = "09:00"
CONF_UPDATES_WINDOW = "updates_window"
DEFAULT_UPDATES_WINDOW = 5
# Welche Arten gemeldet werden: Home Assistant (Core, OS, Supervisor), Add-ons, HACS, Geräte-Firmware.
CONF_UPDATES_KINDS = "updates_kinds"
# Plattform der Update-Entitäten des Marketplace: bis Home Assistant 2026.11 "hacs", danach der eingebaute "marketplace" (seit 2.194.0 gelten beide).
# Der Schlüssel "hacs" der Update-Arten bleibt, weil er in gespeicherten Einstellungen steht.
MARKET_PLATFORMS = ("hacs", "marketplace")
UPDATE_KINDS = ("core", "addons", "hacs", "devices")
DEFAULT_UPDATES_KINDS = ("core", "addons", "hacs", "devices")
# Ausnahmen pro Eintrag (seit 1.31.0): ein Eintrag folgt seiner Art, bis er hier steht.
# Aus: Entität gemeldet wird nie; An: wird gemeldet, auch wenn die Art aus ist.
CONF_UPDATES_EXCLUDE = "updates_exclude"
CONF_UPDATES_INCLUDE = "updates_include"
# Ausnahmen pro Integration (seit 2.139.0, die "Plattform" der update-Entität: zum Beispiel "hue", "hacs", "hassio"): Aus meldet keines ihrer
# Updates, An meldet alle, auch wenn die Art aus ist. Vorrang: Eintrag, dann Integration, dann Art.
CONF_UPDATES_INTEGRATIONS_OFF = "updates_integrations_off"
CONF_UPDATES_INTEGRATIONS_ON = "updates_integrations_on"
# Offen gebliebenes Update erneut melden: nie, nach 3 oder nach 7 Tagen.
CONF_UPDATES_REPEAT = "updates_repeat"
UPDATES_REPEATS = {"never": 0, "3d": 3 * 86400, "7d": 7 * 86400}
DATA_UPDATES = f"{DOMAIN}_updates"
# Lademeldung (seit 1.30.0, Abschnitt "Laden" im Reiter "Batterie"): Push, sobald ein Gerät
# voll geladen ist. Aus; einschalten pro Integration (CONF_CHARGE_INTEGRATIONS) oder pro Gerät
# (Popup, Gerät geht vor). Erkannt am Anstieg des Batteriestands um CONF_CHARGE_RISE Punkte über
# den tiefsten Stand; "voll" ab CONF_CHARGE_FULL Prozent. Ersatzregel für Geräte, die selten
# melden: Wechsel von unter CHARGE_JUMP_FROM Prozent auf "voll".
CONF_NOTIFY_CHARGE = "notify_charge"
CONF_CHARGE_FULL = "charge_full"
DEFAULT_CHARGE_FULL = 100
CONF_CHARGE_RISE = "charge_rise"
# Ladung beendet (seit 1.40.0): ohne Ladeanzeige am Gerät gilt die Ladung als beendet, wenn der Stand
# CONF_CHARGE_STALL Minuten unverändert bleibt; Push dazu nur mit CONF_NOTIFY_CHARGE_STOP (standardmässig aus).
CONF_CHARGE_STALL = "charge_stall"
DEFAULT_CHARGE_STALL = 15
CONF_NOTIFY_CHARGE_STOP = "notify_charge_stop"
# Eigenes "Voll ab" und eigener Anstieg pro Integration (seit 1.35.0): {Domain: Wert}; das Gerät geht vor.
CONF_CHARGE_FULL_INTEGRATIONS = "charge_full_integrations"
CONF_CHARGE_RISE_INTEGRATIONS = "charge_rise_integrations"
# "Ladung beendet nach" und der Push dazu pro Integration (seit 1.41.0): {Domain: Minuten} bzw. {Domain: bool}; das Gerät geht vor.
CONF_CHARGE_STALL_INTEGRATIONS = "charge_stall_integrations"
CONF_CHARGE_STOP_INTEGRATIONS = "charge_stop_integrations"
DEFAULT_CHARGE_RISE = 20
CONF_CHARGE_INTEGRATIONS = "charge_integrations"
# Live-Aktivität beim Laden (seit 2.19.0, iOS Live-Aktivität, Android Live-Update): wie der Push bei beendeter Ladung
# global (CONF_CHARGE_LIVE, aus), pro Integration ({Domain: bool}) und pro Gerät; das Gerät geht vor. Unabhängig von der
# Lademeldung. Ziel: das des Reiters "Laden". Stille Updates höchstens alle LIVE_INTERVAL Sekunden und nur bei neuem
# Prozentwert; "Geladen" bleibt LIVE_KEEP Sekunden stehen. Wischt der Nutzer sie weg, kommt nichts mehr für diese Ladung.
CONF_CHARGE_LIVE = "charge_live"
CONF_CHARGE_LIVE_INTEGRATIONS = "charge_live_integrations"
LIVE_INTERVAL = 4 * 60
LIVE_KEEP = 10 * 60
LIVE_EVENT_DISMISSED = "mobile_app_live_activity_dismissed"
LIVE_EVENT_CLEARED = "mobile_app_notification_cleared"
CHARGE_JUMP_FROM = 90
# Wieder scharf, wenn der Stand so viele Punkte unter "voll" fällt.
CHARGE_REARM = 10
# "Lädt gerade" (seit 1.35.0, Filter-Chip und Markierung): Fällt der Stand um so viele Punkte unter
# den höchsten seit dem Tiefpunkt, wird entladen; ohne Anstieg so lange (Sekunden) gilt das Laden
# als unbekannt (Geräte, die selten melden, zeigen "lädt" dann nicht mehr).
CHARGE_DROP = 5
CHARGE_STALE = 2 * 3600
DATA_CHARGE = f"{DOMAIN}_charge"
# Routine (seit 2.21.0): alle pausieren (Ferien), verpasste Routinen nach einem Neustart nachholen (Minuten; 0 = nie), bei einem
# Fehler benachrichtigen (an das Standard-Ziel, wenn die Routine keine eigene Meldung hat).
CONF_ROUTINES_PAUSE = "routines_pause"
# Alle Routinen pausieren bis (seit 2.175.0): Unix-Zeit in Sekunden, 0 = bis zum Wiedereinschalten von Hand
CONF_ROUTINES_PAUSE_UNTIL = "routines_pause_until"
CONF_ROUTINES_CATCH_UP = "routines_catch_up"
CONF_ROUTINES_NOTIFY_ERROR = "routines_notify_error"
DEFAULT_ROUTINES_CATCH_UP = 10

INT_RANGES = {
    CONF_NEW_WINDOW: (1, 60),
    CONF_UPDATES_WINDOW: (1, 60),
    CONF_CHARGE_FULL: (50, 100),
    CONF_CHARGE_RISE: (2, 80),
    CONF_CHARGE_STALL: (5, 120),
    # Global bis 24 Stunden (seit 2.252.0, vorher 60 Minuten), wie je Integration, Label und Gerät (OFFLINE_INTEGRATION_RANGE)
    CONF_OFFLINE_AFTER: (1, 1440),
    CONF_FLAKY_OUTAGES: (2, 50),
    CONF_STARTUP_GRACE: (0, 30),
    CONF_BATTERY_LOW: (1, 50),
    CONF_NOTIFY_DELAY: (1, 1440),
    CONF_NOTIFY_GROUP_MIN: (2, 20),
    CONF_ROUTINES_CATCH_UP: (0, 60),
}
# Integrationen ohne Push bei schwacher Batterie (seit 0.34.0, Reiter
# "Integrationen" in "Überwachung und Meldungen"); Schwelle und anhaltende
# Benachrichtigung bleiben.
CONF_BATTERY_PUSH_EXCLUDE = "battery_push_exclude_integrations"
# Inhalt der Batterie-Meldung (seit 0.34.0, vorher fest Stand und Bereich);
# der Name steht im Titel.
CONF_BATTERY_FIELDS = "battery_fields"
# battery_type: Batterietyp wie "CR2032" (seit 2.263.0, eigener Wert oder Battery Notes; ohne Typ entfällt die Angabe)
BATTERY_FIELDS = ("battery", "area", "integration", "model", "battery_type")
# Batterietyp seit 2.266.0 ab Werk dabei: wer eine Batterie kaufen muss, sieht gleich welche (fehlt der Typ, fällt die Angabe weg)
DEFAULT_BATTERY_FIELDS = ("battery", "area", "battery_type")
# Erst wieder melden, wenn die Batterie zwischendurch so viele Prozentpunkte
# über der Schwelle war (Batteriewechsel), sonst meldet ein Wert, der um die
# Schwelle pendelt, immer wieder.
BATTERY_REARM = 5
# Mehr neu betroffene Geräte auf einmal: eine Sammelmeldung statt vieler.
BATTERY_PUSH_MAX = 3
DATA_BATTERY = f"{DOMAIN}_battery"
PERSISTENT_BATTERY_ID = f"{DOMAIN}_battery"

# Push (Optionen, wie unifi_dynamic): Ziel ist ein notify-Dienst oder eine
# notify-Entität; "none" = keine Push-Meldungen. Tipp auf die Meldung öffnet
# das Gerät im Panel oder die Geräteseite von HA.
CONF_NOTIFY_SERVICE = "notify_service"
NOTIFY_NONE = "none"
# Eigenes Ziel je Reiter (seit 2.18.0): leer = das globale Ziel aus der Übersicht, sonst ein notify-Dienst oder
# eine notify-Entität; ein Reiter ohne eigenes Ziel folgt dem globalen. Schlüssel: Reiter -> Option.
CONF_NOTIFY_SERVICE_OUTAGE = "notify_service_outage"
CONF_NOTIFY_SERVICE_BATTERY = "notify_service_battery"
CONF_NOTIFY_SERVICE_CHARGE = "notify_service_charge"
CONF_NOTIFY_SERVICE_NEW = "notify_service_new"
CONF_NOTIFY_SERVICE_UPDATES = "notify_service_updates"
CONF_NOTIFY_SERVICE_PANELUPDATE = "notify_service_panelupdate"
CONF_NOTIFY_SERVICE_ROUTINES = "notify_service_routines"
# Standard-Empfänger der Magic-Push-Meldungen (seit 2.244.0): neuen Meldungen im Assistenten vorgewählt; leer = das globale Ziel
CONF_NOTIFY_SERVICE_MAGIC = "notify_service_magic"
# Reiter "Routinen" und "Magic Push" im Geräte-Fenster zeigen (seit 2.244.0, global; Routinen nur bei Geräten mit Routinen)
CONF_SHOW_TAB_ROUTINES = "show_tab_routines"
CONF_SHOW_TAB_MAGIC = "show_tab_magic"
# Reiter nur bei Geräten, die vorkommen (seit 2.246.0): Routinen in mindestens einer Routine, Magic Push mit mindestens einer Meldung
CONF_TAB_ROUTINES_ONLY_USED = "tab_routines_only_used"
CONF_TAB_MAGIC_ONLY_USED = "tab_magic_only_used"
# Reiter "Schalter" im Geräte-Fenster zeigen (seit 2.251.0, global, einfach an oder aus ohne Unter-Schalter): Standard aus, auch bei bestehenden
# Installationen (Wunsch des Nutzers); der Reiter erscheint dann bei Geräten mit schaltbaren Entitäten
CONF_SHOW_TAB_SWITCHES = "show_tab_switches"
CONF_NOTIFY_SERVICE_STATUS = "notify_service_status"
# Status-App (seit 2.62.0): bei Stillstand eines Teils melden (Standard an); das Ziel folgt dem globalen, wenn nichts Eigenes gewählt ist
CONF_STATUS_NOTIFY = "status_notify"
# Status-App, Backup (seit 2.185.0): Meldung, wenn ein Backup von Home Assistant fehlschlägt (Standard an, Ziel wie die übrigen Meldungen der
# Status-App); die Uhrzeit "HH:MM" sendet sie einmal täglich dann (die nächste), leer = sofort
CONF_STATUS_BACKUP_ALERT = "status_backup_alert"
CONF_STATUS_BACKUP_TIME = "status_backup_time"
# Längste Dauer eines Backups in Minuten (seit 2.186.0): läuft es länger (zum Beispiel ein Upload, der hängt), gilt es als nicht fertig geworden
CONF_STATUS_BACKUP_MINUTES = "status_backup_minutes"
DEFAULT_STATUS_BACKUP_MINUTES = 180
# Seit 2.187.0 rechnet das Panel die längste Dauer selbst (Standard): längste der letzten 5 gelungenen Backups plus 20 Minuten; der feste Wert gilt, wenn
# "Automatisch" aus ist; bei zu wenigen bekannten Backups gilt er, nie unter dem längsten bekannten plus 20 Minuten
CONF_STATUS_BACKUP_AUTO = "status_backup_auto"
# Status-App, System (seit 2.68.0): Sensor für CPU, Arbeitsspeicher und Festplatte; leer = automatisch gefunden
CONF_STATUS_CPU_ENTITY = "status_cpu_entity"
CONF_STATUS_RAM_ENTITY = "status_ram_entity"
CONF_STATUS_DISK_ENTITY = "status_disk_entity"
# Netzwerk (seit 2.249.0): Schnittstelle von "System Monitor" (zum Beispiel "end0"); leer = automatisch (die mit dem meisten Verkehr)
CONF_STATUS_NET_IFACE = "status_net_interface"
# Meldung bei hoher Auslastung (seit 2.71.0): je Art ein Schalter (Standard an) und eine Grenze in Prozent (Standard 99)
CONF_STATUS_CPU_ALERT = "status_cpu_alert"
CONF_STATUS_RAM_ALERT = "status_ram_alert"
CONF_STATUS_DISK_ALERT = "status_disk_alert"
CONF_STATUS_CPU_LIMIT = "status_cpu_limit"
CONF_STATUS_RAM_LIMIT = "status_ram_limit"
CONF_STATUS_DISK_LIMIT = "status_disk_limit"
DEFAULT_STATUS_LIMIT = 99
# Wie lange die Auslastung über der Grenze liegen muss, bis die Meldung kommt: Zahl der Prüfungen in Folge, eine je Minute.
# Seit 2.74.0 eine Zahl für alle (status_load_minutes), seit 2.77.0 je Art eine eigene (der alte Wert wird beim Start übernommen)
CONF_STATUS_CPU_MINUTES = "status_cpu_minutes"
CONF_STATUS_RAM_MINUTES = "status_ram_minutes"
CONF_STATUS_DISK_MINUTES = "status_disk_minutes"
LEGACY_STATUS_LOAD_MINUTES = "status_load_minutes"
DEFAULT_STATUS_LOAD_MINUTES = 3
INT_RANGES.update(
    {
        CONF_STATUS_CPU_LIMIT: (1, 100),
        CONF_STATUS_RAM_LIMIT: (1, 100),
        CONF_STATUS_DISK_LIMIT: (1, 100),
        CONF_STATUS_CPU_MINUTES: (1, 60),
        CONF_STATUS_RAM_MINUTES: (1, 60),
        CONF_STATUS_DISK_MINUTES: (1, 60),
        CONF_STATUS_BACKUP_MINUTES: (10, 1440),
    }
)
# Grösse der Protokolle (seit 2.105.0, Panel › Allgemein › "Protokolle"): Meldungen und Routinen (protocol.py) und das Protokoll des Panels
# (activity.py) je mit einer Obergrenze in MB und in Einträgen; ist eine erreicht, fallen die ältesten Einträge weg. Für Meldungen und
# Routinen gilt die Zahl der Einträge je Meldung oder Routine, die MB für alle zusammen.
CONF_PROTOCOL_MB = "protocol_max_mb"
CONF_PROTOCOL_ENTRIES = "protocol_max_entries"
CONF_LOG_MB = "log_max_mb"
CONF_LOG_ENTRIES = "log_max_entries"
DEFAULT_PROTOCOL_MB = 30
DEFAULT_PROTOCOL_ENTRIES = 5000
DEFAULT_LOG_MB = 10
DEFAULT_LOG_ENTRIES = 4000
INT_RANGES.update(
    {
        CONF_PROTOCOL_MB: (1, 200),
        CONF_PROTOCOL_ENTRIES: (100, 100000),
        CONF_LOG_MB: (1, 200),
        CONF_LOG_ENTRIES: (100, 20000),
    }
)
# Verläufe der Geräte (seit 2.117.0, Panel › Speicher): Aufbewahrung der Verfügbarkeit und des Empfangs in Tagen (seit 2.119.0 bis 12 Monate, Standard
# 1 Jahr; vorher 7 bis 31 Tage, Standard 31) und als Obergrenze in MB (Grösse des gespeicherten JSON); ist eine Grenze erreicht, fallen die ältesten Werte über alle Geräte weg.
CONF_AVAIL_DAYS = "availability_keep_days"
CONF_AVAIL_MB = "availability_max_mb"
CONF_SIGNAL_DAYS = "signal_keep_days"
CONF_SIGNAL_MB = "signal_max_mb"
CONF_PUSH_DAYS = "push_keep_days"
CONF_PUSH_MB = "push_max_mb"
DEFAULT_AVAIL_DAYS = 365
DEFAULT_AVAIL_MB = 20
DEFAULT_SIGNAL_DAYS = 365
DEFAULT_SIGNAL_MB = 50
DEFAULT_PUSH_DAYS = 365
DEFAULT_PUSH_MB = 10
INT_RANGES.update(
    {
        CONF_AVAIL_DAYS: (7, 365),
        CONF_AVAIL_MB: (1, 200),
        CONF_SIGNAL_DAYS: (7, 365),
        CONF_SIGNAL_MB: (1, 200),
        CONF_PUSH_DAYS: (7, 365),
        CONF_PUSH_MB: (1, 200),
    }
)
# Umbenennung Timer → Routine (2.55.0): so hiessen die gespeicherten Optionen vorher; __init__ übernimmt sie beim Start einmal
RENAMED_OPTIONS = {
    "timers_pause": "routines_pause",
    "timers_catch_up": "routines_catch_up",
    "timers_notify_error": "routines_notify_error",
    "notify_service_timers": "notify_service_routines",
}
NOTIFY_TOPICS = {
    "outage": CONF_NOTIFY_SERVICE_OUTAGE,
    "battery": CONF_NOTIFY_SERVICE_BATTERY,
    "charge": CONF_NOTIFY_SERVICE_CHARGE,
    "new": CONF_NOTIFY_SERVICE_NEW,
    "updates": CONF_NOTIFY_SERVICE_UPDATES,
    "routines": CONF_NOTIFY_SERVICE_ROUTINES,
    "magic": CONF_NOTIFY_SERVICE_MAGIC,
    "status": CONF_NOTIFY_SERVICE_STATUS,
    "panelupdate": CONF_NOTIFY_SERVICE_PANELUPDATE,
}
CONF_NOTIFY_CLICK = "notify_click_target"
# Push bei Ausfall (sofort, sobald ein Gerät als ausgefallen gilt) und bei
# Rückkehr, Sammelausfall als eine Meldung; Standard aus, damit ein Update
# nicht ungefragt meldet. Sammelausfall: ab "notify_group_min" Geräten einer
# Integration im selben Durchlauf der Erkennung (seit 2.94.0).
CONF_NOTIFY_OUTAGE = "notify_outage"
CONF_NOTIFY_ONLINE = "notify_online"
CONF_NOTIFY_GROUP = "notify_group"
# Sammelzeit in Sekunden: fällt eine Integration aus, werden ihre Geräte innerhalb weniger Sekunden fällig; die erste Meldung wartet
# so lange, damit alle in einer Meldung stehen (ebenso bei der Rückkehr)
GROUP_WAIT_SECONDS = 60
DATA_OUTAGE = f"{DOMAIN}_outage"
DATA_QUIET = f"{DOMAIN}_quiet"
# Ruhezeit (seit 2.95.0, siehe quiet.py)
CONF_QUIET_ENABLED = "quiet_enabled"
CONF_QUIET_DAYS = "quiet_days"
CONF_QUIET_MODE = "quiet_mode"
CONF_QUIET_TOPICS = "quiet_topics"
# Ausfall-Meldungen nach Bild 5 (docs/mockups/panel-v1), seit 0.20.0;
# "Erst melden nach" (CONF_NOTIFY_DELAY) steht bei den Bereichen oben.
# Inhalt der Meldung (der Name steht im Titel), in dieser Reihenfolge (wie
# die Vorschau in Bild 5).
CONF_NOTIFY_FIELDS = "notify_fields"
NOTIFY_FIELDS = ("area", "integration", "connection", "since", "signal", "battery", "model")
DEFAULT_NOTIFY_FIELDS = ("area", "integration", "since")
# Integrationen ohne Ausfall-/Online-Push bzw. ohne Eintrag in der
# anhaltenden Benachrichtigung (Spalten "Push" und "Anhaltend").
CONF_NOTIFY_EXCLUDE = "notify_exclude_integrations"
CONF_PERSISTENT_EXCLUDE = "persistent_exclude_integrations"
# Anhaltende Benachrichtigung in HA, solange Geräte ausgefallen sind.
CONF_OUTAGE_PERSISTENT = "outage_persistent"
PERSISTENT_OUTAGE_ID = f"{DOMAIN}_outage"
# Aktion "24 Std. stumm" in der Push-Meldung (Companion-App): Ereignis
# mobile_app_notification_action mit diesem Präfix und der Geräte-ID.
MUTE_ACTION_PREFIX = "DEVICE_PANEL_MUTE_"
MUTE_HOURS = 24
# Aktion "Überwachung pausieren bis wieder online" in der Ausfall-Meldung (seit 2.214.0): gleiches Ereignis, Präfix und Geräte-ID.
PAUSE_ACTION_PREFIX = "DEVICE_PANEL_PAUSE_"
# Push-Aktionen einer Magic-Push-Meldung (seit 2.218.0): Kennung "DEVICE_PANEL_MP_<Regel>_<Nr>", die Regel sagt, was dahinter liegt
MAGIC_ACTION_PREFIX = "DEVICE_PANEL_MP_"
# Push-Aktion "Sofort zurückschalten" in der Meldung einer Routine (seit 2.221.0): Kennung mit der Routine, die Regel dazu steht in der Routine
ROUTINE_BACK_ACTION_PREFIX = "DEVICE_PANEL_RT_BACK_"
# Pause der Überwachung eines Geräts (seit 2.214.0): bis ein Datum oder bis das Gerät wieder online ist
PAUSE_DATE = "date"
PAUSE_ONLINE = "online"
DATA_MONITOR_PAUSE = f"{DOMAIN}_monitor_pause"
# Batterie-Push: sofort oder einmal täglich um eine Uhrzeit (lokale Zeit),
# täglich mit den neu betroffenen oder allen schwachen Geräten.
CONF_BATTERY_PUSH_MODE = "battery_push_mode"
PUSH_INSTANT = "instant"
PUSH_DAILY = "daily"
PUSH_MODES = (PUSH_INSTANT, PUSH_DAILY)
CONF_BATTERY_PUSH_TIME = "battery_push_time"
DEFAULT_BATTERY_PUSH_TIME = "08:00"
CONF_BATTERY_PUSH_DAILY = "battery_push_daily"
DAILY_NEW = "new"
DAILY_ALL = "all"
DAILY_CONTENTS = (DAILY_NEW, DAILY_ALL)
# Einstellungen pro Gerät (gleiche Datei wie der Typ von Hand): Batterie aus
# oder eigene Schwelle, Ausfall- und Online-Meldungen aus.
DATA_DEVICE_SETTINGS = f"{DOMAIN}_device_settings"
BATTERY_OFF = "off"
# Empfang-Warnung pro Gerät (seit 0.21.0, docs/mockups/signal-v1, A): "off"
# oder eigene Schwelle "schwach unter"; dBm negativ, LQI positiv. Ohne
# Eintrag gilt der Standard des Panels (unter -80 dBm bzw. LQI 60 und
# darunter).
SIGNAL_OFF = "off"
# Standard-Schwellen für "schwach" (wie sigLevel im Panel): dBm darunter,
# LQI gleich oder darunter. Die KI-Fakten (signal.weak) rechnen gleich.
SIGNAL_WEAK_DBM = -80
SIGNAL_WEAK_LQI = 60
# Neue Geräte (seit 0.21.0): so lange nach dem Anlegen in HA markiert, mit
# eigenem Filter-Chip.
NEW_DEVICE_DAYS = 3
SIGNAL_DBM_RANGE = (-110, -40)
SIGNAL_LQI_RANGE = (1, 200)
# Warnschwelle für den Empfang pro Funkart (seit 1.17.0): {Verbindungsart: Zahl
# oder "off"}, Zahl wie beim Gerät (dBm negativ, LQI positiv). Gilt für Geräte
# mit dieser Verbindungsart ohne eigene Einstellung; ohne Eintrag der feste
# Standard (SIGNAL_WEAK_*). Pro Integration {Domain: {Verbindungsart: Zahl oder
# "off"}} geht sie vor dem globalen Wert; das Gerät geht vor beiden.
CONF_SIGNAL_LOW = "signal_low"
CONF_SIGNAL_LOW_INTEGRATIONS = "signal_low_integrations"
CLICK_PANEL = "panel"
CLICK_DEVICE = "device"
CLICK_TARGETS = (CLICK_PANEL, CLICK_DEVICE)
# Anzeige (Optionen): Dienst-Geräte (z. B. Sonne, Add-ons) werden dann gezeigt
# und überwacht, deaktivierte Geräte nur gezeigt (eigene Gruppe).
CONF_SHOW_SERVICE = "show_service_devices"
CONF_SHOW_DISABLED = "show_disabled_devices"
# Verfügbarkeitsprotokoll (eine Instanz pro HA).
DATA_AVAILABILITY = f"{DOMAIN}_availability"
# Eigene Aufzeichnung des Empfangs (ZHA, Bluetooth; seit 0.24.0).
DATA_SIGNAL = f"{DOMAIN}_signal"
# Zuletzt angewandte Grenzen (Tage, MB) der beiden Verläufe
DATA_HISTORY_LIMITS = f"{DOMAIN}_history_limits"
# Magic Push (seit 2.6.0): Regeln pro Gerät, magic.py
DATA_MAGIC = f"{DOMAIN}_magic"
DATA_ROUTINES = f"{DOMAIN}_routines"
# Signal: eine Routine oder die Pause hat sich geändert (die Schalter in HA schreiben ihren Stand neu); Wert: Routine-ID oder None
SIGNAL_ROUTINES = f"{DOMAIN}_routines_changed"
DATA_PROTOCOL = f"{DOMAIN}_protocol"
# Bluetooth: zuletzt gewählter stärkster Empfänger je Adresse (devices._ble_best)
DATA_BLE_BEST = f"{DOMAIN}_ble_best"
DATA_BLE_STAMPS = f"{DOMAIN}_ble_stamps"
DATA_THREAD_NAMES = f"{DOMAIN}_thread_names"
DATA_STATUS = f"{DOMAIN}_status"
DATA_BACKUP_ALERT = f"{DOMAIN}_backup_alert"
# Koordinator der eigenen Entitäten (seit 2.122.0, summary.py)
DATA_SUMMARY = f"{DOMAIN}_summary"
# Gesendete Meldungen mit eigener Aufbewahrung (seit 2.124.0, push_log.py)
DATA_PUSHLOG = f"{DOMAIN}_push_log"

# Versionsprüfung (GitHub-Releases) und Abgleich mit HACS, wie unifi_dynamic.
GITHUB_REPO = "Diegofuego871/ha-device-panel"
STORAGE_VERSION = 1
# KI-Einschätzung eines Geräts (seit 0.33.0): Knopf im Geräte-Popup, nur auf
# Knopfdruck; standardmässig aus, weil je nach Anbieter Daten in die Cloud
# gehen. Die KI-Aufgabe (ai_task-Entität) ist wählbar, leer = Standard von HA.
CONF_AI_ASSESSMENT = "ai_assessment"
CONF_AI_TASK = "ai_task_entity"
# Eigener Prompt (Profi-Modus, seit 1.2.0): leer = Standard (ai_prompt.py).
CONF_AI_PROMPT = "ai_prompt"
AI_PROMPT_MAX = 12000
# Antwort der KI abwarten (Sekunden), dann Fehler statt endlosem Warten.
AI_TIMEOUT = 90
# Option: täglich nach Updates suchen und eine neue Version unter
# "Reparaturen" melden. Standard an, wie in unifi_dynamic.
CONF_UPDATE_CHECK = "update_check"
DEFAULT_UPDATE_CHECK = True
# Uhrzeit der täglichen Prüfung (seit 2.25.0): leer = automatisch (zufällig nach dem Start, danach alle 24 Stunden), sonst "HH:MM"
# in der Zeit von Home Assistant. Push bei gefundenem Update und nach der automatischen Installation (Ziel: Reiter "panelupdate").
CONF_UPDATE_CHECK_TIME = "update_check_time"
CONF_UPDATE_NOTIFY = "update_notify"

# Gerätetypen für Liste, Popup und Ausschlüsse (devices.device_type). Die
# Reihenfolge ist die Anzeigereihenfolge in den Einstellungen.
DEVICE_TYPES = (
    "hub", "phone", "network", "climate", "lock", "cover", "valve", "vacuum", "camera", "alarm", "media", "display",
    "fan", "light", "outlet", "switch", "motion", "contact", "safety", "energy", "sensor", "button", "other",
)
# Ausschlüsse (Optionen): Geräte dieser Integrationen bzw. Typen zeigt das
# Panel nicht, und das Protokoll überwacht sie nicht.
CONF_EXCLUDE_INTEGRATIONS = "exclude_integrations"
CONF_EXCLUDE_TYPES = "exclude_types"
# Einzelne Geräte ausgeblendet (seit 0.23.0): nicht gezeigt, nicht überwacht,
# keine Meldungen; Liste von Geräte-IDs, wieder einzublenden in den
# Einstellungen ("Ausgeblendete Geräte").
CONF_EXCLUDE_DEVICES = "exclude_devices"
# Filter-Chips der Verbindungsart, die das Panel nicht zeigt (Abschnitt
# "Anzeige", gilt für alle Benutzer). Nur die Chips: Geräte bleiben sichtbar.
CONF_HIDE_CONNECTIONS = "hide_connections"
# Reihenfolge dieser Chips (gilt für alle); leer = nach Anzahl der Geräte.
CONF_CONNECTION_ORDER = "connection_order"
# Alle übrigen Filter-Chips ausblenden (seit 1.11.0, Wunsch des Nutzers; gilt
# für alle Benutzer): Bereich, Integration, "Ausgefallen", "Warnungen" und die Hinweise.
# "Alle" bleibt immer. Ein ausgeblendeter Chip hebt seinen Filter auf.
CONF_HIDE_CHIPS = "hide_chips"
# Seit 2.22.0: "favorites" (Herz, nur Symbol; die Favoriten selbst gehören dem Benutzer und liegen in HA-Benutzerdaten).
# Seit 1.16.0: "offline" ("Ausgefallen", nur ausgefallene Geräte) und "problems"
# ("Warnungen": instabil, Batterie niedrig, schwacher Empfang, keine Daten, ohne
# Ausfälle; der Schlüssel blieb, damit gespeicherte Einstellungen gültig bleiben).
# Seit 2.155.0: "label" (Filter "Label", wie "Bereich" und "Integration" eine Auswahl; nur da, wenn es in Home Assistant ein Label mit Geräten gibt).
CHIP_KEYS = ("area", "integration", "label", "offline", "nostatus", "paused", "problems", "batteries", "battery", "signal", "update", "override", "new", "charging", "favorites")
CONNECTION_TYPES = ("zigbee", "thread", "zwave", "matter", "ble", "wifi", "ethernet", "network", "cloud", "usb", "unknown")
# Reihenfolge aller Chips über der Liste (seit 1.13.0, seit 1.14.0 eine Folge):
# "all" und jede Verbindungsart sind Einträge wie die übrigen Chips. Leer =
# Standardfolge des Panels (seit 1.18.0 feste Folge mit angeheftetem "Alle", vorher
# Bereich, Integration, "Alle" und Verbindungsarten nach Anzahl der Geräte); nicht
# genannte Chips ordnet das Panel in dieser Folge ein. "connections" (1.13.0: "Alle" mit allen
# Verbindungsarten als Block) wird beim Lesen zu "all" und CONF_CONNECTION_ORDER.
CONF_CHIP_ORDER = "chip_order"
# "pin" (seit 1.15.0) ist kein Chip, sondern der Anheft-Marker: Die sichtbaren
# Chips davor bleiben auf dem Handy beim seitlichen Scrollen der Leiste links
# stehen. Ganz vorn (Standard) = nichts angeheftet.
CHIP_ORDER_KEYS = (*CHIP_KEYS[:3], "all", *CONNECTION_TYPES, *CHIP_KEYS[3:], "pin")
CHIP_ORDER_LEGACY_BLOCK = "connections"
# Startwerte einer neuen Installation (seit 1.18.0, nach dem Bildschirmfoto des
# Nutzers): Inhalt der Meldungen und der ausgeblendete Chip "Eigene Einstellung"
# (Bereich und Z-Wave bleiben sichtbar, Entscheid des Nutzers). Sie stehen beim
# Einrichten in den Optionen; bestehende Installationen behalten, was sie haben.
# Die Standardfolge der Chips steht im Panel (chipOrder, ohne gespeicherte Folge).
# Einrichtungsassistent (seit 2.135.0): Zustand für alle Administratoren. "new" frische Installation (das Fenster öffnet sich einmal von selbst),
# "later" übersprungen (Kachel und Punkt im Launcher bleiben), "open" aus den Einstellungen neu gestartet, aber nicht beendet (Kachel und Punkt
# kommen zurück), "done" abgeschlossen, "off" "Nicht mehr zeigen" (keine Kachel, kein Punkt). Bestehende Installationen haben keinen Wert und
# gelten als "done": kein Fenster, keine Kachel.
CONF_WIZARD_STATE = "wizard_state"
WIZARD_STATES = ("new", "later", "open", "done", "off")
CONF_WIZARD_DONE_AT = "wizard_done_at"
# Zwischenstand des Assistenten (seit 2.136.0): Schritt und Entwurf, damit ein abgebrochener Assistent beim nächsten Start dort weitermacht.
# Er wird nicht angewendet; "Fertigstellen" und "Nicht mehr zeigen" löschen ihn.
CONF_WIZARD_DRAFT = "wizard_draft"
WIZARD_DRAFT_STEPS = ("welcome", "integrations", "types", "devices", "messages", "labels", "quiet", "done")
WIZARD_DRAFT_MAX_CHARS = 200_000
NEW_INSTALL_OPTIONS = {
    CONF_WIZARD_STATE: "new",
    # Tägliche Suche nach Panel-Updates (seit 2.251.0) bei neuen Installationen aus: sie meldet unter Reparaturen und soll niemanden stören; wer sie will,
    # schaltet sie ein (Einstellungen › Panel › Updates). Bestehende Installationen behalten den Standard "an" (DEFAULT_UPDATE_CHECK).
    CONF_UPDATE_CHECK: False,
    CONF_NOTIFY_FIELDS: ["area", "integration", "connection", "since", "battery"],
    CONF_BATTERY_FIELDS: ["battery", "area", "integration", "battery_type"],
    CONF_HIDE_CHIPS: ["override"],
    # Bluetooth-Tracker legen laufend Geräte an (Handys in der Nähe): kein Push bei neuen Geräten.
    CONF_NEW_EXCLUDE: ["ibeacon"],
}
# Verbindungsart von Hand (Popup, wie der Typ): alle ausser "unbekannt", das
# ist der Fall ohne Erkennung, kein Wert zum Wählen.
CONNECTION_MANUAL = tuple(c for c in CONNECTION_TYPES if c != "unknown")
DATA_CONNECTION_OVERRIDES = f"{DOMAIN}_connection_overrides"
# Verbindungsart pro Integration {Domain: Art} (gilt für alle Benutzer): für
# alle Geräte der Integration statt der Erkennung; von Hand am Gerät geht vor.
CONF_CONNECTION_INTEGRATIONS = "connection_integrations"
# Gerätetyp pro Integration (seit 1.25.0): {Domain: Typ}, gilt für alle Geräte der
# Integration statt der Erkennung; ein Typ von Hand am Gerät geht vor.
CONF_TYPE_INTEGRATIONS = "type_integrations"
# Von Hand gesetzte Gerätetypen (eigene Datei, eine Instanz pro HA).
DATA_TYPE_OVERRIDES = f"{DOMAIN}_type_overrides"

# Labels (seit 2.155.0): eigene Einstellungen für alle Geräte mit einem Label aus Home Assistant. CONF_LABELS ist die Liste der eingerichteten Labels
# (IDs, in der Reihenfolge, die der Benutzer festlegt). Die Einstellungen eines Labels stehen in denselben Zuordnungen und Listen wie die der
# Integrationen, unter dem Schlüssel "label:<ID>" (LABEL_PREFIX). Rangfolge: Gerät, Label, Integration, global. Hat ein Gerät mehrere eingerichtete
# Labels, gilt das strengste (nicht überwachen vor einer Zeit, die längere Zeit, aus vor an), bei allem anderen das Label weiter oben in der Liste.
CONF_LABELS = "labels"
LABEL_PREFIX = "label:"

# HealthCheck-Dienste (seit 2.236.0, Wunsch des Nutzers, Vorbild Alarmageddon): Lebenszeichen an externe Dienste wie Healthchecks.io, Cronitor,
# Better Stack oder Uptime Kuma. Fällt Home Assistant, das Netz oder der Strom aus, bleibt das Lebenszeichen aus, und der Dienst alarmiert; das kann
# das Panel selbst nicht melden. Bis zu MAX_HEALTHCHECKS Dienste, je mit Namen, URL und einem Abstand. Generisch: kein Anbieter zur Auswahl, das Panel
# schlägt den Zusatz für bekannte Dienste nur vor. Seit 2.237.0 gibt es einen einzigen Fehler-Zusatz je Dienst und dazu Fehlerfälle zum Ankreuzen
# (HEALTHCHECK_CASES: Gerät ausgefallen, Backup fehlgeschlagen, hohe Auslastung von CPU, Arbeitsspeicher oder Festplatte, Stillstand eines Teils des Panels):
# trifft ein angekreuzter Fall zu, geht die URL mit diesem Zusatz hinaus, sonst das Lebenszeichen.
MAX_HEALTHCHECKS = 5
HEALTHCHECK_CASES = ("offline", "backup", "cpu", "ram", "disk", "stall")
HEALTHCHECK_SUFFIX_MAX = 200
HEALTHCHECK_INTERVAL_RANGE = (60, 86400)
HEALTHCHECK_DEFAULT_INTERVAL = 300
HEALTHCHECK_URL_MAX = 500
HEALTHCHECK_NAME_MAX = 60
HEALTHCHECK_TIMEOUT = 10
HEALTHCHECK_MIN_GAP = 60
# Takt: alle so viele Sekunden schauen, welcher Dienst fällig ist (nie zwei fast gleichzeitig) und ob ein Fall begonnen oder geendet hat
HEALTHCHECK_TICK = 10
HEALTHCHECK_START_DELAY = 30
HEALTHCHECK_STORE_KEY = f"{DOMAIN}.healthcheck"
DATA_HEALTHCHECK = f"{DOMAIN}_healthcheck"
# Empfängergruppen (seit 2.248.0): eigene Gruppen als notify-Dienst
DATA_RECIPIENT_GROUPS = f"{DOMAIN}_recipient_groups"
# Protokoll je Dienst (healthcheck_log.py): einzelne Aufrufe HEALTHLOG_CALL_HOURS Stunden, Stundenwerte HEALTHLOG_HOUR_DAYS Tage, Tageswerte
# HEALTHLOG_DAY_DAYS Tage, Ereignisse HEALTHLOG_EVENT_DAYS Tage und höchstens HEALTHLOG_EVENT_MAX je Dienst. Geschrieben gesammelt, nie bei jedem Aufruf.
HEALTHLOG_STORE_KEY = f"{DOMAIN}.healthcheck_log"
HEALTHLOG_CALL_HOURS = 24
HEALTHLOG_HOUR_DAYS = 30
HEALTHLOG_DAY_DAYS = 366
HEALTHLOG_EVENT_DAYS = 366
HEALTHLOG_EVENT_MAX = 1000
HEALTHLOG_SAVE_DELAY = 600
HEALTHLOG_GAP_DAY_MINUTES = 30
HEALTHLOG_RANGES = (3, 12, 24, 168, 720, 4320, 8760)
