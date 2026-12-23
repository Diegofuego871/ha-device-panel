"""
Empfangsverlauf für das Geräte-Popup (seit 0.24.0, Wunsch des Nutzers:
Tipp auf die Kachel "Empfang" zeigt den Verlauf).

Zwei Quellen, je nachdem, woher der Wert in der Liste kommt
(devices.signal_source):

- Sensor (WLAN-RSSI, Zigbee2MQTT-LQI …): der Recorder, wie beim
  Batterie-Verlauf; 24 Std. und 7 Tage aus dem Verlauf, 30 Tage aus der
  Langzeitstatistik, sonst dem Verlauf.
- ZHA und Bluetooth: Der Wert kommt direkt aus der Integration, der Recorder
  kennt ihn nicht. Das Panel zeichnet ihn selbst auf (wie signal_log in
  unifi_dynamic): jede Minute für überwachte Geräte, die online sind,
  zusammengefasst in 5-Minuten-Blöcke (24 Std.) und Stunden (31 Tage).
  Ein Block ist [Start, Median, Schlechtester, Bester]. Kein Block heisst
  keine Messung (offline, ausser Reichweite): im Diagramm eine Lücke.
- Sensor, den der Recorder nicht aufzeichnet (in dessen Konfiguration
  ausgeschlossen, oder kein Recorder; seit 0.26.0): wie ZHA und Bluetooth.
"""

from __future__ import annotations

import logging
import statistics
import time
from datetime import timedelta
from typing import Any

from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.json import json_bytes
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from . import activity
from .availability import ONLINE
from .battery_history import STATS_FROM_DAYS, _history, _statistics, held, thin
from .const import CONF_SIGNAL_DAYS, CONF_SIGNAL_MB, DATA_AVAILABILITY, DEFAULT_SIGNAL_DAYS, DOMAIN, SIGNAL_WEAK_DBM, SIGNAL_WEAK_LQI, STORAGE_VERSION
from .compat import device_entry_ids
from .devices import (
    ble_listeners,
    ble_receiver,
    monitored_devices,
    signal_limit,
    signal_sensor,
    signal_source,
    signal_weak,
    thread_info,
    thread_listeners,
    thread_parent,
)
from .labels import strip_address
from .options_api import effective
from .storage_util import PeriodicSaver

_LOGGER = logging.getLogger(__name__)

STORAGE_KEY = f"{DOMAIN}.signal"
# Zwei Dateien (seit 2.268.0): die letzten 24 Std. ändern sich jede Minute und sind klein, der lange Teil (Stunden, Tage, Weg) ist gross und wächst nur
# langsam. Vorher ging alle 15 Minuten alles zusammen auf die Platte, bei 200 Geräten rund 0.8 GB am Tag.
RECENT_KEY = f"{DOMAIN}.signal_recent"
# Zeiträume wie bei der Batterie (seit 2.119.0); ab 90 Tagen zeigt das Fenster Tageswerte statt Stundenwerte
RANGES = {"24h": 86400, "7d": 7 * 86400, "30d": 30 * 86400, "90d": 90 * 86400, "180d": 180 * 86400, "365d": 365 * 86400}
DAY_SECONDS = 86400
SAMPLE_INTERVAL = timedelta(seconds=60)
# Ereignisse "Empfang schwach" und "wieder in Ordnung" (seit 2.120.0, Geräteprotokoll): alle 5 Minuten die Liste der Geräte prüfen (dieselbe Rechnung wie
# das Panel: Median der letzten 5 Minuten, Schwelle des Geräts, der Integration oder der Verbindungsart); ein Wechsel zählt erst, wenn er bei zwei
# Prüfungen hintereinander gilt (mindestens 5 Minuten), damit ein Wert an der Schwelle nicht jede Minute ein Ereignis schreibt.
WATCH_INTERVAL = timedelta(minutes=5)
WATCH_CONFIRM = 2
BLOCK_SECONDS = 300
HOUR_SECONDS = 3600
KEEP_BLOCKS = 86400 + HOUR_SECONDS
# Stundenwerte bleiben so lange (oder so lange, wie die Aufbewahrung der Einstellung ist, wenn sie kürzer ist); was älter ist, wird zu Tageswerten
# (seit 2.119.0), die bis zur eingestellten Aufbewahrung (Panel › Speicher, bis 12 Monate) bleiben. Der Weg folgt der Aufbewahrung.
KEEP_HOURS = 31 * 86400
# Seltener als das Verfügbarkeitsprotokoll: ein verlorener Block nach einem
# Absturz ist verschmerzbar, die Datei ist grösser.
SAVE_DELAY = 900
# Der lange Teil: Was seit dem letzten Schreiben dazukam, steht auch in der Datei der letzten 24 Std. und wird beim Laden ergänzt. Der Abstand muss darum
# deutlich kürzer sein als diese 24 Std.
LONG_SAVE_DELAY = 6 * 3600
# Nach dem Vergessen eines Geräts oder einer tieferen Grenze den langen Teil bald schreiben, sonst brächte ein Absturz das Entfernte zurück
LONG_SAVE_SOON = 60
# Weg des Bluetooth-Empfangs (seit 2.40.0, Wunsch des Nutzers): über welchen Empfänger (Adapter oder Proxy) ein Gerät gemeldet wird. Gespeichert
# werden nur die Wechsel [Zeit, Quelle] (None = Lücke: ausgefallen oder nicht empfangen), so lange wie die eingestellte Aufbewahrung. Rückwirkend lässt
# sich der Weg nicht herstellen, HA speichert ihn nirgends: er füllt sich ab dem Update.
VIA_KEEP = DEFAULT_SIGNAL_DAYS * 86400  # Standard der Aufbewahrung
VIA_CHANGES_MAX = 6
# Obergrenze des Wegs je Gerät (seit 2.268.0): Ein Gerät zwischen zwei ähnlich starken Empfängern wechselt mehrmals je Stunde, das wären über 100'000
# Wechsel im Jahr. Darüber wird der ältere Teil gröber, wie beim Empfang selbst: nach VIA_FINE je Stunde, nach KEEP_HOURS je Tag der überwiegende Empfänger.
VIA_MAX = 1000
VIA_FINE = 7 * 86400
# Quellen, die nur das Panel aufzeichnet.
LOGGED = ("zha", "ble", "thread")
# Glättung (seit 2.111.0): "schwach" und die Anzeige in Liste und Popup richten sich nach dem Median der letzten Minuten, nicht nach dem
# Einzelwert. Der Empfang eines Funkgeräts schwankt von Meldung zu Meldung um 10 dB und mehr (Fading, mehrere Empfänger); am Einzelwert
# wechselte ein Gerät an der Schwelle ständig zwischen schwach und nicht schwach. Erst ab STEADY_MIN Messungen im Fenster, sonst der Einzelwert.
STEADY_WINDOW_S = 300
STEADY_MIN = 3
# Plausible Werte; alles andere ist ein Messfehler (z. B. 0 dBm, 127 dBm).
DBM_RANGE = (-130.0, -1.0)
LQI_RANGE = (0.0, 255.0)


