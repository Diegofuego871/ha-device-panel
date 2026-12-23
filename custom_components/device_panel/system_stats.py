"""
System-Werte für die Status-App (seit 2.68.0): CPU, Arbeitsspeicher und Festplatte von Home Assistant als Kurve.

Die Werte kommen aus Sensoren, die es in Home Assistant schon gibt, und aus dem Recorder; das Panel zeichnet nichts selbst auf.
Gefunden werden sie automatisch (über den unique_id der Sensoren, nicht über den Namen: der ist übersetzt):

- CPU und Arbeitsspeicher: die Integration "System Monitor" (Prozent, der Host), sonst die Werte von Home Assistant Core der
  Supervisor-Integration (nur der Prozess, nicht der Host: das Panel sagt es dazu).
- Festplatte: "System Monitor" in Prozent; fehlt der Prozent-Sensor, aber "belegt" (und "frei") ist da, rechnet das Panel selbst
  (belegt / (belegt + frei)); sonst "belegt" und "gesamt" des Hosts aus der Supervisor-Integration; gibt es nur einen Sensor in
  Gigabyte ohne Gegenstück, zeigt die Karte die Gigabyte statt Prozent (seit 2.70.0).

Beide Integrationen legen viele dieser Sensoren ausgeschaltet an: Sind sie nur ausgeschaltet, sagt das Panel es und schaltet sie
auf Knopfdruck ein. Wer andere Sensoren hat, wählt sie in der App (Optionen status_cpu_entity, status_ram_entity,
status_disk_entity; leer = automatisch); bei der Festplatte darf es auch ein Sensor in Gigabyte sein.

Netzwerk (seit 2.249.0): Eingang und Ausgang einer Schnittstelle von "System Monitor" als Kurve in Mbit/s. Quelle sind die Zähler
"network_in_<Schnittstelle>" und "network_out_<Schnittstelle>" (kumuliert, in HA schon eingeschaltet, mit Langzeitstatistik); das Panel
rechnet die Rate aus den Differenzen (ein Neustart des Zählers, also ein Rückgang, zählt nicht) und die Summe je Zeitraum dazu. Die fertigen
Raten-Sensoren ("throughput_*") sind standardmässig aus und nur zwischen zwei Abfragen berechnet; das Panel braucht sie nicht. Die
Schnittstelle wählt das Panel selbst (die mit dem meisten Verkehr, ohne lo, Docker, veth und Brücken) oder der Nutzer (Option status_net_interface).

Zeitraum: CPU und Arbeitsspeicher immer 24 Std., die Festplatte 24 Std., 30 Tage, 6 Monate oder 1 Jahr. Ab 30 Tagen kommt die
Langzeitstatistik des Recorders (Stundenmittel, ab 6 Monaten Tagesmittel), davor der Verlauf; ohne Statistik reicht der Verlauf nur so
weit wie die Aufbewahrung des Recorders.
"""

from __future__ import annotations

import asyncio
import logging
import math
import time
from collections.abc import Callable
from datetime import datetime
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .battery_history import _history, _value, held, thin
from .const import CONF_STATUS_CPU_ENTITY, CONF_STATUS_DISK_ENTITY, CONF_STATUS_NET_IFACE, CONF_STATUS_RAM_ENTITY, DATA_NET_PEAKS, DOMAIN
from .options_api import effective

_LOGGER = logging.getLogger(__name__)

KINDS = ("cpu", "ram", "disk")
# Die Karten der App: dazu das Netzwerk (zwei Linien, eigene Rechnung; die Meldung bei hoher Auslastung kennt es nicht)
NET = "net"
ALL_KINDS = (*KINDS, NET)
OPTION_OF = {"cpu": CONF_STATUS_CPU_ENTITY, "ram": CONF_STATUS_RAM_ENTITY, "disk": CONF_STATUS_DISK_ENTITY}
# Zeitraum in Tagen, mit denselben Schlüsseln wie der Batterie-Verlauf der Geräte; seit 2.129.0 wählt man ihn für jede der drei Kurven
# (vorher nur für die Festplatte, CPU und Arbeitsspeicher waren immer 24h)
RANGES = {"24h": 1, "7d": 7, "30d": 30, "90d": 90, "180d": 180, "365d": 365}
STATS_FROM_DAYS = 30
DAILY_FROM_DAYS = 180
# So viele Punkte zeichnet eine kleine Grafik sinnvoll
MAX_POINTS = 300
# Quellen in der Reihenfolge der Wahl: (Plattform, unique_id-Anfang, nicht mit diesem Anfang, Bezug); der Bezug sagt dem Nutzer, was gemessen wird
AUTO_SOURCES: dict[str, tuple[tuple[str, str, str, str], ...]] = {
    "cpu": (("systemmonitor", "processor_use", "", "host"), ("hassio", "home_assistant_core_cpu_percent", "", "core")),
    "ram": (("systemmonitor", "memory_use_percent", "", "host"), ("hassio", "home_assistant_core_memory_percent", "", "core")),
    "disk": (
        ("systemmonitor", "disk_use_percent", "", "host"),
        ("systemmonitor", "disk_use", "disk_use_percent", "host"),
        ("hassio", "home_assistant_host_disk_used", "", "supervisor"),
    ),
}
# Supervisor: gesamte Grösse des Hosts (der Prozentwert fehlt dort, er wird aus belegt und gesamt gerechnet)
_SUPERVISOR_USED = "home_assistant_host_disk_used"
_SUPERVISOR_TOTAL = "home_assistant_host_disk_total"
# Nur Sensoren dieser Plattformen schaltet das Panel auf Knopfdruck ein
_ENABLE_PLATFORMS = ("systemmonitor", "hassio")
# Höchstens so viele Sensoren zur Auswahl in der App (die App filtert nach Eingabe)
CANDIDATES_MAX = 2000
# Einheiten der Grössen-Sensoren (System Monitor meldet GiB), in Byte
_BYTES = {"B": 1, "kB": 1e3, "MB": 1e6, "GB": 1e9, "TB": 1e12, "KiB": 1024, "MiB": 1024**2, "GiB": 1024**3, "TiB": 1024**4}
# Zähler von System Monitor je Schnittstelle (der Anhang am unique_id nennt sie, klein und mit Unterstrich)
_NET_PREFIX = {"in": "network_in_", "out": "network_out_"}
# Schnittstellen, die nicht den Verkehr des Hosts tragen: bei der automatischen Wahl zuletzt (Brücken und virtuelle Paare von Docker)
_NET_SKIP = ("docker", "veth", "br_", "hassio", "virbr")
# Ein Abstand zwischen zwei Zählerständen über dieser Dauer (Home Assistant stand, Sensor war nicht verfügbar) zählt nicht als Verkehr
NET_MAX_GAP_S = 3 * 3600
# Aktueller Wert: Mittel der letzten Minute (System Monitor liest alle 15 Sekunden, das sind vier Abstände; ein einzelner schwankt zu stark)
NET_CURRENT_S = 60
# Die Spitze ist die höchste Rate im Mittel über eine Uhrminute (Wahl des Nutzers, 2.253.0); eine Minute zählt ab so vielen gemessenen Sekunden
NET_PEAK_WINDOW_S = 60
NET_PEAK_MIN_S = 45
# Liegt der Beginn der Messung der Spitze so viel nach dem Beginn des Zeitraums, nennt die Karte ihn ("seit ...")
NET_PEAK_SINCE_S = 2 * 3600
# Sensoren der Festplatte von System Monitor: Prozent, belegt, frei (der Anhang am unique_id nennt die Platte: "" für "/")
_DISK_KEYS = ("disk_use_percent", "disk_use", "disk_free")


