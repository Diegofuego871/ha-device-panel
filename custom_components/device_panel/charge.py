"""
Lademeldung (seit 1.30.0, Abschnitt "Laden" im Reiter "Batterie"): Push, sobald ein Gerät
voll geladen ist. Standardmässig aus; eingeschaltet pro Integration oder pro Gerät (Popup,
das Gerät geht vor). Das Laden wird am Batteriestand erkannt (für "lädt" im Panel nur bei eingeschalteter
Lademeldung, ausser das Gerät hat eine Ladeanzeige), nicht abgefragt: Das Panel hört
auf den Prozent-Sensor und merkt sich den tiefsten Stand seit dem letzten Entladen. Steigt
der Stand um "Anstieg" Punkte darüber, gilt das Gerät als "lädt"; erreicht es "Voll ab", geht
die Meldung raus. Geräte, die selten melden (Bluetooth, Zigbee), zeigen oft nur einen Sprung:
Ersatzregel ist der Wechsel von unter 90 % auf "Voll ab". Wieder scharf, sobald der Stand
10 Punkte unter "Voll ab" fällt. Ein Batteriewechsel (neue Batterie: 100 %) sieht wie Laden
aus; darum nur für wiederaufladbare Geräte einschalten.
"""

from __future__ import annotations

import logging
import time
from datetime import timedelta
from typing import Any

from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from . import activity, push, push_icon
from .battery_history import battery_entity, is_battery_sensor
from .battery_guard import get as battery_guard
from .compat import live_activity_tokens
from .const import (
    CHARGE_DROP,
    CHARGE_JUMP_FROM,
    CHARGE_REARM,
    CHARGE_STALE,
    CONF_CHARGE_FULL,
    CONF_CHARGE_INTEGRATIONS,
    CONF_CHARGE_RISE,
    CONF_CHARGE_LIVE,
    CONF_CHARGE_STALL,
    CONF_NOTIFY_CHARGE,
    CONF_NOTIFY_CHARGE_STOP,
    CONF_NOTIFY_CLICK,
    DEFAULT_CHARGE_RISE,
    DOMAIN,
    LIVE_EVENT_CLEARED,
    LIVE_EVENT_DISMISSED,
    LIVE_INTERVAL,
    LIVE_KEEP,
    NOTIFY_NONE,
    STORAGE_VERSION,
)
from .devices import device_charge_opts, device_settings, monitored_devices, primary_domain
from .scope import listed
from .options_api import notify_target, effective
from .storage_util import PeriodicSaver

_LOGGER = logging.getLogger(__name__)

STORE_KEY = f"{DOMAIN}.charge"


def charging_entity(hass: HomeAssistant, entries: list[er.RegistryEntry]) -> str | None:
    """
    Ladeanzeige des Geräts, wenn es eine hat: Binärsensor mit Geräteklasse battery_charging
    (an = lädt) oder der Sensor "Batteriestatus" der Companion-App (charging/full/…).
    """
    for entry in entries:
        if entry.disabled_by:
            continue
        if entry.domain == "binary_sensor" and (entry.device_class or entry.original_device_class) == "battery_charging":
            return entry.entity_id
        if entry.domain == "sensor" and entry.platform == "mobile_app" and entry.entity_id.endswith("_battery_state"):
            return entry.entity_id
    return None


# Schätzung der Ladezeit für die Live-Aktivität (seit 2.49.0): aus den Messpunkten der laufenden Ladung. Gezeigt wird sie erst, wenn
# sie trägt: genug Zeit, genug Anstieg. Gegen Ende lädt ein Akku langsamer; ab TAPER_FROM zählt die Restzeit TAPER_FACTOR-fach
# (grobe Annahme, noch nicht aus früheren Ladungen des Geräts gelernt).
ETA_WINDOW = 1800.0
ETA_MIN_SPAN = 300.0
ETA_MIN_RISE = 3.0
ETA_TAPER_FROM = 80.0
ETA_TAPER_FACTOR = 2.0
ETA_MAX = 12 * 3600.0
ETA_ROUND = 300.0
ETA_POINTS_MAX = 150
CHARGES_KEEP = 20  # aufgezeichnete Ladungen pro Gerät (seit 2.204.0 fünf, seit 2.213.0 zwanzig)
# Messpunkte je gespeicherter Ladung (seit 2.213.0): die Datei hält bis zu 20 Ladungen je Gerät und wird bei jeder Änderung ganz geschrieben; für die Kurve genügt
# ein Bruchteil der bis zu ETA_POINTS_MAX Punkte der laufenden Ladung. Erster und letzter Punkt bleiben.
CHARGE_POINTS_KEEP = 120
POWER_WINDOW = 600.0  # Sekunden: Fenster für die Glättung der Leistung
# Was als Ladung zählt (seit 2.204.1, Kurvenprüfung statt fester Schwelle; Simulation im Code-Review): unter dem "Anstieg" des Geräts nur eine
# saubere, zügige Kurve, darüber darf sie leicht schwanken. Mit eigener Ladeanzeige bestimmt diese Beginn und Ende (ENTITY_MIN_*).
LEVEL_LOG_SECONDS = 600.0  # Abstand der Debug-Zeile "Stand" je Gerät
CURVE_MIN_RISE = 5.0  # Punkte
CURVE_MIN_UPS = 3  # Anstiege bis zur Spitze
CURVE_MIN_RATE = 5.0  # Punkte pro Stunde, unter dem "Anstieg" des Geräts
CURVE_MAX_PULLBACK = 0.25  # Anteil der Rückgänge am Anstieg, über dem "Anstieg" des Geräts
ENTITY_MIN_RISE = 2.0  # Punkte, Ladung nach der Ladeanzeige
ENTITY_MIN_SECONDS = 300.0
# Zustände einer Ladeanzeige: lädt, lädt nicht (mobile_app: "full" heisst eingesteckt und voll, die Ladung ist vorbei)
CHARGING_ON = ("on", "charging")
CHARGING_OFF = ("off", "discharging", "not_charging", "not charging", "full")
REBUILD_COOLDOWN = 2.0
SAVE_DELAY = 120
SAVE_SOON = 1
# Aufgezeichnete Ladungen eines entfernten Geräts bleiben so lange (es kann mit derselben Kennung zurückkommen)
CHARGES_ORPHAN_S = 90 * 86400


def estimate_finish(points: list[list[float]], level: float, full: float, now: float) -> tuple[float, float, float] | None:
    """
    Wann ist das Ladeziel erreicht? points: [[Zeit, Stand], ...] der laufenden Ladung. Gibt (Zeitpunkt, Punkte pro Minute, Minuten
    der Messung) zurück oder None, wenn die Schätzung (noch) nicht verlässlich ist.
    """
    if level >= full:
        return None
    window = [p for p in points if now - p[0] <= ETA_WINDOW]
    if len(window) < 2:
        return None
    start_t, start_level = window[0]
    span = now - start_t
    rise = level - start_level
    if span < ETA_MIN_SPAN or rise < ETA_MIN_RISE:
        return None
    rate = rise / span  # Punkte pro Sekunde
    if level >= ETA_TAPER_FROM:
        seconds = (full - level) / rate
    else:
        seconds = (min(full, ETA_TAPER_FROM) - level) / rate + max(0.0, full - ETA_TAPER_FROM) / rate * ETA_TAPER_FACTOR
    if seconds > ETA_MAX:
        return None
    finish = round((now + seconds) / ETA_ROUND) * ETA_ROUND
    return finish, rate * 60, span / 60