def recorded(hass: HomeAssistant, entity_id: str) -> bool:
    """Zeichnet der Recorder die Entität auf? Ohne Recorder oder ausgeschlossen nicht."""
    if "recorder" not in hass.config.components:
        return False
    try:
        from homeassistant.components.recorder import get_instance  # noqa: PLC0415

        entity_filter = get_instance(hass).entity_filter
    except Exception:  # noqa: BLE001 - Recorder noch nicht bereit: wie bisher fragen
        return True
    return entity_filter is None or entity_filter(entity_id)


def _plausible(kind: str, value: float) -> bool:
    low, high = DBM_RANGE if kind == "dbm" else LQI_RANGE
    return low <= value <= high


def parser(kind: str):
    """Wert eines Zustands im Recorder (Text) oder None, wenn unbrauchbar."""

    def parse(state: str) -> float | None:
        try:
            value = float(state)
        except (TypeError, ValueError):
            return None
        return value if _plausible(kind, value) else None

    return parse


def _block(values: list[float], start: float) -> list[float]:
    """[Start, Median, Schlechtester, Bester]."""
    return [round(start), round(statistics.median(values), 1), round(min(values), 1), round(max(values), 1)]


def _day(rows: list[list[float]], start: float) -> list[float]:
    """Tag aus seinen Stunden (oder Tagen): [Start, Median der Mediane, Schlechtester, Bester]."""
    return [round(start), round(statistics.median(b[1] for b in rows), 1), min(b[2] for b in rows), max(b[3] for b in rows)]