def _entries(hass: HomeAssistant, platform: str, prefix: str, exclude: str = "") -> list[er.RegistryEntry]:
    """Sensoren der Plattform, deren unique_id mit prefix beginnt (und nicht mit exclude)."""
    return [
        e
        for e in er.async_get(hass).entities.values()
        if e.domain == "sensor"
        and e.platform == platform
        and e.unique_id
        and str(e.unique_id).startswith(prefix)
        and not (exclude and str(e.unique_id).startswith(exclude))
    ]


def _main(entries: list[er.RegistryEntry], prefix: str) -> er.RegistryEntry:
    """Mehrere Festplatten: die Hauptplatte ("/") hat genau diesen unique_id, die anderen hängen den Pfad an."""
    return ([e for e in entries if str(e.unique_id) == prefix] or sorted(entries, key=lambda e: str(e.unique_id)))[0]


def _state(hass: HomeAssistant, entity_id: str) -> State | None:
    """
    Zustand eines Sensors; None auch dann, wenn ihn die Integration noch nicht geladen hat. Seit Home Assistant 2026.11 steht beim Einschalten sofort
    "unavailable" da (Merkmal "restored"), früher gab es bis zum Neuladen der Integration keinen Zustand.
    """
    state = hass.states.get(entity_id)
    return None if state is not None and state.state == "unavailable" and state.attributes.get("restored") else state


def auto_entity(hass: HomeAssistant, kind: str) -> tuple[str, str] | None:
    """
    Sensor, den das Panel für die Art von selbst wählt: (entity_id, "host" | "core" | "supervisor"), sonst None. Ausgeschaltete zählen
    nicht. Sensoren mit Zustand gehen vor: Ein eben eingeschalteter Sensor hat bis zum Neuladen der Integration (etwa 30 Sekunden)
    keinen Zustand, bis dahin bleibt die Karte bei dem Sensor, der Werte hat (seit 2.70.0).
    """
    waiting: tuple[str, str] | None = None
    for platform, prefix, exclude, scope in AUTO_SOURCES[kind]:
        found = [e for e in _entries(hass, platform, prefix, exclude) if not e.disabled_by]
        live = [e for e in found if _state(hass, e.entity_id) is not None]
        if live:
            return _main(live, prefix).entity_id, scope
        if found and waiting is None:
            waiting = _main(found, prefix).entity_id, scope
    return waiting


def disk_group(hass: HomeAssistant, entity_id: str) -> dict[str, er.RegistryEntry | None] | None:
    """Prozent, belegt und frei derselben Platte, wenn der Sensor von System Monitor ist (sonst None); fehlende Sensoren sind None."""
    registry = er.async_get(hass)
    entry = registry.async_get(entity_id)
    if entry is None or entry.platform != "systemmonitor" or not entry.unique_id:
        return None
    uid = str(entry.unique_id)
    for key in _DISK_KEYS:  # "disk_use_percent" vor "disk_use": der längere Anfang gewinnt
        if uid.startswith(key):
            suffix = uid[len(key) :]
            break
    else:
        return None
    group: dict[str, er.RegistryEntry | None] = {}
    for k in _DISK_KEYS:
        other = registry.async_get_entity_id("sensor", "systemmonitor", k + suffix)
        group[k] = registry.async_get(other) if other else None
    return group


def disabled_sources(hass: HomeAssistant, kind: str, found: str | None = None) -> list[er.RegistryEntry]:
    """
    Ausgeschaltete Sensoren, die für die Art fehlen (seit 2.70.0). found = Sensor, den die Auswahl schon liefert: dann bei der
    Festplatte von System Monitor die ausgeschalteten Sensoren derselben Platte (Prozent, belegt, frei), sonst nichts. Ohne Fund alle
    Sensoren der ersten Quelle, bei der es welche gibt (System Monitor vor Supervisor).
    """
    registry = er.async_get(hass)
    if found:
        entry = registry.async_get(found)
        if kind == "disk" and entry is not None and entry.platform == "hassio" and str(entry.unique_id) == _SUPERVISOR_USED:
            total_id = registry.async_get_entity_id("sensor", "hassio", _SUPERVISOR_TOTAL)
            total = registry.async_get(total_id) if total_id else None
            return [total] if total is not None and total.disabled_by else []
        group = disk_group(hass, found) if kind == "disk" else None
        return [e for e in (group or {}).values() if e is not None and e.disabled_by]
    for platform, prefix, exclude, _scope in AUTO_SOURCES[kind]:
        entries = _entries(hass, platform, prefix, exclude)
        if not entries:
            continue
        main = _main(entries, prefix)
        group = [main]
        if kind == "disk" and platform == "systemmonitor":
            group = [e for e in (disk_group(hass, main.entity_id) or {}).values() if e is not None]
        elif kind == "disk" and platform == "hassio":
            total = registry.async_get_entity_id("sensor", "hassio", _SUPERVISOR_TOTAL)
            group += [registry.async_get(total)] if total else []
        return [e for e in group if e is not None and e.disabled_by]
    return []


def candidates(hass: HomeAssistant) -> list[dict[str, str]]:
    """
    Entitäten zur Auswahl in der App (Sensor-Entitäten, nicht Geräte), nach Namen sortiert: jeder Sensor mit Zahl und Einheit. "pref"
    kennzeichnet die naheliegenden (Prozent ohne Geräteklasse, Batterie und Feuchte haben eine, und Grössen in Byte); die App zeigt
    sie zuerst, den Rest findet die Suche.
    """
    out = []
    for state in hass.states.async_all("sensor"):
        unit = str(state.attributes.get("unit_of_measurement") or "")
        try:
            float(state.state)
        except (TypeError, ValueError):
            if state.state not in ("unavailable", "unknown") or not unit:
                continue
        if not unit:
            continue
        pref = (unit == "%" and not state.attributes.get("device_class")) or unit in _BYTES
        out.append({"entity_id": state.entity_id, "name": str(state.attributes.get("friendly_name") or state.entity_id), "unit": unit, "pref": pref})
    out.sort(key=lambda c: (not c["pref"], c["name"].casefold()))
    return out[:CANDIDATES_MAX]