def _mark(st: dict[str, Any]) -> tuple[dict[str, Any], int, list[float] | None]:
    """Abbild eines Eintrags, um eine Änderung zu erkennen; von den Messpunkten genügen Zahl und letzter Punkt (sie wachsen nur hinten)."""
    pts = st.get("pts")
    return {k: v for k, v in st.items() if k != "pts"}, -1 if pts is None else len(pts), list(pts[-1]) if pts else None


def _thin(pts: list[list[float]], now: float) -> None:
    """
    Höchstens ETA_POINTS_MAX Messpunkte (seit 2.204.1): statt der ältesten fällt jeder zweite Punkt vor dem Fenster der Restzeit weg. Der erste
    Punkt (Beginn der Ladung) bleibt, sonst begänne die aufgezeichnete Ladung bei Sensoren mit Nachkommastellen zu spät; die Punkte im Fenster
    der Restzeit bleiben vollständig.
    """
    if len(pts) <= ETA_POINTS_MAX:
        return
    recent = next((i for i, p in enumerate(pts) if now - p[0] <= ETA_WINDOW), len(pts))
    if recent > 2:
        # Zwischen dem ersten Punkt und dem Fenster jeden zweiten weglassen
        pts[1:recent] = pts[2:recent:2]
    if len(pts) > ETA_POINTS_MAX:
        # Mehr Punkte im Fenster als erlaubt (sehr häufige Meldungen): den ältesten nach dem Beginn weglassen
        del pts[1 : len(pts) - ETA_POINTS_MAX + 1]


def thin_points(pts: list[list[float]], keep: int = CHARGE_POINTS_KEEP) -> list[list[float]]:
    """Höchstens `keep` Punkte, gleichmässig verteilt; der erste und der letzte bleiben (die Kurve behält ihre Form, Anfang und Ende stimmen)."""
    if len(pts) <= keep or keep < 2:
        return [list(p) for p in pts]
    last = len(pts) - 1
    idx = sorted({round(i * last / (keep - 1)) for i in range(keep)})
    return [list(pts[i]) for i in idx]


def is_charge(pts: list[list[float]], device_rise: float) -> bool:
    """
    Ist die Kurve [[Zeit, Stand], ...] eine Ladung (und kein Rauschen, keine Temperaturschwankung, kein Batteriewechsel)? Betrachtet wird der
    Weg bis zur Spitze. Mindestens CURVE_MIN_UPS Anstiege. Unter dem "Anstieg" des Geräts: mindestens CURVE_MIN_RISE Punkte, kein Rückgang
    und mindestens CURVE_MIN_RATE Punkte pro Stunde (Temperatur ändert den Stand langsamer und hin und her). Ab dem "Anstieg" dürfen die
    Rückgänge bis CURVE_MAX_PULLBACK des Anstiegs ausmachen (Wolken beim Solarladen, Messschwankung).
    """
    if len(pts) < 2:
        return False
    peak = max(range(len(pts)), key=lambda i: (pts[i][1], -i))
    rise = pts[peak][1] - pts[0][1]
    ups = 0
    downs = 0.0
    for a, b in zip(pts[:peak], pts[1 : peak + 1]):
        if b[1] > a[1]:
            ups += 1
        elif b[1] < a[1]:
            downs += a[1] - b[1]
    if ups < CURVE_MIN_UPS or rise <= 0:
        return False
    if rise >= device_rise:
        return downs <= CURVE_MAX_PULLBACK * rise
    hours = max(pts[peak][0] - pts[0][0], 60.0) / 3600
    return rise >= CURVE_MIN_RISE and downs == 0 and rise / hours >= CURVE_MIN_RATE


def _valid_session(v: Any) -> bool:
    """Eine gespeicherte laufende Ladung nach der Ladeanzeige: Beginn und Messpunkte [Zeit, Stand] (auch noch keine)."""
    return (
        isinstance(v, dict)
        and isinstance(v.get("start"), (int, float))
        and isinstance(v.get("pts"), list)
        and all(isinstance(p, list) and len(p) == 2 and all(isinstance(x, (int, float)) for x in p) for p in v["pts"])
    )


def _valid_charge(c: Any) -> bool:
    """Eine gespeicherte Ladung: Start, Ende, Stand von bis und mindestens zwei Messpunkte [Zeit, Stand]."""
    return (
        isinstance(c, dict)
        and all(isinstance(c.get(k), (int, float)) for k in ("start", "end", "from", "to"))
        and isinstance(c.get("pts"), list)
        and len(c["pts"]) >= 2
        and all(isinstance(p, list) and len(p) == 2 and all(isinstance(x, (int, float)) for x in p) for p in c["pts"])
    )