def _daily(rows: list[list[float]]) -> list[list[float]]:
    """Stundenwerte zu Tageswerten (UTC-Tage), aufsteigend."""
    groups: dict[int, list[list[float]]] = {}
    for row in rows:
        groups.setdefault(int(row[0] // DAY_SECONDS), []).append(row)
    return [_day(groups[k], k * DAY_SECONDS) for k in sorted(groups)]


def _hour(blocks: list[list[float]], start: float) -> list[float]:
    """Stunde aus ihren 5-Minuten-Blöcken."""
    return [round(start), round(statistics.median(b[1] for b in blocks), 1), min(b[2] for b in blocks), max(b[3] for b in blocks)]


def _dominant(events: list[list[Any]], start: float, end: float, size: int) -> list[list[Any]]:
    """Weg im Zeitraum start bis end, je Abschnitt von size Sekunden (UTC) der Empfänger mit der längsten Zeit (None = keiner), nur die Wechsel."""
    out: list[list[Any]] = []
    i = 0
    state: str | None = None
    while i < len(events) and events[i][0] <= start:
        state = events[i][1]
        i += 1
    at = start
    while at < end:
        stop = min(end, at - at % size + size)
        shares: dict[str | None, float] = {}
        cursor = at
        while i < len(events) and events[i][0] < stop:
            shares[state] = shares.get(state, 0.0) + events[i][0] - cursor
            cursor, state = events[i][0], events[i][1]
            i += 1
        shares[state] = shares.get(state, 0.0) + stop - cursor
        best = max(shares, key=lambda key: shares[key])
        if not out or out[-1][1] != best:
            out.append([round(at), best])
        at = stop
    return out


def thin_via(events: list[list[Any]], now: float) -> list[list[Any]]:
    """Über VIA_MAX Wechseln den älteren Teil verdichten; sonst bleibt der Weg, wie er ist."""
    if len(events) <= VIA_MAX:
        return events
    fine = now - VIA_FINE
    fine -= fine % HOUR_SECONDS
    coarse = now - KEEP_HOURS
    coarse -= coarse % DAY_SECONDS
    first = events[0][0]
    out: list[list[Any]] = []
    for start, end, size in ((first, min(coarse, fine), DAY_SECONDS), (max(first, coarse), fine, HOUR_SECONDS)):
        for event in _dominant(events, start, end, size) if start < end else ():
            if not out or out[-1][1] != event[1]:
                out.append(event)
    # Der jüngere Teil unverändert; was an der Grenze gilt, muss dort stimmen
    rest = [e for e in events if e[0] > fine]
    before = next((e[1] for e in reversed(events) if e[0] <= fine), None)
    if first <= fine and (not out or out[-1][1] != before):
        out.append([round(fine), before])
    return out + rest


class SignalLog:
    """Eigene Aufzeichnung des Empfangs für Geräte ohne Sensor (ZHA, Bluetooth)."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._saver = PeriodicSaver(self._store, self._long_data, LONG_SAVE_DELAY)
        self._recent_store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, RECENT_KEY)
        self._recent_saver = PeriodicSaver(self._recent_store, self._recent_data, SAVE_DELAY)
        self._kind: dict[str, str] = {}
        self._blocks: dict[str, list[list[float]]] = {}
        self._hours: dict[str, list[list[float]]] = {}
        # Tageswerte (seit 2.119.0): Stunden, die älter als KEEP_HOURS sind, als [Start, Median, Schlechtester, Bester] je UTC-Tag
        self._days: dict[str, list[list[float]]] = {}
        # Laufender Block pro Gerät: [Start, Werte]; laufende Stunde: [Start, Blöcke].
        self._open: dict[str, list[Any]] = {}
        self._open_hour: dict[str, list[Any]] = {}
        # Weg des Bluetooth-Empfangs: Wechsel pro Gerät [Zeit, Quelle|None] und die Anzeigenamen der Quellen
        self._via: dict[str, list[list[Any]]] = {}
        self._via_names: dict[str, str] = {}
        # Rohwerte der letzten Minuten je Gerät [(Zeit, Wert)] für die Glättung; nur im Arbeitsspeicher
        self._recent: dict[str, list[tuple[float, float]]] = {}
        self._trimmed_at = 0.0
        # Beim nächsten prune() alle Listen ganz durchgehen (nach dem Laden und nach forget())
        self._sweep = True
        # Empfang-Ereignisse: zuletzt gemeldeter Stand je Gerät (schwach ja/nein) und die Zahl gleicher abweichender Prüfungen
        self._weak: dict[str, bool] = {}
        self._weak_pending: dict[str, int] = {}
        self._unsub_watch: CALLBACK_TYPE | None = None
        self._unsub_tick: CALLBACK_TYPE | None = None
        self._unsub_started: CALLBACK_TYPE | None = None

    # -- Speicher --------------------------------------------------------------

    async def async_start(self) -> None:
        try:
            stored = await self._store.async_load() or {}
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Empfangsverlauf konnte nicht geladen werden: %s", err)
            stored = {}
        try:
            recent = await self._recent_store.async_load()
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Empfangsverlauf der letzten 24 Stunden konnte nicht geladen werden: %s", err)
            recent = None
        self.load(self._merged(stored, recent), time.time())
        if "blocks" in stored:
            # Datei von vor 2.268.0: bald in der neuen Form schreiben, solange sie so steht, zählt nur sie
            self._schedule(soon=True)
        if self.hass.is_running:
            self._start_ticking()
        else:
            self._unsub_started = self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, self._on_started)

    async def async_stop(self) -> None:
        if self._unsub_watch is not None:
            self._unsub_watch()
            self._unsub_watch = None
        if self._unsub_tick is not None:
            self._unsub_tick()
            self._unsub_tick = None
        if self._unsub_started is not None:
            self._unsub_started()
            self._unsub_started = None
        await self._saver.async_save()
        await self._recent_saver.async_save()

    @callback
    def _on_started(self, _event: Event) -> None:
        self._unsub_started = None
        self._start_ticking()

    @callback
    def _start_ticking(self) -> None:
        self._unsub_tick = async_track_time_interval(self.hass, self._async_tick, SAMPLE_INTERVAL)
        self._unsub_watch = async_track_time_interval(self.hass, self._async_watch, WATCH_INTERVAL)

    async def _async_tick(self, _now: Any) -> None:
        self.last_tick = time.time()  # Lebenszeichen für die Status-App (status.py)
        self.sample()

    async def _async_watch(self, _now: Any) -> None:
        from .devices import async_shared_list  # noqa: PLC0415

        try:
            data = await async_shared_list(self.hass)
        except Exception:  # noqa: BLE001
            _LOGGER.debug("Empfang-Ereignisse: Geräteliste nicht lesbar", exc_info=True)
            return
        self.watch(data.get("devices", []))

    @staticmethod
    def _sig_text(kind: str | None, value: float) -> str:
        return f"{round(value)} dBm" if kind == "dbm" else f"LQI {round(value)}"

    def watch(self, devices: list[dict[str, Any]]) -> None:
        """
        Wechsel zwischen "schwach" und "in Ordnung" ins Log schreiben (Kategorie "signal", mit Gerät). Der erste Stand eines Geräts ist kein
        Ereignis; ein ausgefallenes Gerät oder eines ohne Wert behält seinen Stand.
        """
        for device in devices:
            dev = device.get("id")
            sig = device.get("signal")
            if not dev or (device.get("online") is not True and not device.get("no_status")) or not sig or sig.get("value") is None:
                self._weak_pending.pop(dev, None)
                continue
            limit = signal_limit(device)
            weak = signal_weak(sig, limit)
            known = self._weak.get(dev)
            if known is None:
                self._weak[dev] = weak
                continue
            if weak == known:
                self._weak_pending.pop(dev, None)
                continue
            count = self._weak_pending.get(dev, 0) + 1
            if count < WATCH_CONFIRM:
                self._weak_pending[dev] = count
                continue
            self._weak[dev] = weak
            self._weak_pending.pop(dev, None)
            kind = sig.get("kind")
            if isinstance(limit, int) and not isinstance(limit, bool):
                shown = self._sig_text(kind, limit)
            else:
                shown = self._sig_text(kind, SIGNAL_WEAK_DBM if kind == "dbm" else SIGNAL_WEAK_LQI)
            activity.record(self.hass, "warning" if weak else "info", "signal", "signal_weak" if weak else "signal_ok", device.get("name", ""), dev, value=self._sig_text(kind, sig["value"]), limit=shown)

    def load(self, stored: dict[str, Any], now: float) -> None:
        def rows(raw: Any) -> dict[str, list[list[float]]]:
            return {
                str(dev): [list(b) for b in items if isinstance(b, list) and len(b) == 4]
                for dev, items in (raw or {}).items()
                if isinstance(items, list)
            }

        self._kind = {str(k): v for k, v in (stored.get("kind") or {}).items() if v in ("dbm", "lqi")}
        self._blocks = rows(stored.get("blocks"))
        self._hours = rows(stored.get("hours"))
        self._days = rows(stored.get("days"))
        self._open = {
            str(dev): [o[0], [float(v) for v in o[1]]]
            for dev, o in (stored.get("open") or {}).items()
            if isinstance(o, list) and len(o) == 2 and isinstance(o[1], list)
        }
        self._open_hour = {
            str(dev): [o[0], [list(b) for b in o[1]]]
            for dev, o in (stored.get("open_hours") or {}).items()
            if isinstance(o, list) and len(o) == 2 and isinstance(o[1], list)
        }
        self._via = {}
        for dev, items in (stored.get("via") or {}).items():
            if not isinstance(items, list):
                continue
            events = [
                [float(e[0]), e[1] if isinstance(e[1], str) and e[1] else None]
                for e in items
                if isinstance(e, list) and len(e) == 2 and isinstance(e[0], (int, float)) and not isinstance(e[0], bool)
            ]
            if events:
                self._via[str(dev)] = sorted(events, key=lambda e: e[0])
        self._via_names = {str(k): str(v) for k, v in (stored.get("via_names") or {}).items()}
        self._sweep = True
        self.prune(now)

    def _long_data(self) -> dict[str, Any]:
        return {"kind": self._kind, "hours": self._hours, "days": self._days, "via": self._via, "via_names": self._via_names}

    def _recent_data(self) -> dict[str, Any]:
        """Die letzten 24 Std.: laufende und abgeschlossene Blöcke, dazu die Stunden und Wechsel dieser Zeit, die im langen Teil noch fehlen können."""
        since = time.time() - KEEP_BLOCKS
        return {
            "kind": self._kind, "blocks": self._blocks, "open": self._open, "open_hours": self._open_hour, "via_names": self._via_names,
            "hours": {dev: late for dev, rows in self._hours.items() if (late := [b for b in rows[-26:] if b[0] >= since])},
            "via": {dev: late for dev, rows in self._via.items() if (late := [e for e in rows if e[0] >= since])},
        }

    @staticmethod
    def _merged(stored: dict[str, Any], recent: Any) -> dict[str, Any]:
        """Beide Dateien zusammen. Steht im langen Teil noch alles (vor 2.268.0, auch nach einem Rückschritt auf eine ältere Version), gilt er allein."""
        if not isinstance(recent, dict) or "blocks" in stored:
            return stored
        out = {**stored, **{key: recent.get(key) or {} for key in ("blocks", "open", "open_hours")}}
        for key in ("kind", "via_names"):
            out[key] = {**(stored.get(key) or {}), **(recent.get(key) or {})}
        for key in ("hours", "via"):
            old, new = stored.get(key) or {}, recent.get(key) or {}
            # Nach der Zeit zusammengeführt: je nach Zeitpunkt des Absturzes ist die eine oder die andere Datei die neuere
            out[key] = {
                dev: [row for _at, row in sorted({e[0]: e for rows in (old.get(dev), new.get(dev)) for e in rows or [] if isinstance(e, list) and e and isinstance(e[0], (int, float))}.items())]
                for dev in {**old, **new}
            }
        return out

    def _schedule(self, soon: bool = False) -> None:
        # Bald: die letzten 24 Std. zuerst. Aus der alten gemeinsamen Datei verschwinden sie mit dem Schreiben des langen Teils
        self._recent_saver.schedule(LONG_SAVE_SOON / 2 if soon else None)
        self._saver.schedule(LONG_SAVE_SOON if soon else None)

    def data(self) -> dict[str, Any]:
        """Alles zusammen (Grösse für die Grenze in MB)."""
        return {
            "kind": self._kind, "blocks": self._blocks, "hours": self._hours, "days": self._days, "open": self._open, "open_hours": self._open_hour,
            "via": self._via, "via_names": self._via_names,
        }

    # -- Aufzeichnen -------------------------------------------------------

    @callback
    def sample(self, now: float | None = None) -> None:
        """
        Empfang aller überwachten Geräte, die gerade online sind und deren Wert
        sonst niemand aufzeichnet: ZHA, Bluetooth, Sensor ohne Recorder.
        """
        now = now if now is not None else time.time()
        log = self.hass.data.get(DATA_AVAILABILITY)
        wrote = False
        for device, entries in monitored_devices(self.hass, effective(self.hass)):
            # Ausgefallen: ZHA und Bluetooth liefern den letzten Wert weiter,
            # er sagt nichts über jetzt.
            events = log.events(device.id) if log is not None else []
            if not events or events[-1][1] != ONLINE:
                wrote = self.note_gap(device.id, now) or wrote
                continue
            domains = {e.domain for eid in device_entry_ids(device) if (e := self.hass.config_entries.async_get_entry(eid))}
            signal, _via, source = signal_source(self.hass, device, entries, domains, smooth=False)
            # Der Weg gilt für jedes Bluetooth-Gerät, auch wenn sein Empfang aus einem Sensor (Recorder) kommt; ohne Adresse ist er None und ohne Folgen
            # Bei einem Thread-Endgerät (seit 2.230.0) der Router, an dem es hängt: dieselbe Aufzeichnung, Wechsel des Elternteils sind die Wechsel
            wrote = self.note_via(device.id, ble_receiver(self.hass, device) or thread_parent(self.hass, device), now) or wrote
            if not signal or signal.get("value") is None:
                continue
            if source not in LOGGED and (source is None or recorded(self.hass, source)):
                continue
            self.record(device.id, signal["kind"], float(signal["value"]), now)
            wrote = True
        self.prune(now)
        if wrote:
            self._schedule()

    def record(self, dev: str, kind: str, value: float, now: float) -> None:
        if not _plausible(kind, value):
            return
        if self._kind.get(dev) not in (None, kind):
            # Andere Art (z. B. Gerät neu angelernt): alter Verlauf passt nicht mehr.
            self.forget(dev)
        self._kind[dev] = kind
        recent = [x for x in self._recent.get(dev, []) if now - x[0] <= STEADY_WINDOW_S]
        recent.append((now, value))
        self._recent[dev] = recent
        start = now - (now % BLOCK_SECONDS)
        current = self._open.get(dev)
        if current is not None and current[0] != start:
            self._close(dev)
            current = None
        if current is None:
            current = [start, []]
            self._open[dev] = current
        current[1].append(value)

    def steady(self, dev: str, signal: dict[str, Any], now: float | None = None) -> dict[str, Any]:
        """
        Empfang mit dem Median der letzten STEADY_WINDOW_S Sekunden (die Messungen der Aufzeichnung plus der aktuelle Wert); "live" trägt dann
        den Einzelwert. Der Wert bleibt unverändert, wenn es zu wenige Messungen gibt, die Art nicht passt oder der Median dem Wert gleicht.
        """
        now = now if now is not None else time.time()
        recent = [v for t, v in self._recent.get(dev, []) if now - t <= STEADY_WINDOW_S]
        if len(recent) < STEADY_MIN or self._kind.get(dev) != signal.get("kind"):
            return signal
        value = round(statistics.median([*recent, float(signal["value"])]))
        if value == signal["value"]:
            return signal
        return {**signal, "value": value, "live": signal["value"]}

    def note_via(self, dev: str, receiver: tuple[str, str] | None, now: float) -> bool:
        """Über welchen Empfänger das Gerät jetzt gemeldet wird; nur ein Wechsel wird gespeichert. True, wenn sich etwas änderte."""
        if receiver is None:
            return self.note_gap(dev, now)
        source, name = receiver
        changed = self._via_names.get(source) != name
        self._via_names[source] = name
        events = self._via.setdefault(dev, [])
        if not events or events[-1][1] != source:
            events.append([round(now), source])
            changed = True
        return changed

    def note_gap(self, dev: str, now: float) -> bool:
        """Das Gerät wird nicht gemeldet (ausgefallen, nicht empfangen): Lücke im Weg, nur wenn es einen Weg gibt."""
        # Ein Gerät ohne Empfang hat keinen "jüngsten Wert": die Glättung beginnt danach neu
        self._recent.pop(dev, None)
        events = self._via.get(dev)
        if events and events[-1][1] is not None:
            events.append([round(now), None])
            return True
        return False

    def _close(self, dev: str) -> None:
        current = self._open.pop(dev, None)
        if current is None or not current[1]:
            return
        block = _block(current[1], current[0])
        self._blocks.setdefault(dev, []).append(block)
        hour_start = block[0] - (block[0] % HOUR_SECONDS)
        hour = self._open_hour.get(dev)
        if hour is not None and hour[0] != hour_start:
            self._close_hour(dev)
            hour = None
        if hour is None:
            hour = [hour_start, []]
            self._open_hour[dev] = hour
        hour[1].append(block)

    def _close_hour(self, dev: str) -> None:
        hour = self._open_hour.pop(dev, None)
        if hour is not None and hour[1]:
            self._hours.setdefault(dev, []).append(_hour(hour[1], hour[0]))

    def prune(self, now: float, force: bool = False) -> None:
        # Abgelaufene laufende Blöcke und Stunden abschliessen, auch von
        # Geräten ohne neue Messung; sonst blieben sie "laufend".
        start = now - (now % BLOCK_SECONDS)
        for dev in [d for d, o in self._open.items() if o[0] != start]:
            self._close(dev)
        hour_start = now - (now % HOUR_SECONDS)
        for dev in [d for d, h in self._open_hour.items() if h[0] != hour_start]:
            self._close_hour(dev)
        opts = effective(self.hass)
        keep_long = int(opts[CONF_SIGNAL_DAYS]) * 86400
        # prune() läuft jede Minute: Die Listen sind nach Zeit aufsteigend, also genügt meist der Blick auf den Anfang. Ganz durchgegangen wird
        # stündlich, bei geänderter Einstellung, nach dem Laden und nach forget() (eine zurückgestellte Uhr kann die Reihenfolge stören).
        # Der Betrag, weil _trimmed_at nach dem Zurückstellen in der Zukunft liegt und der stündliche Durchgang sonst bis dahin ausbliebe
        hourly = force or abs(now - self._trimmed_at) >= HOUR_SECONDS
        full = hourly or self._sweep
        self._sweep = False
        for dev in list(self._blocks):
            if not full and self._blocks[dev] and self._blocks[dev][0][0] >= now - KEEP_BLOCKS:
                continue
            kept = [b for b in self._blocks[dev] if b[0] >= now - KEEP_BLOCKS]
            if kept:
                self._blocks[dev] = kept
            else:
                self._blocks.pop(dev)
        # Stunden: bis KEEP_HOURS (oder der kürzeren Aufbewahrung); die älteren ganzen UTC-Tage gehen als Tageswerte weiter, wenn die Aufbewahrung länger ist
        fine = min(keep_long, KEEP_HOURS)
        cut = now - fine
        cut -= cut % DAY_SECONDS
        for dev in list(self._hours):
            if not full and self._hours[dev] and self._hours[dev][0][0] >= cut:
                continue
            old = [b for b in self._hours[dev] if b[0] < cut]
            kept = [b for b in self._hours[dev] if b[0] >= cut]
            if old and keep_long > KEEP_HOURS:
                folded = _daily(old)
                have = {row[0] for row in self._days.get(dev, [])}
                self._days[dev] = sorted(self._days.get(dev, []) + [row for row in folded if row[0] not in have])
            if kept:
                self._hours[dev] = kept
            else:
                self._hours.pop(dev)
        for dev in list(self._days):
            if not full and self._days[dev] and self._days[dev][0][0] + DAY_SECONDS > now - keep_long:
                continue
            kept = [b for b in self._days[dev] if b[0] + DAY_SECONDS > now - keep_long]
            if kept:
                self._days[dev] = kept
            else:
                self._days.pop(dev)
        # Weg: ältere Wechsel weg, den letzten davor behalten (er gilt noch zu Beginn des Zeitraums); Namen nur der verwendeten Quellen
        limit = now - keep_long
        via_changed = full
        for dev in list(self._via):
            events = self._via[dev]
            # Der erste Wechsel darf älter sein als die Grenze (er gilt noch), abgelaufen ist er erst, wenn auch der zweite davor liegt
            if not full and events and events[0][1] is not None and (len(events) < 2 or events[1][0] >= limit):
                continue
            via_changed = True
            kept = [e for e in events if e[0] >= limit]
            older = [e for e in events if e[0] < limit]
            if older and older[-1][1] is not None:
                kept.insert(0, older[-1])
            while kept and kept[0][1] is None:
                kept.pop(0)
            if kept:
                self._via[dev] = thin_via(kept, now)
            else:
                self._via.pop(dev)
        if via_changed:
            used = {e[1] for events in self._via.values() for e in events if e[1]}
            self._via_names = {k: v for k, v in self._via_names.items() if k in used}
        for dev in [d for d in self._kind if d not in self._blocks and d not in self._hours and d not in self._days and d not in self._open and d not in self._open_hour]:
            self._kind.pop(dev)
        # Die Grösse nur stündlich prüfen (das JSON der ganzen Aufzeichnung zu bilden kostet), bei geänderter Einstellung sofort
        if hourly:
            self._trimmed_at = now
            self._trim(int(opts[CONF_SIGNAL_MB]) * 1048576)

    def size(self) -> int:
        """Grösse der gespeicherten Daten im JSON in Byte."""
        return len(json_bytes(self.data()))

    def _trim(self, max_bytes: int) -> None:
        """Über der Grenze (MB): die ältesten Stunden, Tage und Wechsel des Wegs über alle Geräte weglassen, bis es passt."""
        size = self.size()
        if size <= max_bytes:
            return
        times = sorted(b[0] for store in (self._hours, self._days, self._via) for rows in store.values() for b in rows)
        if not times:
            return
        drop = min(len(times) - 1, int(len(times) * (size - max_bytes * 0.9) / size) + 1)
        if drop <= 0:
            return
        cutoff = times[drop]
        for store in (self._hours, self._days):
            for dev in list(store):
                kept = [b for b in store[dev] if b[0] >= cutoff]
                if kept:
                    store[dev] = kept
                else:
                    store.pop(dev)
        for dev, events in list(self._via.items()):
            # Der letzte Wechsel davor gilt weiter und beginnt an der Grenze
            before = next((e for e in reversed(events) if e[0] < cutoff), None)
            kept = [e for e in events if e[0] >= cutoff]
            if before is not None and before[1] is not None and (not kept or kept[0][0] > cutoff):
                kept.insert(0, [cutoff, before[1]])
            while kept and kept[0][1] is None:
                kept.pop(0)
            if kept:
                self._via[dev] = kept
            else:
                self._via.pop(dev)

    def usage(self) -> dict[str, int]:
        """Belegung für Panel › Speicher: Byte, Geräte und Tage der ältesten Stunde."""
        first = min((rows[0][0] for store in (self._hours, self._days) for rows in store.values() if rows), default=None)
        return {
            "bytes": self.size(),
            "devices": len(set(self._blocks) | set(self._hours) | set(self._days)),
            "days": max(0, int((time.time() - first) / 86400)) if first else 0,
        }

    @callback
    def apply_limits(self) -> None:
        """Eine tiefere Grenze (Tage oder MB) wirkt sofort (Einstellungen geändert)."""
        self.prune(time.time(), force=True)
        self._schedule(soon=True)

    def forget(self, dev: str) -> None:
        for store in (self._kind, self._blocks, self._hours, self._days, self._open, self._open_hour, self._via, self._recent, self._weak, self._weak_pending):
            store.pop(dev, None)
        self._sweep = True
        self._schedule(soon=True)

    # -- Abfragen --------------------------------------------------------------

    def kind(self, dev: str) -> str | None:
        return self._kind.get(dev)

    def history(self, dev: str, range_key: str, now: float | None = None) -> tuple[list[list[float]], int]:
        """Blöcke im Zeitraum (24 Std.: 5 Minuten, sonst Stunden) und ihre Länge in Sekunden."""
        now = now if now is not None else time.time()
        span = RANGES.get(range_key, RANGES["24h"])
        limit = now - span
        current = self._open.get(dev)
        open_block = _block(current[1], current[0]) if current and current[1] else None
        if span <= RANGES["24h"]:
            out = [b for b in self._blocks.get(dev, []) if b[0] >= limit]
            if open_block is not None and open_block[0] >= limit:
                out.append(open_block)
            return out, BLOCK_SECONDS
        out = [b for b in self._hours.get(dev, []) if b[0] >= limit]
        long = span > RANGES["30d"]
        hour = self._open_hour.get(dev)
        blocks = list(hour[1]) if hour else []
        hour_start = hour[0] if hour else None
        if open_block is not None:
            start = open_block[0] - (open_block[0] % HOUR_SECONDS)
            if hour_start is not None and hour_start != start and blocks:
                out.append(_hour(blocks, hour_start))
                blocks = []
            hour_start = start
            blocks.append(open_block)
        if blocks and hour_start is not None and hour_start >= limit:
            out.append(_hour(blocks, hour_start))
        if long:
            # 3, 6, 12 Monate (seit 2.119.0): Tageswerte, die älteren aus dem Speicher, die jüngsten aus den Stunden
            older = [d for d in self._days.get(dev, []) if d[0] + DAY_SECONDS > limit]
            fresh = _daily(out)
            have = {d[0] for d in fresh}
            return sorted([d for d in older if d[0] not in have] + fresh), DAY_SECONDS
        return out, HOUR_SECONDS

    def via_summary(self, dev: str, range_key: str, now: float | None = None, points: list[list[float]] | None = None) -> dict[str, Any] | None:
        """
        Weg des Empfangs im Zeitraum für das Fenster "Empfang": Abschnitte [von, bis, Nr. des Empfängers | None (Lücke)], je Empfänger Anteil
        und mittlerer Empfang, die letzten Wechsel. Die Nummern gelten in der Reihenfolge, in der die Empfänger zuerst auftraten (stabile Farben).
        None: für das Gerät gibt es keinen Weg (kein Bluetooth oder noch nichts aufgezeichnet).
        """
        events = self._via.get(dev)
        if not events:
            return None
        now = now if now is not None else time.time()
        start = now - RANGES.get(range_key, RANGES["24h"])
        segments: list[list[Any]] = []
        for i, (ts, source) in enumerate(events):
            end = events[i + 1][0] if i + 1 < len(events) else now
            a, b = max(ts, start), min(end, now)
            if b <= a:
                continue
            if segments and segments[-1][2] == source and segments[-1][1] == a:
                segments[-1][1] = b
            else:
                segments.append([a, b, source])
        if not segments:
            return None
        order: list[str] = []
        for _ts, source in events:
            if source and source not in order:
                order.append(source)
        used = [s for s in order if any(seg[2] == s for seg in segments)]
        index = {s: i for i, s in enumerate(used)}
        seconds = {s: sum(b - a for a, b, src in segments if src == s) for s in used}
        known = sum(seconds.values())
        sums: dict[str, list[float]] = {}
        for p in points or []:
            for a, b, src in segments:
                if src and a <= p[0] < b:
                    sums.setdefault(src, []).append(p[1])
                    break
        # Anzeigenamen ohne Adresse (seit 2.50.0); heissen zwei Empfänger gleich, bleibt bei ihnen die Adresse, sonst sind sie nicht zu unterscheiden
        shown = {s: strip_address(self._via_names.get(s, s)) for s in used}
        names = {s: (shown[s] if list(shown.values()).count(shown[s]) == 1 else self._via_names.get(s, s)) for s in used}
        shares = {s: round(seconds[s] / known * 100) if known else 0 for s in used}
        if known and used:
            # Rundung: die Anteile ergeben zusammen 100
            top = max(used, key=lambda s: seconds[s])
            shares[top] += 100 - sum(shares.values())
        changes = []
        for i in range(1, len(events)):
            before, after = events[i - 1][1], events[i][1]
            if events[i][0] >= start and before and after and before != after and before in index and after in index:
                changes.append([round(events[i][0]), index[before], index[after]])
        return {
            "since": round(events[0][0]),
            "receivers": [
                {"name": names[s], "seconds": round(seconds[s]), "share": shares[s], "avg": round(statistics.mean(sums[s]), 1) if s in sums else None}
                for s in used
            ],
            "segments": [[round(a), round(b), index[src] if src else None] for a, b, src in segments],
            "changes": changes[::-1][:VIA_CHANGES_MAX],
        }

    def first(self, dev: str) -> float | None:
        """Beginn der Aufzeichnung für das Gerät (ältester Block)."""
        starts = [rows[0][0] for rows in (self._days.get(dev), self._hours.get(dev), self._blocks.get(dev)) if rows]
        if (hour := self._open_hour.get(dev)) and hour[1]:
            starts.append(hour[1][0][0])
        if (current := self._open.get(dev)) and current[1]:
            starts.append(current[0])
        return min(starts) if starts else None


async def async_signal_history(
    hass: HomeAssistant, log: SignalLog | None, device: dr.DeviceEntry, range_key: str, now: float | None = None
) -> dict[str, Any]:
    """Punkte, Quelle und Art des Empfangs für das Fenster "Empfang", dazu der Weg des Bluetooth-Empfangs (auch bei Sensor oder Recorder als Quelle)."""
    now = now if now is not None else time.time()
    result = await _signal_points(hass, log, device, range_key, now)
    if log is not None:
        # Weg: auch bei ausgefallenem Gerät ("war"), solange es einen gibt; der Mittelwert je Empfänger aus den Punkten, wo es welche gibt
        result["via"] = log.via_summary(device.id, range_key, now, result["points"])
    # Wer das Gerät gerade hört (seit 2.109.0): leer ohne Bluetooth-Adresse oder wenn es niemand hört; bei Thread (seit 2.230.0) der Router, an dem
    # ein Endgerät hängt ("parent"), oder die Nachbarn eines Routers ("neighbors")
    result["listeners"] = async_signal_listeners(hass, device)
    info = thread_info(hass, device)
    result["thread_mode"] = info["mode"] if info and info["rows"] else None
    return result


def async_signal_listeners(hass: HomeAssistant, device: dr.DeviceEntry) -> list[dict[str, Any]]:
    """Für die Live-Zeile: wer das Gerät gerade hört (ohne den Verlauf neu zu laden)."""
    return ble_listeners(hass, device) or thread_listeners(hass, device)


async def _signal_points(hass: HomeAssistant, log: SignalLog | None, device: dr.DeviceEntry, range_key: str, now: float) -> dict[str, Any]:
    span = RANGES.get(range_key, RANGES["24h"])
    start = now - span
    entries = er.async_entries_for_device(er.async_get(hass), device.id)
    domains = {e.domain for eid in device_entry_ids(device) if (e := hass.config_entries.async_get_entry(eid))}
    signal, _via, source = signal_source(hass, device, entries, domains)
    result: dict[str, Any] = {
        "kind": signal["kind"] if signal else None,
        "current": signal.get("value") if signal else None,
        # Der aktuelle Wert ist der Median der letzten Minuten (SignalLog.steady), nicht der Einzelwert
        "smoothed": bool(signal and "live" in signal),
        "source": "none",
        "entity_id": None,
        "start": start,
        "end": now,
        "bucket": None,
        "points": [],
        "first": None,
        # "not_recorded": Sensor, den der Recorder nicht aufzeichnet.
        "reason": None,
        "steady_since": None,
        # Weg des Bluetooth-Empfangs (seit 2.40.0), None ohne
        "via": None,
    }
    # Ohne aktuellen Wert (ausgefallen): Sensor nach der Registry, sonst die
    # eigene Aufzeichnung, falls es eine gibt.
    logged = source in LOGGED
    if source is None:
        if sensor := signal_sensor(hass, entries):
            source, result["kind"] = sensor
        elif log is not None and log.kind(device.id):
            logged = True
    if source is not None and not logged and not recorded(hass, source):
        # Der Recorder kennt den Sensor nicht: Verlauf aus der eigenen Aufzeichnung.
        logged = True
        result["reason"] = "not_recorded"
        result["entity_id"] = source
    if logged:
        if log is None:
            return result
        kind = log.kind(device.id)
        if kind and result["kind"] not in (None, kind):
            return result
        blocks, bucket = log.history(device.id, range_key, now)
        result["kind"] = result["kind"] or kind
        result["bucket"] = bucket
        result["first"] = log.first(device.id)
        if blocks:
            result["source"] = "log"
            # Mitte des Blocks: der Wert gilt für den ganzen Block.
            result["points"] = [[b[0] + bucket / 2, b[1], b[2], b[3]] for b in blocks]
        return result
    if source is None:
        return result
    entity_id = source
    result["entity_id"] = entity_id
    parse = parser(result["kind"] or "dbm")
    from homeassistant.components.recorder import get_instance  # noqa: PLC0415

    instance = get_instance(hass)
    start_dt, end_dt = dt_util.utc_from_timestamp(start), dt_util.utc_from_timestamp(now)
    points: list[tuple[float, float]] | None = None
    kind_source = "history"
    try:
        if span >= STATS_FROM_DAYS * 86400:
            points = await instance.async_add_executor_job(_statistics, hass, entity_id, start_dt, end_dt)
            if points is not None:
                kind_source = "statistics"
        if points is None:
            points = await instance.async_add_executor_job(_history, hass, entity_id, start_dt, end_dt, parse)
    except Exception as err:  # noqa: BLE001
        # Im Log sichtbar: sonst ist ein leerer Verlauf nicht zu klären.
        _LOGGER.warning("Empfangsverlauf für %s nicht lesbar: %s", entity_id, err)
        points = []
    points = sorted((t, v) for t, v in points if start <= t <= now and _plausible(result["kind"] or "dbm", v))
    # Bis jetzt: der aktuelle Wert gilt seit seiner letzten Änderung, auch
    # wenn der Recorder dafür keine Zeile mehr hat.
    points, result["steady_since"] = held(points, hass.states.get(entity_id), parse, start, now)
    if points:
        result["source"] = kind_source
        result["first"] = points[0][0]
        result["points"] = [[round(t, 1), round(v, 1)] for t, v in thin(points, start, now)]
    return result