def _size(state: State | None) -> tuple[float, str] | None:
    """Wert und Einheit eines Grössen-Sensors (bekannte Einheit, Zahl ab 0), sonst None."""
    if state is None:
        return None
    try:
        value = float(state.state)
    except (TypeError, ValueError):
        return None
    unit = str(state.attributes.get("unit_of_measurement") or "")
    return (value, unit) if unit in _BYTES and value >= 0 and math.isfinite(value) else None


def _size_dict(used: float, free: float, total: float, unit: str) -> dict[str, Any]:
    """Grösse fürs Panel, ab 1000 bzw. 1024 in TB bzw. TiB, auf eine Nachkommastelle."""
    values = {"used": used, "free": free, "total": total}
    big = {"GiB": ("TiB", 1024), "GB": ("TB", 1000)}.get(unit)
    if big and total >= big[1]:
        unit = big[0]
        values = {k: v / big[1] for k, v in values.items()}
    return {**{k: round(max(v, 0.0), 1) for k, v in values.items()}, "unit": unit}


def _total_of(hass: HomeAssistant, entity_id: str, used: tuple[float, str]) -> float | None:
    """
    Gesamtgrösse der Platte in der Einheit des "belegt"-Sensors, wenn sich daraus ein Prozentwert rechnen lässt: bei System Monitor
    belegt + frei (beide eingeschaltet und lesbar), beim Supervisor der Sensor "gesamt". Sonst None (dann zeigt die Karte Gigabyte).
    """
    registry = er.async_get(hass)
    entry = registry.async_get(entity_id)
    if entry is None:
        return None
    if entry.platform == "systemmonitor":
        free_entry = (disk_group(hass, entity_id) or {}).get("disk_free")
        if free_entry is None or free_entry.disabled_by:
            return None
        free = _size(_state(hass, free_entry.entity_id))
        return None if free is None else used[0] + free[0] * _BYTES[free[1]] / _BYTES[used[1]]
    if entry.platform == "hassio" and str(entry.unique_id) == _SUPERVISOR_USED:
        total_id = registry.async_get_entity_id("sensor", "hassio", _SUPERVISOR_TOTAL)
        total_entry = registry.async_get(total_id) if total_id else None
        if total_entry is None or total_entry.disabled_by:
            return None
        total = _size(_state(hass, total_entry.entity_id))
        return None if total is None or total[0] <= 0 else total[0] * _BYTES[total[1]] / _BYTES[used[1]]
    return None


def disk_size(hass: HomeAssistant, entity_id: str) -> dict[str, Any] | None:
    """
    Belegt, frei und gesamt der Festplatte (seit 2.69.0) aus den Sensoren "belegt" und "frei" von System Monitor derselben Platte
    (gesamt = belegt + frei); der übergebene Sensor darf der Prozent- oder einer der beiden anderen sein. Einheit wie beim Sensor
    (GiB), ab 1000 bzw. 1024 in TB bzw. TiB. Ohne beide, ausgeschaltet oder nicht lesbar: None (das Panel zeigt dann nur Prozent).
    """
    group = disk_group(hass, entity_id)
    if not group:
        return None
    sizes = {}
    for key in ("disk_use", "disk_free"):
        entry = group[key]
        if entry is None or entry.disabled_by:
            return None
        sizes[key] = _size(_state(hass, entry.entity_id))
    used, free = sizes["disk_use"], sizes["disk_free"]
    if used is None or free is None:
        return None
    free_in_unit = free[0] * _BYTES[free[1]] / _BYTES[used[1]]
    return _size_dict(used[0], free_in_unit, used[0] + free_in_unit, used[1])


def _percent_of(scale: float) -> Callable[[str], float | None]:
    """Zustand (Gigabyte belegt) als Prozent der Platte lesen; ausserhalb von 0 bis 100 gilt der Wert als Messfehler."""

    def parse(text: str) -> float | None:
        try:
            value = float(text) * scale
        except (TypeError, ValueError):
            return None
        return value if 0 <= value <= 100.5 else None

    return parse


def _plain(text: str) -> float | None:
    """Zustand als Zahl ab 0 (Sensor in Gigabyte ohne Gegenstück: die Karte zeigt den Wert selbst)."""
    try:
        value = float(text)
    except (TypeError, ValueError):
        return None
    return value if value >= 0 and math.isfinite(value) else None


def _axis_max(top: float) -> float:
    """Obere Grenze der Achse, etwas über dem höchsten Wert (1, 2, 2.5, 5 oder 10 mal eine Zehnerpotenz)."""
    if top <= 0:
        return 1.0
    power = 10 ** math.floor(math.log10(top * 1.05))
    for step in (1, 2, 2.5, 5, 10):
        if top * 1.05 <= step * power:
            return float(step * power)
    return float(10 * power)


def _disabled_payload(entries: list[er.RegistryEntry]) -> list[dict[str, str]]:
    """Ausgeschaltete Sensoren für das Panel: Entität und Name (so wie ihn Home Assistant zeigt)."""
    return [{"entity_id": e.entity_id, "name": str(e.name or e.original_name or e.entity_id)} for e in entries]