class ChargeNotifier:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORE_KEY)
        self._saver = PeriodicSaver(self._store, self._data, SAVE_DELAY)
        # Je Gerät: tiefster Stand mit Zeitpunkt, letzter Stand, gemeldet (bis er wieder fällt).
        self._state: dict[str, dict[str, Any]] = {}
        self._level_logged: dict[str, tuple[float, bool]] = {}  # Debug-Zeile je Gerät: (Zeit, lädt)
        self._entities: dict[str, str] = {}
        self._unsub_track: CALLBACK_TYPE | None = None
        self._unsubs: list[CALLBACK_TYPE] = []
        # Live-Aktivität beim Laden (seit 2.19.0), je Gerät: tag, phase ("active", "done", "dismissed"), at (letztes
        # Senden), level (zuletzt gesendet), done_at. Wird mitgespeichert: nach einem Neustart läuft sie weiter.
        self._live: dict[str, dict[str, Any]] = {}
        # Abgeschlossene Ladungen je Gerät, die letzten CHARGES_KEEP (seit 2.204.0): {"start", "end", "from", "to", "pts": [[Zeit, Stand], ...]}
        self._charges: dict[str, list[dict[str, Any]]] = {}
        # Ladeanzeigen der beobachteten Geräte (Entität → Gerät) und laufende Ladungen nach der Ladeanzeige je Gerät: {"start", "pts"}
        # (seit 2.204.1). Für diese Geräte bestimmt die Anzeige Beginn und Ende, nicht der Verlauf des Stands.
        self._chg: dict[str, str] = {}
        self._sessions: dict[str, dict[str, Any]] = {}
        self._live_warned: set[str] = set()
        # Token der Live-Aktivitäten, die Home Assistant kennt: Tag → {Telefon: läuft ab}
        self._live_tokens: dict[str, dict[str, float]] = {}
        # Änderungen im Entitäts-Register kommen oft gebündelt (Start, Neueinbindung eines Funknetzes): die erste baut sofort neu auf, weitere
        # innert REBUILD_COOLDOWN Sekunden zusammen einmal am Ende (seit 2.204.1; vorher ein ganzer Durchlauf über alle Geräte je Ereignis)
        self._rebuilder: Debouncer[Any] = Debouncer(hass, _LOGGER, cooldown=REBUILD_COOLDOWN, immediate=True, function=self.async_rebuild)

    async def async_start(self) -> None:
        stored = await self._store.async_load() or {}
        raw = stored.get("state") if isinstance(stored, dict) else None
        if isinstance(raw, dict):
            self._state = {
                k: v for k, v in raw.items()
                if isinstance(k, str) and isinstance(v, dict) and all(isinstance(v.get(f), (int, float)) for f in ("min", "min_at", "last"))
            }
        charges = stored.get("charges") if isinstance(stored, dict) else None
        if isinstance(charges, dict):
            for dev, lst in charges.items():
                if isinstance(dev, str) and isinstance(lst, list):
                    ok = [c for c in lst if _valid_charge(c)]
                    if ok:
                        self._charges[dev] = ok[-CHARGES_KEEP:]
        sessions = stored.get("sessions") if isinstance(stored, dict) else None
        if isinstance(sessions, dict):
            self._sessions = {k: v for k, v in sessions.items() if isinstance(k, str) and _valid_session(v)}
        live = stored.get("live") if isinstance(stored, dict) else None
        if isinstance(live, dict):
            self._live = {
                k: v for k, v in live.items()
                if isinstance(k, str) and isinstance(v, dict) and isinstance(v.get("tag"), str) and v.get("phase") in ("active", "done", "dismissed")
                and isinstance(v.get("at"), (int, float)) and isinstance(v.get("level"), (int, float))
            }
        # Wegwischen: iOS (Ereignis in Core, sobald vorhanden; bis dahin siehe _live_token_gone) und Android (Benachrichtigung entfernt), beide mit dem Tag.
        self._unsubs.append(self.hass.bus.async_listen(LIVE_EVENT_DISMISSED, self._on_live_event))
        self._unsubs.append(self.hass.bus.async_listen(LIVE_EVENT_CLEARED, self._on_live_event))
        # Neue Entitäten und Geräte (Register) ändern, welche Sensoren zu beobachten sind.
        # Alle überwachten Geräte mit Batterie werden beobachtet (für "lädt gerade" im Panel);
        # die Meldung bei "voll" geht nur an die eingeschalteten.
        self._unsubs.append(self.hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, self._on_registry))
        # Ladung beendet (seit 1.40.0): ein gleichbleibender Stand löst kein Ereignis aus, darum ein Termin jede Minute.
        self._unsubs.append(async_track_time_interval(self.hass, self._on_tick, timedelta(minutes=1)))
        await self.async_rebuild()

    @callback
    def _on_registry(self, _event: Event) -> None:
        self._rebuilder.async_schedule_call()

    @callback
    def async_schedule_rebuild(self) -> None:
        """Die Überwachung eines Geräts hat sich geändert (Pause, "Ausgefallen nach"): bald neu bestimmen, was beobachtet wird."""
        self._rebuilder.async_schedule_call()

    @staticmethod
    def enabled(opts: dict[str, Any], hass: HomeAssistant, device: dr.DeviceEntry) -> bool:
        """Lademeldung für ein Gerät: Wahl am Gerät, sonst die Integration."""
        if not opts[CONF_NOTIFY_CHARGE]:
            return False
        own = device_settings(hass).get("charge", {}).get(device.id)
        if own is not None:
            return bool(own)
        domain = primary_domain(hass, device)
        return bool(listed(opts[CONF_CHARGE_INTEGRATIONS], domain))

    @staticmethod
    def known_rechargeable(opts: dict[str, Any], hass: HomeAssistant, device: dr.DeviceEntry) -> bool:
        """
        Weiss das Panel, dass das Gerät geladen wird (seit 2.203.1)? Ja, wenn die Lademeldung für es gilt, wenn sie am Gerät ausdrücklich
        eingeschaltet ist (auch bei ausgeschaltetem globalem Schalter) oder wenn die Live-Aktivität für es an ist: Wer sie einschaltet,
        sagt damit, dass das Gerät wiederaufladbar ist (wie in _is_charging). Vorher zählte nur die Lademeldung mit globalem Schalter.
        """
        if ChargeNotifier.enabled(opts, hass, device):
            return True
        if device_settings(hass).get("charge", {}).get(device.id) is True:
            return True
        return bool(device_charge_opts(hass, opts, device.id).get(CONF_CHARGE_LIVE))

    @staticmethod
    def rechargeable(opts: dict[str, Any], hass: HomeAssistant, device: dr.DeviceEntry) -> bool:
        """
        Ist das ein Gerät, das geladen wird (nicht: dessen Batterie gewechselt wird)? Ja, wenn die Lademeldung für es an
        ist oder es eine eigene Ladeanzeige hat (Binärsensor battery_charging, Batteriestatus der Companion-App). Seit 2.33.0
        (Wunsch des Nutzers): Das Fenster "Batterie" und die KI-Einschätzung nennen einen Anstieg dann "Laden" und
        nicht "Wechsel", auch ohne Lademeldung. Ohne beides kann das Panel Laden und Wechsel nicht unterscheiden.
        """
        if ChargeNotifier.known_rechargeable(opts, hass, device):
            return True
        return charging_entity(hass, er.async_entries_for_device(er.async_get(hass), device.id)) is not None

    async def async_rebuild(self) -> None:
        """Beobachtete Batteriesensoren neu bestimmen (Optionen, Gerät, Register)."""
        hass = self.hass
        opts = effective(hass)
        wanted: dict[str, str] = {}
        chg: dict[str, str] = {}
        # Bei mehreren Batterien bleibt es beim einmal gewählten Sensor: Ein Wechsel zum gerade tieferen sähe wie ein Anstieg oder Abfall aus
        watched = {dev: entity_id for entity_id, dev in self._entities.items()}
        for device, entries in monitored_devices(hass, opts):
            if (entity_id := watched.get(device.id)) is None or not is_battery_sensor(hass, entries, entity_id):
                entity_id = battery_entity(hass, entries)
            if entity_id is not None:
                wanted[entity_id] = device.id
                if (indicator := charging_entity(hass, entries)) is not None:
                    chg[indicator] = device.id
        if wanted == self._entities and chg == self._chg and self._unsub_track is not None:
            return
        if wanted != self._entities:
            activity.record(hass, "info", "charge", "charge_watch", count=len(wanted))
        if self._unsub_track is not None:
            self._unsub_track()
            self._unsub_track = None
        self._entities = wanted
        self._chg = chg
        # Nicht mehr beobachtete Geräte vergessen; neue mit dem jetzigen Stand beginnen (ohne Meldung).
        keep = set(wanted.values())
        self._state = {d: s for d, s in self._state.items() if d in keep}
        self._sessions = {d: s for d, s in self._sessions.items() if d in set(chg.values())}
        now = time.time()
        for entity_id, dev in wanted.items():
            if dev not in self._state and (level := battery_guard(hass).level(entity_id, hass.states.get(entity_id))) is not None:
                self._state[dev] = {"min": level, "min_at": now, "last": level, "done": level >= device_charge_opts(hass, opts, dev)[CONF_CHARGE_FULL]}
        # Lädt ein Gerät mit Ladeanzeige schon (Einrichten, erster Start): ab jetzt aufzeichnen
        for indicator, dev in chg.items():
            state = hass.states.get(indicator)
            if dev not in self._sessions and state is not None and state.state in CHARGING_ON:
                self._session_start(dev, now)
            elif dev in self._sessions and state is not None and state.state in CHARGING_OFF:
                # Während des Neustarts abgesteckt: die gespeicherte Ladung hier beenden, sonst verschmilzt sie mit der nächsten
                self._on_indicator(dev, state, now)
        # Ladungen von Geräten, die es seit CHARGES_ORPHAN_S nicht mehr gibt (Home Assistant kann ein Gerät mit derselben Kennung zurückholen)
        registry = dr.async_get(hass)
        for dev in [d for d, lst in self._charges.items() if registry.async_get(d) is None and (not lst or now - lst[-1]["end"] > CHARGES_ORPHAN_S)]:
            del self._charges[dev]
        if wanted:
            self._unsub_track = async_track_state_change_event(hass, [*wanted, *chg], self._on_state)
        self._save()

    def _session_start(self, dev: str, now: float) -> None:
        level = (self._state.get(dev) or {}).get("last")
        self._sessions[dev] = {"start": now, "pts": [[now, level]] if level is not None else []}

    @callback
    def _on_indicator(self, dev: str, state: Any, now: float) -> None:
        """Die Ladeanzeige des Geräts hat gewechselt: Ladung beginnt oder endet (unbekannt und nicht verfügbar ändern nichts)."""
        if state is None or state.state not in (*CHARGING_ON, *CHARGING_OFF):
            return
        session = self._sessions.get(dev)
        if state.state in CHARGING_ON:
            if session is None:
                self._session_start(dev, now)
                self._save()
            return
        if session is None:
            return
        del self._sessions[dev]
        pts = session["pts"]
        level = (self._state.get(dev) or {}).get("last")
        if level is not None and (not pts or pts[-1][1] != level):
            pts.append([now, level])
        if self._may_record(dev) and len(pts) >= 2 and max(p[1] for p in pts) - pts[0][1] >= ENTITY_MIN_RISE and now - session["start"] >= ENTITY_MIN_SECONDS:
            self._store_charge(dev, {"start": session["start"], "end": now, "from": pts[0][1], "to": max(p[1] for p in pts), "pts": [list(p) for p in pts]})
        self._save()

    @callback
    def _on_state(self, event: Event) -> None:
        if (indicator_dev := self._chg.get(event.data["entity_id"])) is not None:
            self._on_indicator(indicator_dev, event.data.get("new_state"), time.time())
            return
        dev = self._entities.get(event.data["entity_id"])
        # Glaubwürdiger Stand (seit 2.43.0): ein Messfehler (76 % - 2 % - 68 %) soll weder Tiefpunkt noch "lädt" verfälschen
        level = battery_guard(self.hass).level(event.data["entity_id"], event.data.get("new_state"))
        if dev is None or level is None:
            return
        opts = effective(self.hass)
        # Eigenes "Voll ab" und eigener Anstieg des Geräts (seit 1.35.0) gelten für die Erkennung wie für den Push.
        copts = device_charge_opts(self.hass, opts, dev)
        now = time.time()
        was = self.charging(dev, now, copts) is not None
        before = (self._state.get(dev) or {}).get("last")
        done = self.step(dev, level, now, copts)
        if (session := self._sessions.get(dev)) is not None:
            pts = session["pts"]
            if not pts or pts[-1][1] != level:
                pts.append([now, level])
                _thin(pts, now)
                self._save()  # step() speichert nur bei geändertem Stand
        self._live_eval(dev, now)
        device = dr.async_get(self.hass).async_get(dev)
        name = (device.name_by_user or device.name or dev) if device is not None else dev
        st = self._state.get(dev) or {}
        low = round(st.get("min", level))
        hass = self.hass
        # Nur bei geändertem Stand: Wiederverbindungen (Matter, Eve) melden viele Geräte zugleich mit gleichem Wert und füllten das Protokoll (seit 2.43.0)
        # Seit 2.205.0 höchstens alle 10 Minuten je Gerät, dazu bei jedem Wechsel zwischen "lädt" und "lädt nicht": Sensoren mit Rauschen und Saugroboter
        # (ein Wert je Minute) machten den grössten Teil des Protokolls aus und verdrängten die übrigen Einträge
        now_charging = self.charging(dev, now, copts) is not None
        last_log = self._level_logged.get(dev)
        if (before is None or round(before) != round(level)) and (
            last_log is None or now - last_log[0] >= LEVEL_LOG_SECONDS or last_log[1] != now_charging
        ):
            self._level_logged[dev] = (now, now_charging)
            activity.record(hass, "debug", "charge", "charge_level", name, dev, level=round(level), low=low, full=copts[CONF_CHARGE_FULL], rise=copts[CONF_CHARGE_RISE])
        if not was and done is None and self.charging(dev, now, copts) is not None:
            activity.record(hass, "info", "charge", "charge_started", name, dev, level=round(level), low=low, rise=copts[CONF_CHARGE_RISE])
        if done is None:
            return
        if device is None or not self.enabled(opts, hass, device):
            activity.record(hass, "info", "charge", "charge_full_off", name, dev, level=round(done["level"]), full=copts[CONF_CHARGE_FULL])
            return
        if notify_target(opts, "charge") == NOTIFY_NONE:
            activity.record(hass, "warning", "charge", "charge_no_target", name, dev, level=round(done["level"]))
            return
        if done["seconds"] is not None:
            how = activity.text(hass, "charge_how_rise", start=round(done["start"]), duration=push.duration(hass, done["seconds"]))
        else:
            how = activity.text(hass, "charge_how_jump", start=round(done["start"]))
        activity.record(hass, "info", "charge", "charge_full_sent", name, dev, level=round(done["level"]), full=copts[CONF_CHARGE_FULL], how=how)
        hass.async_create_task(self._async_push(dev, done))

    def step(self, dev: str, level: float, now: float, opts: dict[str, Any]) -> dict[str, Any] | None:
        """
        Neuen Stand verarbeiten. Gibt bei "voll geladen" {"level", "start", "seconds"} zurück
        (start/seconds None bei der Ersatzregel), sonst None.
        """
        full = opts[CONF_CHARGE_FULL]
        rise = opts[CONF_CHARGE_RISE]
        st = self._state.get(dev)
        if st is None:
            self._state[dev] = {"min": level, "min_at": now, "last": level, "peak": level, "done": level >= full, **({} if level >= full else {"pts": [[now, level]]})}
            self._save()
            return None
        before = _mark(st)
        prev = st["last"]
        st["last"] = level
        if level > prev:
            # Steigt der Stand wieder, gilt die Ladung als fortgesetzt ("beendet" fällt weg).
            st["up_at"] = now
            st.pop("stopped", None)
        result: dict[str, Any] | None = None
        if st.get("done"):
            # Wieder scharf, wenn der Stand deutlich unter "voll" fällt (Entladen oder Batteriewechsel).
            if level < full - CHARGE_REARM:
                # Auch die Spitze neu: sonst hielte der nächste Anstieg die alte Spitze ("voll") für den Massstab und gälte als Entladen
                st.update(done=False, min=level, min_at=now, peak=level)
        else:
            if level < st["min"]:
                self._record_charge(dev, st, now, rise)
                st["min"], st["min_at"], st["peak"] = level, now, level
            st["peak"] = max(st.get("peak", st["min"]), level)
            if level <= st["peak"] - CHARGE_DROP:
                # Entladen: der Tiefpunkt beginnt neu (sonst bliebe "lädt" nach einem Rückgang stehen).
                self._record_charge(dev, st, now, rise)
                st.update(min=level, min_at=now, peak=level)
            charging = level - st["min"] >= rise
            # Ersatzregel nur bei einem Sprung von mehr als 10 Punkten (sonst zählte bei "Voll ab" 80 jeder Schritt 79 → 80).
            if level >= full and (charging or (prev < min(CHARGE_JUMP_FROM, full - 10))):
                st["done"] = True
                if charging:
                    result = {"level": level, "start": st["min"], "seconds": max(0.0, now - st["min_at"])}
                else:
                    result = {"level": level, "start": prev, "seconds": None}
        # Messpunkte der laufenden Ladung für die Restzeit im Panel (seit 2.202.0); eine neue Ladung (neuer Tiefpunkt) beginnt neu, nach "voll" entfallen sie
        # (die Ladung ist dann in self._charges festgehalten, seit 2.204.0)
        if st.get("done"):
            if result is not None:
                pts = st.setdefault("pts", [])
                if not pts or pts[-1][1] != level:
                    pts.append([now, level])
                self._record_charge(dev, st, now, rise)
            st.pop("pts", None)
        else:
            pts = st.setdefault("pts", [])
            if st["min_at"] == now:
                pts.clear()
            if not pts or pts[-1][1] != level:
                pts.append([now, level])
                _thin(pts, now)
        # Nur bei einer Änderung: manche Sensoren melden alle paar Sekunden denselben Stand, und jedes Schreiben betrifft die ganze Datei
        if _mark(st) != before:
            self._save(soon=result is not None)
        return result

    def _record_charge(self, dev: str, st: dict[str, Any], now: float, rise: float | None = None) -> None:
        """
        Die laufende Ladung nach dem Stand festhalten (seit 2.204.0), wenn sie endet: voll, Stillstand oder Entladen. Gespeichert werden die
        Messpunkte, wenn die Kurve eine Ladung ist (is_charge, seit 2.204.1; rise: "Anstieg" des Geräts). Geräte mit Ladeanzeige zeichnet
        _on_indicator auf. Dieselbe Ladung (gleicher Start) ersetzt ihren früheren Eintrag (zum Beispiel nach "beendet", wenn sie weitergeht).
        """
        # Meldet die Ladeanzeige etwas, zeichnet sie auf; eine stumme (unbekannt, nicht verfügbar) lässt den Verlauf des Stands entscheiden
        if any(d == dev and (s := self.hass.states.get(e)) is not None and s.state in (*CHARGING_ON, *CHARGING_OFF) for e, d in self._chg.items()):
            return
        # Nur Geräte, die das Panel als ladefähig kennt oder bei denen es der Nutzer einschaltet (seit 2.206.0, Wahl am Gerät seit 2.207.0): Sensoren mit Messrauschen (Temperatur, Kühlschrank) liefern Kurven, die
        # allein am Stand nicht von einer Ladung zu trennen sind, und füllten die Plätze still; das Fenster zeigt sie nur bei ladefähigen Geräten
        if not self._may_record(dev):
            return
        pts = st.get("pts") or []
        if not is_charge(pts, DEFAULT_CHARGE_RISE if rise is None else rise):
            return
        self._store_charge(dev, {
            "start": pts[0][0],
            "end": max(p[0] for p in pts) if st.get("up_at") is None else min(float(st["up_at"]), now),
            "from": pts[0][1],
            "to": max(p[1] for p in pts),
            "pts": thin_points(pts),
        })

    def _may_record(self, dev: str) -> bool:
        """
        Ladungen des Geräts aufzeichnen? Nach der Wahl am Gerät (seit 2.207.0): ein = immer, aus = nie, automatisch = wenn das Panel das Gerät als
        ladefähig kennt (Lademeldung, Ladeanzeige oder Live-Aktivität).
        """
        mode = device_settings(self.hass).get("charge_rec", {}).get(dev)
        if mode is not None:
            return bool(mode)
        device = dr.async_get(self.hass).async_get(dev)
        return device is not None and self.rechargeable(effective(self.hass), self.hass, device)

    def _store_charge(self, dev: str, rec: dict[str, Any]) -> None:
        lst = self._charges.setdefault(dev, [])
        lst[:] = [c for c in lst if c["start"] != rec["start"]]
        lst.append(rec)
        lst.sort(key=lambda c: c["start"])
        del lst[:-CHARGES_KEEP]
        self._save(soon=True)

    def charges_info(self, dev: str) -> tuple[int, float | None]:
        """Zahl der aufgezeichneten Ladungen und Ende der letzten (für die Kachel "Ladungen")."""
        lst = self._charges.get(dev) or []
        return len(lst), (lst[-1]["end"] if lst else None)

    def charges_view(self, dev: str, wh: float | None) -> list[dict[str, Any]]:
        """
        Die aufgezeichneten Ladungen des Geräts, neueste zuerst, für das Fenster "Ladungen": Kurve (Sekunden ab Start, Stand), mit Kapazität
        auch die Leistung ins Akku in Watt (über ein Fenster von POWER_WINDOW Sekunden geglättet, nicht von Punkt zu Punkt), Durchschnitt
        und Spitze. Alles Schätzungen.
        """
        out: list[dict[str, Any]] = []
        for c in reversed(self._charges.get(dev) or []):
            pts = c["pts"]
            t0 = pts[0][0]
            curve = [[round(p[0] - t0), p[1]] for p in pts]
            watts: list[float | None] | None = None
            avg = peak = None
            if wh:
                watts = [None]
                for i in range(1, len(pts)):
                    j = next((k for k in range(i) if pts[i][0] - pts[k][0] <= POWER_WINDOW), i - 1)
                    dt = pts[i][0] - pts[j][0]
                    watts.append(round(max(0.0, (pts[i][1] - pts[j][1]) / 100 * wh * 3600 / dt), 1) if dt > 0 else None)
                dur = pts[-1][0] - t0
                avg = round((pts[-1][1] - pts[0][1]) / 100 * wh * 3600 / dur, 1) if dur > 0 else None
                real = [w for w in watts if w is not None]
                peak = max(real) if real else None
            out.append(
                {
                    "start": c["start"],
                    "end": c["end"],
                    "minutes": max(1, round((pts[-1][0] - t0) / 60)),
                    "from": round(c["from"]),
                    "to": round(c["to"]),
                    "pts": curve,
                    "watts": watts,
                    "avg_w": avg,
                    "peak_w": peak,
                }
            )
        return out

    @callback
    def _on_tick(self, _now: Any) -> None:
        self.last_tick = time.time()  # Lebenszeichen für die Status-App (status.py)
        self.check_stalls(time.time())
        self.live_check()

    def check_stalls(self, now: float) -> list[str]:
        """
        Ladung beendet (seit 1.40.0): Geräte, die nach dem Stand laden, deren Stand aber seit "beendet nach"
        Minuten unverändert ist (Ladelimit, Ladegerät abgezogen, Gerät voll unter "Voll ab"). Nur Geräte mit
        eingeschalteter Lademeldung, nur ohne eigene Ladeanzeige (die sagt es selbst). Gibt die Geräte-IDs zurück.
        """
        hass = self.hass
        opts = effective(hass)
        registry = dr.async_get(hass)
        ereg = er.async_get(hass)
        stopped: list[str] = []
        for dev, st in self._state.items():
            if st.get("done") or st.get("stopped"):
                continue
            device = registry.async_get(dev)
            if device is None or charging_entity(hass, er.async_entries_for_device(ereg, dev)):
                continue
            # "Ladung beendet nach" und der Push dazu: Gerät, sonst Integration, sonst global (seit 1.41.0).
            copts = device_charge_opts(hass, opts, dev)
            push_on = self.enabled(opts, hass, device)
            # Auch mit nur der Live-Aktivität (2.19.0) muss "beendet" erkannt werden, sonst bliebe sie nach dem Abziehen stehen
            if not push_on and not copts[CONF_CHARGE_LIVE]:
                continue
            if now - st.get("up_at", now) < copts[CONF_CHARGE_STALL] * 60:
                continue
            # Nur wer jetzt nach dem Stand lädt (vor dem Merker "beendet"), sonst gäbe es nichts zu beenden.
            if self.charging(dev, now, copts) is None:
                continue
            st["stopped"] = True
            self._record_charge(dev, st, now, copts[CONF_CHARGE_RISE])
            stopped.append(dev)
            if not push_on:
                continue
            name = device.name_by_user or device.name or dev
            args = {"level": round(st["last"]), "minutes": copts[CONF_CHARGE_STALL], "full": copts[CONF_CHARGE_FULL]}
            if notify_target(opts, "charge") == NOTIFY_NONE:
                activity.record(hass, "info", "charge", "charge_stopped_no_target", name, dev, **args)
            elif not copts[CONF_NOTIFY_CHARGE_STOP]:
                activity.record(hass, "info", "charge", "charge_stopped_push_off", name, dev, **args)
            else:
                activity.record(hass, "info", "charge", "charge_stopped_sent", name, dev, **args)
                hass.async_create_task(self._async_push_stop(dev, dict(st), copts[CONF_CHARGE_STALL]))
        if stopped:
            self._save()
        return stopped

    def charging(self, dev: str, now: float, opts: dict[str, Any]) -> dict[str, Any] | None:
        """
        Lädt das Gerät jetzt, nach dem Stand: Anstieg erkannt, noch nicht voll, zuletzt gestiegen.
        Gibt Stand, Start und Zeitpunkt des Tiefpunkts zurück, sonst None.
        """
        st = self._state.get(dev)
        if not st or st.get("done") or st.get("stopped"):
            return None
        if st["last"] - st["min"] < opts[CONF_CHARGE_RISE] or st["last"] >= opts[CONF_CHARGE_FULL]:
            return None
        up = st.get("up_at")
        if up is None or now - up > CHARGE_STALE:
            return None
        return {"level": st["last"], "from": st["min"], "since": st["min_at"], "full": opts[CONF_CHARGE_FULL], "source": "level", **self._eta(st, opts[CONF_CHARGE_FULL], now)}

    @staticmethod
    def _eta(st: dict[str, Any] | None, full: float, now: float) -> dict[str, Any]:
        """Restzeit der laufenden Ladung (gleiche Schätzung wie die Live-Aktivität): {"eta": Zeitpunkt, "rate": Punkte pro Minute}; leer, solange sie nicht trägt."""
        pts = st.get("pts") if st else None
        est = estimate_finish(pts, st["last"], full, now) if pts and st else None
        return {"eta": est[0], "rate": est[1]} if est else {"eta": None, "rate": None}

    def charging_of(self, device: dr.DeviceEntry, entries: list[er.RegistryEntry], now: float, opts: dict[str, Any]) -> dict[str, Any] | None:
        """
        "Lädt gerade" für Liste und Popup: die Ladeanzeige des Geräts, wenn es eine hat und sie
        etwas meldet (sie gilt dann allein), sonst die Erkennung am Stand, und die nur, wenn die
        Lademeldung für das Gerät eingeschaltet ist: Das ist die Erklärung "wiederaufladbar".
        Ohne sie liesse sich ein Schwanken des Stands (Knopfzelle im Kühlschrank, Batteriewechsel)
        nicht von Laden unterscheiden.
        """
        entity_id = charging_entity(self.hass, entries)
        state = self.hass.states.get(entity_id) if entity_id else None
        if state is not None and state.state not in ("unknown", "unavailable"):
            if state.state not in ("on", "charging"):
                return None
            st = self._state.get(device.id)
            full = device_charge_opts(self.hass, opts, device.id)[CONF_CHARGE_FULL]
            return {"level": st["last"] if st else None, "from": None, "since": state.last_changed.timestamp(), "full": full, "source": "entity", **self._eta(st, full, now)}
        if not self.known_rechargeable(opts, self.hass, device):
            return None
        return self.charging(device.id, now, device_charge_opts(self.hass, opts, device.id))

    # -- Live-Aktivität beim Laden (seit 2.19.0) ---------------------------------------

    def _is_charging(self, device: dr.DeviceEntry, now: float, copts: dict[str, Any]) -> bool:
        """
        Lädt das Gerät jetzt: die Ladeanzeige, wenn es eine hat und sie etwas meldet, sonst der Anstieg des Stands. Anders als
        bei "lädt" im Panel kommt es hier nicht auf die Lademeldung an: Wer die Live-Aktivität einschaltet, sagt damit,
        dass das Gerät wiederaufladbar ist.
        """
        entries = er.async_entries_for_device(er.async_get(self.hass), device.id)
        entity_id = charging_entity(self.hass, entries)
        state = self.hass.states.get(entity_id) if entity_id else None
        if state is not None and state.state not in ("unknown", "unavailable"):
            return state.state in ("on", "charging")
        return self.charging(device.id, now, copts) is not None

    @callback
    def live_check(self) -> None:
        """Alle Geräte neu beurteilen: jede Minute und nach einer geänderten Einstellung."""
        now = time.time()
        opts = effective(self.hass)  # einmal für alle: je Gerät neu gerechnet war das der grösste Teil der Arbeit
        for dev in {*self._state, *self._live}:
            self._live_eval(dev, now, opts)

    def _live_eval(self, dev: str, now: float, opts: dict[str, Any] | None = None) -> None:
        """
        Eine Live-Aktivität starten, aktualisieren oder beenden. Stille Updates höchstens alle LIVE_INTERVAL Sekunden und nur
        bei neuem Prozentwert (sonst vibriert das Telefon bei jedem Aktualisieren). Ziel ist das "Voll ab" des Geräts.
        """
        hass = self.hass
        opts = opts if opts is not None else effective(hass)
        device = dr.async_get(hass).async_get(dev)
        live = self._live.get(dev)
        copts = device_charge_opts(hass, opts, dev) if device is not None else None
        enabled = copts is not None and bool(copts[CONF_CHARGE_LIVE])
        st = self._state.get(dev)
        if live is None:
            if not enabled or st is None or device is None or copts is None:
                return
            if st["last"] >= copts[CONF_CHARGE_FULL] or not self._is_charging(device, now, copts):
                self._live_warned.discard(dev)
                return
            name = device.name_by_user or device.name or dev
            if notify_target(opts, "charge") == NOTIFY_NONE:
                if dev not in self._live_warned:
                    self._live_warned.add(dev)
                    activity.record(hass, "warning", "charge", "charge_live_no_target", name, dev, level=round(st["last"]))
                return
            # Messpunkte der Ladung für die Schätzung: der Tiefpunkt zu Beginn und der jetzige Stand
            points = [[st["min_at"], st["min"]]] if st.get("min_at", now) < now and st["min"] < st["last"] else []
            self._live[dev] = {"tag": f"{DOMAIN}_live_{dev}", "phase": "active", "at": now, "level": st["last"], "done_at": None, "target": notify_target(opts, "charge"), "pts": [*points, [now, st["last"]]]}
            self._save(soon=True)
            activity.record(hass, "info", "charge", "charge_live_start", name, dev, level=round(st["last"]), full=copts[CONF_CHARGE_FULL])
            self._live_send(dev, update=False)
            return
        if live["phase"] == "active" and live.setdefault("target", notify_target(opts, "charge")) != notify_target(opts, "charge"):
            # Anderes Ziel: am bisherigen Handy beenden, sonst steht dort weiter "lädt"; der nächste Durchlauf startet sie am neuen
            self._live_end(dev, "charge_live_why_target")
            return
        if not enabled or device is None or copts is None:
            self._live_end(dev, "charge_live_why_off", clear=live["phase"] != "dismissed")
            return
        full = copts[CONF_CHARGE_FULL]
        level = st["last"] if st else live["level"]
        phase = live["phase"]
        if phase == "dismissed":
            # Weggewischt: für diese Ladung kommt nichts mehr; erst wenn sie vorbei ist, gilt die nächste wieder
            if level >= full or not self._is_charging(device, now, copts):
                self._live.pop(dev, None)
                self._save(soon=True)
            return
        if phase == "active" and self._live_token_gone(live, now):
            self._live_dismissed(dev, live)
            return
        if phase == "done":
            if now - (live.get("done_at") or now) >= LIVE_KEEP:
                self._live_end(dev, "charge_live_why_done")
            return
        if level >= full:
            live.update(phase="done", done_at=now, level=level, at=now)
            self._save(soon=True)
            name = device.name_by_user or device.name or dev
            activity.record(hass, "info", "charge", "charge_live_done", name, dev, full=full, minutes=LIVE_KEEP // 60)
            self._live_send(dev, update=True, done=True)
            return
        if not self._is_charging(device, now, copts):
            self._live_end(dev, "charge_live_why_stopped")
            return
        pts = live.setdefault("pts", [])
        if not pts or pts[-1][1] != level:
            pts.append([now, level])
            del pts[:-ETA_POINTS_MAX]
        if now - live["at"] >= LIVE_INTERVAL and round(level) != round(live["level"]):
            live.update(at=now, level=level)
            self._save(soon=True)
            self._live_send(dev, update=True)

    def _live_token_gone(self, live: dict[str, Any], now: float) -> bool:
        """
        Auf dem iPhone weggewischt (seit 2.268.0)? Home Assistant meldet das bis heute nicht als Ereignis (Pull Request home-assistant/core#183255,
        offen), entfernt aber den Token der Live-Aktivität. War er bekannt und fehlt er, bevor er abgelaufen ist, hat ihn jemand weggewischt;
        das nächste Update würde sie sonst neu starten. Nur im Speicher: nach einem Neustart zählt, was dann bekannt ist.
        """
        tokens = live_activity_tokens(self.hass, live["tag"])
        seen = self._live_tokens.setdefault(live["tag"], {})
        gone = any(phone not in tokens and expires > now for phone, expires in seen.items())
        self._live_tokens[live["tag"]] = tokens
        return gone

    def _live_end(self, dev: str, why: str, clear: bool = True) -> None:
        """Live-Aktivität beenden: Eintrag zuerst weg (ein Ereignis auf unser eigenes Beenden gilt dann nicht als Wegwischen), dann clear_notification."""
        live = self._live.pop(dev, None)
        if live is None:
            return
        self._live_tokens.pop(live["tag"], None)
        self._live_warned.discard(dev)
        self._save(soon=True)
        hass = self.hass
        device = dr.async_get(hass).async_get(dev)
        name = (device.name_by_user or device.name or dev) if device is not None else dev
        activity.record(hass, "info", "charge", "charge_live_end", name, dev, reason=activity.text(hass, why))
        if clear:
            hass.async_create_task(push.async_live_clear(hass, live.get("target") or notify_target(effective(hass), "charge"), live["tag"]))

    def _live_send(self, dev: str, *, update: bool, done: bool = False) -> None:
        """
        Start oder Update senden. Daten für iOS (Live-Aktivität) und Android (Live-Update) zugleich: live_update, tag, progress
        und progress_max, Symbol, kurzer Text. Updates sind auf iOS "silent" (nur der Start darf melden) und auf Android
        "alert_once".
        """
        hass = self.hass
        opts = effective(hass)
        device = dr.async_get(hass).async_get(dev)
        live = self._live.get(dev)
        st = self._state.get(dev)
        if device is None or live is None or st is None:
            return
        full = int(device_charge_opts(hass, opts, dev)[CONF_CHARGE_FULL])
        level = int(round(full if done else min(live["level"], full)))
        name = device.name_by_user or device.name or dev
        url = push.device_url(opts[CONF_NOTIFY_CLICK], dev)
        data: dict[str, Any] = {
            "tag": live["tag"],
            "live_update": True,
            "progress": level,
            "progress_max": full,
            "notification_icon": "mdi:battery-check" if done else "mdi:battery-charging",
            "critical_text": f"{level} %",
            "url": url,
            "clickAction": url,
            "alert_once": True,
        }
        if update:
            data["silent"] = True
        if done:
            title = push.title(hass, opts, "charge", "charge_live_done_title", name=name)
            message = push.text(hass, "charge_live_done", full=full)
        else:
            title = push.title(hass, opts, "charge", "charge_live_title", name=name)
            message = push.text(hass, "charge_live_progress", level=level, full=full)
            # Schätzung "fertig gegen 14:35" davor, sobald sie verlässlich ist (mit dem nächsten Update, kein eigener Takt)
            now = time.time()
            if (eta := estimate_finish(live.get("pts") or [], st["last"], full, now)) is not None:
                finish, rate, minutes = eta
                local = dt_util.as_local(dt_util.utc_from_timestamp(finish))
                clock = local.strftime("%H:%M")
                tomorrow = local.date() != dt_util.as_local(dt_util.utc_from_timestamp(now)).date()
                text = push.text(hass, "charge_live_eta_tomorrow" if tomorrow else "charge_live_eta", time=clock)
                message = push.text(hass, "charge_live_progress_eta", eta=text, level=level, full=full)
                activity.record(hass, "debug", "charge", "charge_live_eta", name, dev, rate=round(rate, 2), minutes=round(minutes), level=round(st["last"]), full=full, time=clock)
        hass.async_create_task(push.async_live(hass, live.get("target") or notify_target(opts, "charge"), name, title, message, data))

    @callback
    def _on_live_event(self, event: Event) -> None:
        """
        Der Nutzer hat die Live-Aktivität weggewischt: für diese Ladung kommen keine Updates mehr (sonst startete jedes Update
        sie neu, auf iOS mit Alarm). iOS: Ereignis von Core (Pull Request home-assistant/core#183255, noch nicht in jeder
        Version), Android: mobile_app_notification_cleared. Beide tragen den Tag. Nicht unterscheidbar ist, welches Telefon
        einer Gruppe es war; das Ziel gilt als Ganzes.
        """
        data = event.data
        tag = data.get("tag")
        if not isinstance(tag, str):
            inner = data.get("data")
            tag = inner.get("tag") if isinstance(inner, dict) else None
        if not isinstance(tag, str):
            return
        now = time.time()
        for dev, live in self._live.items():
            if live["tag"] != tag or live["phase"] == "dismissed":
                continue
            # Ein Ersetzen durch unser Update kurz davor ist kein Wegwischen
            if event.event_type == LIVE_EVENT_CLEARED and now - live["at"] < 5:
                continue
            self._live_dismissed(dev, live)

    def _live_dismissed(self, dev: str, live: dict[str, Any]) -> None:
        """Weggewischt: für diese Ladung kommt nichts mehr."""
        live["phase"] = "dismissed"
        self._live_tokens.pop(live["tag"], None)
        self._save(soon=True)
        device = dr.async_get(self.hass).async_get(dev)
        name = (device.name_by_user or device.name or dev) if device is not None else dev
        activity.record(self.hass, "info", "charge", "charge_live_dismissed", name, dev, target=notify_target(effective(self.hass), "charge"))

    def _data(self) -> dict[str, Any]:
        return {"state": self._state, "live": self._live, "charges": self._charges, "sessions": self._sessions}

    def _save(self, soon: bool = False) -> None:
        """
        Laufende Stände gebündelt: Sensoren melden alle paar Sekunden, und jedes Schreiben betrifft die ganze Datei (nach einem Absturz fehlen höchstens
        zwei Minuten der Kurve). soon: was nicht verloren gehen darf (voll, abgeschlossene Ladung, Live-Aktivität).
        """
        self._saver.schedule(SAVE_SOON if soon else None)

    async def async_stop(self) -> None:
        self._rebuilder.async_cancel()
        if self._unsub_track is not None:
            self._unsub_track()
            self._unsub_track = None
        for unsub in self._unsubs:
            unsub()
        self._unsubs = []
        # Sofort schreiben: ein verzögerter Termin legte die Datei nach dem Entfernen neu an.
        await self._saver.async_save()

    def message(self, done: dict[str, Any], area: str | None) -> str:
        """"100 % · in 1 Std. 40 Min. von 22 % · Büro" (Dauer nur, wenn das Laden beobachtet wurde)."""
        hass = self.hass
        parts = [f"{round(done['level'])} %"]
        start = round(done["start"])
        if done["seconds"] is not None:
            parts.append(push.text(hass, "charge_from", duration=push.duration(hass, done["seconds"]), start=start))
        else:
            parts.append(push.text(hass, "charge_jump", start=start))
        if area:
            parts.append(area)
        return " · ".join(parts)

    async def _async_push_stop(self, dev: str, st: dict[str, Any], minutes: int) -> None:
        """Push "Ladung beendet": Stand, bisherige Ladung und wie lange er schon unverändert ist."""
        hass = self.hass
        opts = effective(hass)
        device = dr.async_get(hass).async_get(dev)
        if device is None or notify_target(opts, "charge") == NOTIFY_NONE:
            return
        area = ar.async_get(hass).async_get_area(device.area_id) if device.area_id else None
        name = device.name_by_user or device.name or dev
        parts = [f"{round(st['last'])} %", push.text(hass, "charge_from", duration=push.duration(hass, max(0.0, st.get("up_at", st["min_at"]) - st["min_at"])), start=round(st["min"]))]
        parts.append(push.text(hass, "charge_stalled", duration=push.duration(hass, minutes * 60)))
        if area:
            parts.append(area.name)
        await push.async_push(
            hass, notify_target(opts, "charge"), push.title(hass, opts, "charge_stop", "charge_stop_title", name=name), " · ".join(parts),
            push.notification_data(
                hass, f"{DOMAIN}_charge_{dev}", push.device_url(opts[CONF_NOTIFY_CLICK], dev),
                icon=await push_icon.async_integration_icon(hass, primary_domain(hass, device)),
            ),
            topic="charge", quiet={"label": name}, devices=[dev],
        )

    async def _async_push(self, dev: str, done: dict[str, Any]) -> None:
        hass = self.hass
        opts = effective(hass)
        device = dr.async_get(hass).async_get(dev)
        if device is None or notify_target(opts, "charge") == NOTIFY_NONE:
            return
        area = ar.async_get(hass).async_get_area(device.area_id) if device.area_id else None
        name = device.name_by_user or device.name or dev
        await push.async_push(
            hass, notify_target(opts, "charge"), push.title(hass, opts, "charge", "charge_title", name=name), self.message(done, area.name if area else None),
            push.notification_data(
                hass, f"{DOMAIN}_charge_{dev}", push.device_url(opts[CONF_NOTIFY_CLICK], dev),
                icon=await push_icon.async_integration_icon(hass, primary_domain(hass, device)),
            ),
            topic="charge", quiet={"label": name}, devices=[dev],
        )
