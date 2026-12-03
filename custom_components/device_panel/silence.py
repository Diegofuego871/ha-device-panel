"""
Merkliste der letzten Meldungen je Entität (seit 2.252.0, Issue #9): Grundlage der Regel "Ausfall bei Stille" und der Anzeige "Zuletzt gemeldet".

Ein Batterie-Sensor, dessen Gerät tot ist, wird oft nie "nicht verfügbar": die Integration behält den letzten Wert. Home Assistant führt je Zustand
`last_reported` (auch wenn derselbe Wert erneut gemeldet wird), verliert es aber bei jedem Neustart: nach dem Start steht bei jeder Entität "eben
gemeldet", weil die Integration den alten Wert wiederherstellt. Ein totes Gerät sähe damit nach jedem Neustart wieder lebendig aus. Darum führt das
Panel eine eigene, gespeicherte Liste:

- `seen`: je Entität der Zeitpunkt der letzten echten Meldung. Echt ist eine Meldung, wenn `last_reported` seit der ersten Beobachtung in diesem Lauf
  von Home Assistant gestiegen ist; der Stand bei der ersten Beobachtung (nach der Anlaufphase) ist nur der Vergleichswert und zählt nicht.
  "Nicht verfügbar" und "unbekannt" sind keine Meldung. Kennt die Liste eine Entität noch gar nicht, gilt ihr Stand als Schätzung ("mindestens").
- `marked`: Entitäten, die schon als still galten, mit dem `seen` von damals. Sie bleiben still, bis eine echte Meldung kommt; ein Neustart, die
  Anlaufphase oder die Zeit, in der Home Assistant aus war, beenden die Stille nicht.
- `gaps`: Zeiten, in denen Home Assistant nicht lief oder noch anlief. Sie zählen für noch nicht stille Entitäten nicht als Stille (ein Gerät
  "durfte" in der Zeit nichts melden), sonst würde ein langer Stillstand alle Geräte auf einmal als still melden.

Gelesen wird alle 30 Sekunden im Takt des Verfügbarkeitsprotokolls (availability.py), ohne eigene Zuhörer. Laufzeitdaten: nicht in der Sicherung.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Iterable
from typing import Any

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN, STORAGE_VERSION
from .storage_util import PeriodicSaver

_LOGGER = logging.getLogger(__name__)

STORAGE_KEY = f"{DOMAIN}.silence"
SAVE_DELAY = 300
# Kürzere Unterbrüche des Betriebs (Neuladen der Integration) sind keine Lücke
MIN_GAP_S = 60
# Lücken und Einträge, die älter sind als der längste einstellbare Zeitraum (12 Monate) plus Reserve, braucht niemand mehr
KEEP_S = 400 * 86400


class SilenceWatch:
    """Letzte echte Meldung je Entität, über Neustarts hinweg."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._saver = PeriodicSaver(self._store, self._data, SAVE_DELAY)
        self._seen: dict[str, float] = {}
        self._guess: set[str] = set()
        self._marked: dict[str, float] = {}
        self._gaps: list[list[float]] = []
        # Nur für diesen Lauf: `last_reported` bei der ersten Beobachtung bzw. der letzten gezählten Meldung
        self._base: dict[str, float] = {}
        # Beginn der Lücke, die mit der ersten Beobachtung endet (Stillstand plus Anlaufphase)
        self._gap_from: float | None = None

    def _data(self) -> dict[str, Any]:
        return {"heartbeat": time.time(), "seen": self._seen, "guess": sorted(self._guess), "marked": self._marked, "gaps": self._gaps}

    async def async_load(self) -> None:
        try:
            stored = await self._store.async_load()
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Merkliste der letzten Meldungen konnte nicht geladen werden: %s", err)
            stored = None
        if not isinstance(stored, dict):
            return

        def times(raw: Any) -> dict[str, float]:
            return {str(k): float(v) for k, v in raw.items() if isinstance(v, (int, float)) and not isinstance(v, bool)} if isinstance(raw, dict) else {}

        self._seen = times(stored.get("seen"))
        self._marked = {k: v for k, v in times(stored.get("marked")).items() if k in self._seen}
        self._guess = {str(x) for x in stored.get("guess") or [] if isinstance(x, str) and x in self._seen}
        self._gaps = [[float(g[0]), float(g[1])] for g in stored.get("gaps") or [] if isinstance(g, list) and len(g) == 2 and all(isinstance(x, (int, float)) for x in g) and g[1] > g[0]]
        heartbeat = stored.get("heartbeat")
        if isinstance(heartbeat, (int, float)):
            self._gap_from = min(float(heartbeat), time.time())

    async def async_save(self) -> None:
        await self._saver.async_save()

    def observe(self, entity_ids: Iterable[str], now: float) -> None:
        """Zustände lesen und echte Meldungen festhalten. Erst nach der Anlaufphase aufrufen: der erste Aufruf schliesst die Lücke des Stillstands."""
        if self._gap_from is not None:
            if now - self._gap_from >= MIN_GAP_S:
                self._gaps.append([self._gap_from, now])
            self._gap_from = None
            self._gaps = [g for g in self._gaps if g[1] > now - KEEP_S]
        for eid in entity_ids:
            state = self.hass.states.get(eid)
            if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                continue
            reported = (getattr(state, "last_reported", None) or state.last_updated).timestamp()
            base = self._base.get(eid)
            if base is None:
                self._base[eid] = reported
                if eid not in self._seen:
                    # Noch nie gesehen (neue Entität oder erste Version mit der Liste): bester Stand, aber nur als Schätzung
                    self._seen[eid] = min(reported, now)
                    self._guess.add(eid)
            elif reported > base:
                self._base[eid] = reported
                self._seen[eid] = min(reported, now)
                self._guess.discard(eid)
                self._marked.pop(eid, None)
        # Auch ohne Änderung: das Lebenszeichen der Datei sagt beim nächsten Start, wie lange Home Assistant aus war
        self._saver.schedule()

    def _credited_age(self, seen: float, now: float) -> float:
        """Sekunden seit der letzten Meldung, ohne die Zeiten, in denen Home Assistant nicht lief."""
        gaps = [*self._gaps, *([[self._gap_from, now]] if self._gap_from is not None else [])]
        credit = sum(max(0.0, min(end, now) - max(start, seen)) for start, end in gaps)
        return now - seen - credit

    def quiet(self, entity_ids: Iterable[str], minutes: int, now: float) -> dict[str, float]:
        """Entitäten, die länger als minutes nichts gemeldet haben: {Entität: letzte Meldung}. Ohne Eintrag in der Liste gilt eine Entität nicht als still."""
        if not minutes or minutes <= 0:
            return {}
        limit = minutes * 60
        out: dict[str, float] = {}
        for eid in entity_ids:
            seen = self._seen.get(eid)
            if seen is None:
                continue
            if self._marked.get(eid) == seen:
                # Schon still: bleibt es bis zur nächsten echten Meldung (nur eine längere Zeit in den Einstellungen hebt es auf)
                if now - seen > limit:
                    out[eid] = seen
                continue
            if self._credited_age(seen, now) > limit:
                self._marked[eid] = seen
                self._saver.schedule()
                out[eid] = seen
        return out

    def last_seen(self, entity_ids: Iterable[str]) -> tuple[float | None, bool, str | None]:
        """(Letzte Meldung über alle genannten Entitäten, nur geschätzt, welche Entität sie gab); (None, False, None) ohne Eintrag."""
        best: tuple[float, bool, str] | None = None
        for eid in entity_ids:
            seen = self._seen.get(eid)
            if seen is not None and (best is None or seen > best[0]):
                best = (seen, eid in self._guess, eid)
        return best if best is not None else (None, False, None)

    def seen_map(self, entity_ids: Iterable[str]) -> dict[str, float]:
        return {eid: self._seen[eid] for eid in entity_ids if eid in self._seen}

    def prune(self, known: set[str]) -> None:
        """Entitäten, die es nicht mehr gibt, vergessen."""
        for eid in [e for e in self._seen if e not in known]:
            self._seen.pop(eid, None)
            self._marked.pop(eid, None)
            self._guess.discard(eid)
            self._base.pop(eid, None)