def thin_peaks(points: list[tuple[float, float]], start: float, end: float, limit: int = MAX_POINTS) -> list[tuple[float, float]]:
    """
    Höchstens limit Punkte wie battery_history.thin, aber der höchste Wert je gleich langem Abschnitt statt des Mittels (zu seiner
    Zeit): ein Ausschlag von ein paar Minuten bleibt auf der Kurve sichtbar und passt zur "Spitze" darunter. Der letzte Punkt bleibt.
    """
    if len(points) <= limit:
        return points
    size = (end - start) / limit
    peaks: dict[int, tuple[float, float]] = {}
    for t, v in points[:-1]:
        i = min(limit - 1, int((t - start) // size))
        if i not in peaks or v > peaks[i][1]:
            peaks[i] = (t, v)
    out = [peaks[i] for i in sorted(peaks)]
    out.append(points[-1])
    return out


def _stat_rows(hass: HomeAssistant, entity_id: str, start: datetime, end: datetime, period: str) -> list[tuple[float, float, float, float]] | None:
    """
    Langzeitstatistik je Stunde bzw. Tag: (Beginn, Ende, Mittel, Maximum); None ohne Statistik. Im Executor. Das Maximum ist der höchste
    Wert, den der Sensor in dem Abschnitt hatte: Home Assistant behält ihn dauerhaft, anders als die einzelnen Werte (seit 2.253.0 gelesen;
    vorher galt das höchste Stunden- bzw. Tagesmittel als Spitze, und die war damit zu tief).
    """
    from homeassistant.components.recorder.statistics import statistics_during_period  # noqa: PLC0415

    rows = statistics_during_period(hass, start, end, {entity_id}, period, None, {"mean", "max"}).get(entity_id)
    if not rows:
        return None
    out = []
    for row in rows:
        if row.get("mean") is None:
            continue
        mean = float(row["mean"])
        out.append((float(row["start"]), float(row["end"]), mean, float(row["max"]) if row.get("max") is not None else mean))
    return out


def step_mean(points: list[tuple[float, float]]) -> float | None:
    """
    Mittel über die Zeit: jeder Wert gilt bis zum nächsten Punkt (der Recorder schreibt nur Änderungen). Das einfache Mittel der Punkte
    wäre verfälscht: ein Wert, der eine Stunde stand, zählte gleich viel wie einer, der 15 Sekunden stand.
    """
    total = seconds = 0.0
    for (t0, v), (t1, _v) in zip(points, points[1:], strict=False):
        total += v * (t1 - t0)
        seconds += t1 - t0
    if seconds > 0:
        return total / seconds
    return points[-1][1] if points else None


async def _points(
    hass: HomeAssistant, entity_id: str, days: int, now: float, parse: Callable[[str], float | None] = _value, scale: float = 1.0
) -> tuple[list[tuple[float, float]], str, str, dict[str, Any]]:
    """
    Punkte der letzten days Tage: (Punkte, Quelle "statistics"|"history"|"none", Periode "hour"|"day", Kennzahlen). parse liest einen Zustand
    (der Verlauf), scale rechnet die Werte der Statistik um (Gigabyte belegt in Prozent der Platte). Kennzahlen: "avg" (Mittel über die Zeit),
    "max" (höchster Wert, den der Sensor im Zeitraum hatte) und "peaks" (je Abschnitt der Statistik das Maximum, für Kurven, die Spitzen
    zeigen; None beim Verlauf, dort sind die Punkte selbst alle Werte).
    """
    start = now - days * 86400
    state = _state(hass, entity_id)
    summary: dict[str, Any] = {"avg": None, "max": None, "peaks": None}
    if "recorder" not in hass.config.components:
        points, _steady = held([], state, parse, start, now)
        if points:
            summary["avg"], summary["max"] = step_mean(points), max(v for _t, v in points)
        return points, "none", "hour", summary
    from homeassistant.components.recorder import get_instance  # noqa: PLC0415

    instance = get_instance(hass)
    start_dt, end_dt = dt_util.utc_from_timestamp(start), dt_util.utc_from_timestamp(now)
    points: list[tuple[float, float]] | None = None
    rows: list[tuple[float, float, float, float]] = []
    tail: list[tuple[float, float]] = []
    source, period = "history", "hour"
    try:
        if days >= STATS_FROM_DAYS:
            period = "day" if days >= DAILY_FROM_DAYS else "hour"
            found = await instance.async_add_executor_job(_stat_rows, hass, entity_id, start_dt, end_dt, period)
            # Nur ganze Abschnitte im Zeitraum: das Maximum eines angeschnittenen könnte von vor dem Beginn stammen
            rows = [r for r in found or [] if r[0] >= start - 1 and r[0] < now]
            if rows:
                half = 43200 if period == "day" else 1800
                points = [(t0 + half, mean * scale) for t0, _t1, mean, _top in rows]
                source = "statistics"
                # Die Statistik endet mit dem letzten vollen Abschnitt: den Rest bis jetzt liefert der Verlauf (für Mittel und Spitze)
                last = min(rows[-1][1], now)
                tail = await instance.async_add_executor_job(_history, hass, entity_id, dt_util.utc_from_timestamp(last), end_dt, parse)
                tail = sorted(p for p in tail if last <= p[0] <= now)
            else:
                period = "hour"
        if points is None:
            points = await instance.async_add_executor_job(_history, hass, entity_id, start_dt, end_dt, parse)
    except Exception as err:  # noqa: BLE001
        # Recorder nicht bereit oder Abfrage fehlgeschlagen: wie ohne Daten, aber im Log sichtbar
        _LOGGER.warning("Systemwert %s nicht lesbar: %s", entity_id, err)
        points, rows, tail = [], [], []
    points = sorted(p for p in points if start <= p[0] <= now)
    recorded = bool(points)
    # Bis jetzt: der aktuelle Stand gilt seit seiner letzten Änderung
    points, _steady = held(points, state, parse, start, now)
    if rows:
        tail, _steady = held(tail, state, parse, rows[-1][1], now)
        tail_seconds = max(0.0, tail[-1][0] - tail[0][0]) if len(tail) > 1 else 0.0
        seconds = sum(t1 - t0 for t0, t1, _m, _x in rows) + tail_seconds
        total = sum(mean * scale * (t1 - t0) for t0, t1, mean, _x in rows) + (step_mean(tail) or 0.0) * tail_seconds
        summary["avg"] = total / seconds if seconds > 0 else None
        summary["max"] = max([top * scale for _t0, _t1, _m, top in rows] + [v for _t, v in tail])
        half = 43200 if period == "day" else 1800
        summary["peaks"] = [(t0 + half, top * scale) for t0, _t1, _m, top in rows] + [p for p in tail if p[0] > rows[-1][0] + half]
    elif points:
        summary["avg"], summary["max"] = step_mean(points), max(v for _t, v in points)
    return points, source if recorded else "none", period, summary


def current_percent(hass: HomeAssistant, kind: str) -> float | None:
    """
    Aktuelle Auslastung in Prozent für die Meldung bei hoher Auslastung (seit 2.71.0): derselbe Sensor wie die Karte (eigene Wahl oder
    automatisch), bei einem Sensor in Gigabyte in Prozent der Platte umgerechnet. None, wenn es keinen Wert in Prozent gibt (kein Sensor,
    nicht lesbar, oder nur Gigabyte ohne Gesamtgrösse): dann gibt es keine Meldung.
    """
    entity_id = str(effective(hass).get(OPTION_OF[kind]) or "") or (auto_entity(hass, kind) or ("", ""))[0]
    state = _state(hass, entity_id) if entity_id else None
    if state is None:
        return None
    if str(state.attributes.get("unit_of_measurement") or "") == "%":
        return _value(state.state)
    used = _size(state)
    total = _total_of(hass, entity_id, used) if used is not None else None
    return _percent_of(100 / total)(state.state) if used is not None and total else None


async def _longer_history(
    hass: HomeAssistant, percent_entity: str, days: int, now: float, points: list[tuple[float, float]], source: str, summary: dict[str, Any]
) -> tuple[list[tuple[float, float]], str, dict[str, Any]]:
    """Verlauf aus "belegt" in Prozent, wenn er weiter zurückreicht als der des Prozent-Sensors (mindestens eine Stunde früher)."""
    group = disk_group(hass, percent_entity) or {}
    use_entry = group.get("disk_use")
    if use_entry is None or use_entry.disabled_by:
        return points, source, summary
    used = _size(_state(hass, use_entry.entity_id))
    total = _total_of(hass, use_entry.entity_id, used) if used is not None else None
    if used is None or not total:
        return points, source, summary
    other, other_source, _period, other_summary = await _points(hass, use_entry.entity_id, days, now, _percent_of(100 / total), 100 / total)
    if other_source == "none" or not other:
        return points, source, summary
    if source != "none" and points and points[0][0] <= other[0][0] + 3600:
        return points, source, summary
    return other, other_source, other_summary


def net_interfaces(hass: HomeAssistant) -> dict[str, dict[str, er.RegistryEntry]]:
    """Schnittstellen mit Zählern von System Monitor: {Schnittstelle: {"in": Eintrag, "out": Eintrag}} (ein Zähler darf fehlen)."""
    found: dict[str, dict[str, er.RegistryEntry]] = {}
    for direction, prefix in _NET_PREFIX.items():
        for entry in _entries(hass, "systemmonitor", prefix):
            found.setdefault(str(entry.unique_id)[len(prefix) :], {})[direction] = entry
    return found


def _skipped(iface: str) -> bool:
    return iface == "lo" or iface.startswith(_NET_SKIP)


def _traffic(hass: HomeAssistant, pair: dict[str, er.RegistryEntry]) -> float:
    """Bisheriger Verkehr der Schnittstelle in Byte (Summe beider Zähler), 0 ohne lesbaren Zähler."""
    total = 0.0
    for entry in pair.values():
        size = _size(_state(hass, entry.entity_id))
        total += size[0] * _BYTES[size[1]] if size else 0.0
    return total


def net_choice(hass: HomeAssistant, found: dict[str, dict[str, er.RegistryEntry]], own: str) -> tuple[str | None, str]:
    """
    Schnittstelle der Karte: (Name, "own" | "host") oder (None, "none"). Eigene Wahl gilt, auch wenn es sie nicht mehr gibt (die Karte sagt es).
    Automatisch: Schnittstellen mit eingeschalteten Zählern und Zustand, die mit dem meisten Verkehr (Docker, veth und Brücken nur, wenn es
    sonst keine gibt); ohne Zustand (eben eingeschaltet, die Integration lädt noch neu) die erste eingeschaltete.
    """
    if own:
        return own, "own"
    live: list[str] = []
    waiting: list[str] = []
    for iface, pair in sorted(found.items()):
        enabled = [e for e in pair.values() if not e.disabled_by]
        if not enabled:
            continue
        (live if any(_state(hass, e.entity_id) is not None for e in enabled) else waiting).append(iface)
    for group in (live, waiting):
        wanted = [i for i in group if not _skipped(i)] or group
        if wanted:
            # Bei gleichem Verkehr (oder ohne Zustand) die erste nach Namen: die Wahl bleibt stabil
            return min(wanted, key=lambda i: (-_traffic(hass, found[i]), i)), "host"
    return None, "none"


def net_disabled(found: dict[str, dict[str, er.RegistryEntry]], iface: str | None) -> list[er.RegistryEntry]:
    """Ausgeschaltete Zähler der Schnittstelle; ohne Angabe die der ersten Schnittstelle (nicht Docker und Brücken), bei der es welche gibt."""
    if iface:
        return [e for e in found.get(iface, {}).values() if e.disabled_by]
    for name in [i for i in sorted(found) if not _skipped(i)] + [i for i in sorted(found) if _skipped(i)]:
        entries = [e for e in found[name].values() if e.disabled_by]
        if entries:
            return entries
    return []


def net_list(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Schnittstellen zur Auswahl in der App: Name und ob ein Zähler ausgeschaltet ist."""
    return [
        {"interface": iface, "off": any(e.disabled_by for e in pair.values())}
        for iface, pair in sorted(net_interfaces(hass).items(), key=lambda kv: (_skipped(kv[0]), kv[0]))
    ]


def _net_statistics(hass: HomeAssistant, entity_id: str, start: datetime, end: datetime, period: str) -> list[tuple[float, float, float]] | None:
    """Zuwachs je Stunde bzw. Tag aus der Langzeitstatistik des Zählers: (Beginn, Ende, Zuwachs in der Einheit des Zählers); None ohne Statistik. Im Executor."""
    from homeassistant.components.recorder.statistics import statistics_during_period  # noqa: PLC0415

    rows = statistics_during_period(hass, start, end, {entity_id}, period, None, {"change"}).get(entity_id)
    if not rows:
        return None
    return [(float(r["start"]), float(r["end"]), float(r["change"])) for r in rows if r.get("change") is not None and r["change"] >= 0]


def _measured(points: list[tuple[float, float]], start: float, now: float) -> list[tuple[float, float]]:
    """
    Zählerstände im Zeitraum ohne den Stand zu Beginn: der Verlauf liefert ihn mit dem Zeitpunkt des Beginns, gemessen wurde er aber früher
    (die Differenz zum nächsten Stand wäre der Verkehr vieler Stunden, auf wenige Sekunden gerechnet).
    """
    points = sorted(p for p in points if p[0] <= now)
    return points[1:] if points and points[0][0] <= start else points


def counter_intervals(points: list[tuple[float, float]], bits_per_unit: float) -> list[tuple[float, float, float]]:
    """
    Abstände zwischen zwei Zählerständen: (von, bis, Bit). Ein Rückgang (Neustart des Zählers) und ein zu langer Abstand
    (NET_MAX_GAP_S) zählen nicht; der Verkehr dort ist unbekannt und kein Verkehr.
    """
    out = []
    for (t0, v0), (t1, v1) in zip(points, points[1:], strict=False):
        if t1 - t0 <= 0 or t1 - t0 > NET_MAX_GAP_S or v1 < v0:
            continue
        out.append((t0, t1, (v1 - v0) * bits_per_unit))
    return out


def minute_rates(intervals: list[tuple[float, float, float]]) -> dict[int, float]:
    """
    Rate je Uhrminute in Mbit/s: {Beginn der Minute: Rate}. Das feste Fenster von NET_PEAK_WINDOW_S macht die Spitze in jedem Zeitraum
    vergleichbar (seit 2.253.0; vorher war sie der höchste Punkt der Kurve, und der mittelt je nach Zeitraum über 5 Minuten bis einen Tag).
    Die Bits eines Abstands verteilen sich gleichmässig auf die Minuten, die er berührt; eine Minute zählt nur, wenn sie fast ganz gemessen ist
    (sonst gäbe ein einzelner kurzer Abstand eine Scheinspitze).
    """
    bits: dict[int, float] = {}
    seconds: dict[int, float] = {}
    for t0, t1, amount in intervals:
        rate = amount / (t1 - t0)
        minute = int(t0 // NET_PEAK_WINDOW_S)
        while minute * NET_PEAK_WINDOW_S < t1:
            part = min(t1, (minute + 1) * NET_PEAK_WINDOW_S) - max(t0, minute * NET_PEAK_WINDOW_S)
            bits[minute] = bits.get(minute, 0.0) + rate * part
            seconds[minute] = seconds.get(minute, 0.0) + part
            minute += 1
    return {m * NET_PEAK_WINDOW_S: bits[m] / seconds[m] / 1e6 for m in bits if seconds[m] >= NET_PEAK_MIN_S}


def rate_points(intervals: list[tuple[float, float, float]], start: float, end: float, limit: int = MAX_POINTS) -> list[tuple[float, float]]:
    """
    Höchstens limit Punkte in Mbit/s: je gleich langem Abschnitt die Bits geteilt durch die Sekunden, die dort gemessen wurden (Lücken
    verdünnen das Mittel nicht). Die Zeit ist die Mitte des Gemessenen.
    """
    size = (end - start) / limit
    buckets: dict[int, list[float]] = {}
    for t0, t1, bits in intervals:
        i = min(limit - 1, max(0, int(((t0 + t1) / 2 - start) // size)))
        b = buckets.setdefault(i, [0.0, 0.0, t0, t1])
        b[0] += bits
        b[1] += t1 - t0
        b[2], b[3] = min(b[2], t0), max(b[3], t1)
    return [((b[2] + b[3]) / 2, b[0] / b[1] / 1e6) for _i, b in sorted(buckets.items()) if b[1] > 0]


async def _net_intervals(hass: HomeAssistant, entity_id: str, days: int, now: float) -> tuple[list[tuple[float, float, float]], str]:
    """Abstände (von, bis, Bit) eines Zählers im Zeitraum und die Quelle ("statistics" | "history" | "none"); ab 30 Tagen die Langzeitstatistik."""
    state = _state(hass, entity_id)
    unit = str(state.attributes.get("unit_of_measurement") or "") if state is not None else ""
    bits = _BYTES.get(unit, 1024**2) * 8
    if "recorder" not in hass.config.components:
        return [], "none"
    from homeassistant.components.recorder import get_instance  # noqa: PLC0415

    instance = get_instance(hass)
    start = now - days * 86400
    start_dt, end_dt = dt_util.utc_from_timestamp(start), dt_util.utc_from_timestamp(now)
    try:
        if days >= STATS_FROM_DAYS:
            period = "day" if days >= DAILY_FROM_DAYS else "hour"
            rows = await instance.async_add_executor_job(_net_statistics, hass, entity_id, start_dt, end_dt, period)
            if rows is not None:
                return [(t0, t1, change * bits) for t0, t1, change in rows if start <= t1 <= now + 3600], "statistics"
        points = await instance.async_add_executor_job(_history, hass, entity_id, start_dt, end_dt, _plain)
    except Exception as err:  # noqa: BLE001
        _LOGGER.warning("Netzwerk-Zähler %s nicht lesbar: %s", entity_id, err)
        return [], "none"
    intervals = counter_intervals(_measured(points, start, now), bits)
    return intervals, "history" if intervals else "none"


async def _net_current(hass: HomeAssistant, entity_id: str, now: float) -> float | None:
    """Aktuelle Rate in Mbit/s: Mittel der letzten NET_CURRENT_S Sekunden (unabhängig vom gewählten Zeitraum); None ohne Verlauf."""
    if "recorder" not in hass.config.components:
        return None
    from homeassistant.components.recorder import get_instance  # noqa: PLC0415

    state = _state(hass, entity_id)
    unit = str(state.attributes.get("unit_of_measurement") or "") if state is not None else ""
    bits = _BYTES.get(unit, 1024**2) * 8
    try:
        points = await get_instance(hass).async_add_executor_job(
            _history, hass, entity_id, dt_util.utc_from_timestamp(now - NET_CURRENT_S - 60), dt_util.utc_from_timestamp(now), _plain
        )
    except Exception:  # noqa: BLE001
        return None
    recent = [iv for iv in counter_intervals(_measured(points, now - NET_CURRENT_S - 60, now), bits) if iv[1] >= now - NET_CURRENT_S]
    seconds = sum(t1 - t0 for t0, t1, _b in recent)
    return sum(b for _t0, _t1, b in recent) / seconds / 1e6 if seconds > 0 else None


async def _net_peak(
    hass: HomeAssistant, entity_id: str, intervals: list[tuple[float, float, float]], source: str, start: float, now: float
) -> tuple[float | None, float | None]:
    """
    Spitze eines Zählers im Zeitraum (höchste Rate über eine Uhrminute, Mbit/s) und seit wann sie gemessen ist. Aus dem Verlauf genau für
    den Zeitraum; kommt die Kurve aus der Langzeitstatistik (die kennt für Zähler nur den Zuwachs je Stunde), aus der eigenen Aufzeichnung
    (net_peak.py). Die Aufzeichnung wird bei jedem Abruf nachgeführt, damit sie auch die laufende Stunde kennt.
    """
    store = hass.data.get(DATA_NET_PEAKS)
    if store is not None:
        await store.async_update(entity_id, now)
    if source == "history":
        rates = {t: v for t, v in minute_rates(intervals).items() if t >= start}
        return (max(rates.values()), intervals[0][0]) if rates else (None, None)
    if source == "statistics" and store is not None:
        return store.peak(entity_id, start)
    return None, None


async def async_net(hass: HomeAssistant, own: str, days: int, now: float) -> dict[str, Any]:
    """
    Die Karte "Netzwerk": Schnittstelle (eigene oder automatisch), je Richtung ("in", "out") aktueller Wert, Mittel, Spitze, Summe (Byte) und
    Punkte in Mbit/s. Felder wie bei den anderen Karten (Quelle, ausgeschaltete Sensoren, fehlt/lädt/aus), Werte je Richtung.
    """
    found = net_interfaces(hass)
    iface, scope = net_choice(hass, found, own)
    pair = found.get(iface or "", {})
    empty = {"in": None, "out": None}
    out: dict[str, Any] = {
        "id": NET,
        "entity_id": None,
        "interface": iface or "",
        "name": iface or "",
        "scope": scope,
        "mode": "rate",
        "unit": "Mbit/s",
        "axis_max": 1,
        "start": now - days * 86400,
        "end": now,
        "days": days,
        "current": dict(empty),
        "avg": dict(empty),
        "max": dict(empty),
        # Seit wann die Spitze gemessen ist, wenn nicht über den ganzen Zeitraum (sonst None)
        "max_since": dict(empty),
        "total": dict(empty),
        "source": "none",
        "disabled": [],
        "points": {"in": [], "out": []},
        "missing": False,
        "pending": False,
        "off": False,
    }
    if iface is None:
        # Nichts eingeschaltet gefunden: gibt es die Zähler ausgeschaltet?
        out["disabled"] = _disabled_payload(net_disabled(found, None))
        return out
    if not pair:
        out["missing"] = True
        return out
    out["entity_id"] = (pair.get("in") or pair["out"]).entity_id
    live = {d: e for d, e in pair.items() if not e.disabled_by and _state(hass, e.entity_id) is not None}
    if not live:
        out["off"] = all(e.disabled_by for e in pair.values())
        out["pending"] = not out["off"]
        if out["off"]:
            out["disabled"] = _disabled_payload(net_disabled(found, iface))
        return out
    sources = []
    tops: list[float] = []
    for direction, entry in live.items():
        (intervals, source), current = await asyncio.gather(_net_intervals(hass, entry.entity_id, days, now), _net_current(hass, entry.entity_id, now))
        sources.append(source)
        pts = rate_points(intervals, out["start"], now)
        out["points"][direction] = [[round(t, 1), round(v, 3)] for t, v in pts]
        seconds = sum(t1 - t0 for t0, t1, _b in intervals)
        bits = sum(b for _t0, _t1, b in intervals)
        peak, since = await _net_peak(hass, entry.entity_id, intervals, source, out["start"], now)
        if pts:
            out["avg"][direction] = round(bits / seconds / 1e6, 3) if seconds > 0 else None
            out["max"][direction] = None if peak is None else round(peak, 3)
            out["max_since"][direction] = round(since) if peak is not None and since is not None and since > out["start"] + NET_PEAK_SINCE_S else None
            out["total"][direction] = round(bits / 8)
            tops.append(max(v for _t, v in pts))
        out["current"][direction] = None if current is None else round(current, 3)
    out["source"] = "statistics" if "statistics" in sources else "history" if "history" in sources else "none"
    # Die Achse folgt der Kurve (Mittel je Abschnitt), nicht der Spitze: die liegt oft weit darüber und drückte die Kurve flach
    top = max([*tops, *(v for v in out["current"].values() if v is not None)] or [0.0])
    out["axis_max"] = _axis_max(top)
    return out


async def async_metric(hass: HomeAssistant, kind: str, own: str, days: int, now: float) -> dict[str, Any]:
    """Eine Kurve: Sensor (eigener oder automatisch), aktueller Wert, Mittel und Spitze, Punkte. mode "percent" (0 bis 100) oder "absolute" (Einheit des Sensors)."""
    scope = "own"
    entity_id = own
    if not entity_id:
        auto = auto_entity(hass, kind)
        entity_id, scope = auto if auto else ("", "none")
    state = _state(hass, entity_id) if entity_id else None
    out: dict[str, Any] = {
        "id": kind,
        "entity_id": entity_id or None,
        "name": str(state.attributes.get("friendly_name") or entity_id) if state is not None else (entity_id or ""),
        "scope": scope,
        "mode": "percent",
        "unit": "%",
        "axis_max": 100,
        "start": now - days * 86400,
        "end": now,
        "days": days,
        "current": None,
        "avg": None,
        "max": None,
        "source": "none",
        "size": None,
        # Ausgeschaltete Sensoren, die es gäbe (Einschalten auf Knopfdruck); leer, wenn nichts fehlt
        "disabled": [],
        "points": [],
        # Gewählt, aber es gibt ihn nicht mehr (Sensor gelöscht): "missing". Eben eingeschaltet, die Integration lädt noch neu: "pending".
        # In Home Assistant ausgeschaltet (eigene Wahl): "off".
        "missing": False,
        "pending": False,
        "off": False,
    }
    entry = er.async_get(hass).async_get(entity_id) if entity_id else None
    if entity_id and state is None:
        out["missing"] = entry is None
        out["off"] = entry is not None and bool(entry.disabled_by)
        out["pending"] = entry is not None and not entry.disabled_by
        if out["off"] and entry is not None and entry.platform in _ENABLE_PLATFORMS:
            out["disabled"] = _disabled_payload([entry])
    if not entity_id:
        # Nichts gefunden: gibt es die Sensoren ausgeschaltet?
        out["disabled"] = _disabled_payload(disabled_sources(hass, kind))
        return out
    if state is None:
        return out
    parse, scale = _value, 1.0
    unit = str(state.attributes.get("unit_of_measurement") or "")
    if unit != "%":
        used = _size(state)
        total = _total_of(hass, entity_id, used) if used is not None else None
        if used is not None and total:
            # Gigabyte belegt, Gesamtgrösse bekannt: Prozent rechnen und die Grösse dazu zeigen
            scale = 100 / total
            parse = _percent_of(scale)
            out["size"] = _size_dict(used[0], total - used[0], total, used[1])
        else:
            # Ein Sensor ohne Gegenstück (oder in anderer Einheit): die Karte zeigt seinen Wert, nicht Prozent
            parse = _plain
            out["mode"], out["unit"] = "absolute", unit
    elif kind == "disk":
        out["size"] = disk_size(hass, entity_id)
    if kind == "disk" and out["size"] is None and scope in ("host", "supervisor"):
        # Prozent oder belegt gefunden, aber "frei" bzw. "gesamt" (für Prozent und Grösse) ausgeschaltet?
        out["disabled"] = _disabled_payload(disabled_sources(hass, kind, entity_id))
    points, source, _period, summary = await _points(hass, entity_id, days, now, parse, scale)
    if kind == "disk" and out["mode"] == "percent" and scope in ("host", "own"):
        # Ein eben eingeschalteter Prozent-Sensor hat erst ab jetzt Werte; "belegt" läuft schon länger. Ist die Gesamtgrösse bekannt, den
        # längeren Verlauf von "belegt" in Prozent umrechnen, damit er nicht verloren scheint (seit 2.70.0)
        points, source, summary = await _longer_history(hass, entity_id, days, now, points, source, summary)
    out["source"] = source
    out["current"] = parse(state.state)
    if points:
        # Mittel über die Zeit und der höchste Wert, den der Sensor im Zeitraum hatte (seit 2.253.0 in jedem Zeitraum richtig: ab 30 Tagen
        # aus dem Maximum der Langzeitstatistik statt aus dem höchsten Stundenmittel)
        out["avg"] = None if summary["avg"] is None else round(summary["avg"], 1)
        out["max"] = None if summary["max"] is None else round(summary["max"], 1)
        # CPU und Arbeitsspeicher: je Abschnitt der höchste Wert, sonst verschwindet ein kurzer Ausschlag im Mittel (2.74.0); ab 30 Tagen
        # aus den Maxima der Statistik, damit die Kurve in jedem Zeitraum dasselbe zeigt und ihre Höhe zur Angabe "Spitze" passt
        peaky = kind in ("cpu", "ram")
        draw = summary["peaks"] if peaky and summary["peaks"] else points
        shrink = thin_peaks if peaky else thin
        out["points"] = [[round(t, 1), round(v, 1)] for t, v in shrink(draw, out["start"], now, MAX_POINTS)]
    if out["mode"] == "absolute":
        out["axis_max"] = _axis_max(max(out["max"] or 0.0, out["current"] or 0.0))
    if out["current"] is not None:
        out["current"] = round(out["current"], 1)
    return out


async def async_system(
    hass: HomeAssistant,
    range_key: str,
    now: float | None = None,
    ranges: dict[str, str] | None = None,
    kinds: list[str] | None = None,
    lists: bool = True,
) -> dict[str, Any]:
    """
    Die Kurven plus die Sensoren zur Auswahl. ranges wählt den Zeitraum je Kurve (cpu, ram, disk, seit 2.249.0 auch net); ohne Angabe gilt
    range_key nur für die Festplatte (ältere Panels) und die anderen sind 24 Stunden. kinds (seit 2.208.0) nennt die Kurven, die gebraucht
    werden (Wechsel des Zeitraums an einer Karte): nur sie werden gelesen, und zwar gleichzeitig statt nacheinander; ohne Angabe alle.
    lists=False (seit 2.250.0, die Auffrischung im Takt) lässt die Listen "candidates" und "interfaces" weg: bis zu 2000 Sensoren je Abruf wären
    für Kurven, die sich nur um einen Punkt verlängern, zu viel.
    """
    now = now if now is not None else time.time()
    opts = effective(hass)
    chosen: dict[str, str] = {}
    for kind in ALL_KINDS:
        key = (ranges or {}).get(kind) or (range_key if kind == "disk" else "24h")
        chosen[kind] = key if key in RANGES else "24h"
    wanted = [k for k in ALL_KINDS if not kinds or k in kinds]
    jobs = [
        async_net(hass, str(opts.get(CONF_STATUS_NET_IFACE) or ""), RANGES[chosen[kind]], now)
        if kind == NET
        else async_metric(hass, kind, str(opts.get(OPTION_OF[kind]) or ""), RANGES[chosen[kind]], now)
        for kind in wanted
    ]
    metrics = await asyncio.gather(*jobs)
    # Ob die Integrationen eingerichtet sind: ohne "System Monitor" sagt die App, wie man es hinzufügt (nicht zwingend, es gibt die Auswahl)
    integrations = {"systemmonitor": bool(hass.config_entries.async_entries("systemmonitor")), "hassio": "hassio" in hass.config.components}
    out: dict[str, Any] = {"range": chosen["disk"], "ranges": chosen, "metrics": list(metrics), "integrations": integrations}
    if lists:
        out["candidates"] = candidates(hass)
        out["interfaces"] = net_list(hass)
    return out


def live_value(hass: HomeAssistant, kind: str, entity_id: str) -> tuple[float | None, dict[str, Any] | None]:
    """
    Aktueller Wert einer Karte und bei der Festplatte die Grösse, genau wie async_metric sie bestimmt, nur ohne Verlauf: Prozent (Sensor in
    Prozent oder belegt geteilt durch gesamt), sonst der Wert des Sensors selbst. (None, None) ohne Zustand.
    """
    state = _state(hass, entity_id) if entity_id else None
    if state is None:
        return None, None
    size = None
    if str(state.attributes.get("unit_of_measurement") or "") == "%":
        value = _value(state.state)
        if kind == "disk":
            size = disk_size(hass, entity_id)
    else:
        used = _size(state)
        total = _total_of(hass, entity_id, used) if used is not None else None
        if used is not None and total:
            value = _percent_of(100 / total)(state.state)
            size = _size_dict(used[0], total - used[0], total, used[1])
        else:
            value = _plain(state.state)
    return (None if value is None else round(value, 1)), size


async def async_now(hass: HomeAssistant, now: float | None = None) -> dict[str, Any]:
    """
    Nur die aktuellen Werte aller Karten (seit 2.250.0, alle 5 Sekunden vom Panel abgefragt): CPU, Arbeitsspeicher und Festplatte aus dem
    Zustand der Sensoren, das Netzwerk aus dem Verlauf der letzten Minute. Kein Verlauf, keine Statistik, keine Listen.
    """
    now = now if now is not None else time.time()
    opts = effective(hass)
    out: dict[str, Any] = {}
    for kind in KINDS:
        entity_id = str(opts.get(OPTION_OF[kind]) or "") or (auto_entity(hass, kind) or ("", ""))[0]
        value, size = live_value(hass, kind, entity_id)
        out[kind] = {"entity_id": entity_id or None, "current": value, "size": size}
    found = net_interfaces(hass)
    iface, _scope = net_choice(hass, found, str(opts.get(CONF_STATUS_NET_IFACE) or ""))
    pair = found.get(iface or "", {})
    live = {d: e for d, e in pair.items() if not e.disabled_by and _state(hass, e.entity_id) is not None}
    rates = await asyncio.gather(*(_net_current(hass, e.entity_id, now) for e in live.values()))
    current: dict[str, float | None] = {"in": None, "out": None}
    for direction, rate in zip(live, rates, strict=True):
        current[direction] = None if rate is None else round(rate, 3)
    out[NET] = {"entity_id": (pair.get("in") or pair["out"]).entity_id if pair else None, "interface": iface or "", "current": current}
    return {"metrics": out}


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/status_system",
        vol.Optional("range", default="24h"): vol.In(tuple(RANGES)),
        vol.Optional("ranges"): {vol.In(ALL_KINDS): vol.In(tuple(RANGES))},
        # Nur diese Kurven lesen (seit 2.208.0): der Wechsel des Zeitraums an einer Karte holt nur sie
        vol.Optional("kinds"): vol.All([vol.In(ALL_KINDS)], vol.Length(min=1, max=len(ALL_KINDS))),
        # Ohne die Listen der Sensoren und Schnittstellen (seit 2.250.0): die Auffrischung im Takt braucht nur die Kurven
        vol.Optional("lists", default=True): bool,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_status_system(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """CPU, Arbeitsspeicher und Festplatte für die Status-App (Administratoren)."""
    connection.send_result(msg["id"], await async_system(hass, msg["range"], ranges=msg.get("ranges"), kinds=msg.get("kinds"), lists=msg["lists"]))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/status_system_now"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_status_system_now(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Nur die aktuellen Werte der Karten (seit 2.250.0), für die Auffrischung alle 5 Sekunden in der Status-App (Administratoren)."""
    connection.send_result(msg["id"], await async_now(hass))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/status_system_enable", vol.Required("kind"): vol.In(ALL_KINDS)})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_status_system_enable(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """
    Ausgeschaltete Sensoren für CPU, Arbeitsspeicher oder Festplatte einschalten (seit 2.70.0), nur auf Knopfdruck in der Status-App und
    nur Sensoren von System Monitor und Supervisor. Home Assistant lädt die Integration danach von selbst neu (nach etwa 30 Sekunden).
    """
    kind = msg["kind"]
    if kind == NET:
        # Netzwerk: die ausgeschalteten Zähler der gewählten Schnittstelle, sonst der ersten, bei der es welche gibt
        found_ifaces = net_interfaces(hass)
        iface, _scope = net_choice(hass, found_ifaces, str(effective(hass).get(CONF_STATUS_NET_IFACE) or ""))
        entries = [e for e in net_disabled(found_ifaces, iface) if e.platform in _ENABLE_PLATFORMS]
    else:
        own = str(effective(hass).get(OPTION_OF[kind]) or "")
        found = own or (auto_entity(hass, kind) or ("", ""))[0]
        entries = [e for e in disabled_sources(hass, kind, found or None) if e.platform in _ENABLE_PLATFORMS]
    registry = er.async_get(hass)
    for entry in entries:
        registry.async_update_entity(entry.entity_id, disabled_by=None)
    if entries:
        _LOGGER.info("Status-App: Sensoren eingeschaltet: %s", ", ".join(e.entity_id for e in entries))
    connection.send_result(msg["id"], {"enabled": [e.entity_id for e in entries]})


COMMANDS = (ws_status_system, ws_status_system_now, ws_status_system_enable)
