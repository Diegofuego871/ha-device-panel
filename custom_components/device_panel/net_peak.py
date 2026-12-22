"""
Aufzeichnung der Netzwerk-Spitzen (seit 2.253.0, Wunsch des Nutzers): je Zähler und Stunde die höchste Rate im Mittel über eine Uhrminute.

Home Assistant behält für Zähler (Netzwerk rein und raus) langfristig nur den Zuwachs je Stunde; die einzelnen Zählerstände löscht der
Recorder nach seiner Aufbewahrung (Standard 10 Tage). Eine Spitze über 30 Tage oder 12 Monate liesse sich damit nur als höchstes Stunden-
oder Tagesmittel angeben, und das ist keine Spitze. Darum merkt sich das Panel sie selbst:

- `hours`: je Zähler {Beginn der Stunde: höchste Minutenrate in Mbit/s}, für KEEP_S (gut 12 Monate).
- `since`: seit wann je Zähler aufgezeichnet wird. Reicht ein Zeitraum weiter zurück, nennt die Karte dieses Datum zur Spitze.
- `done`: bis wann der Verlauf je Zähler schon ausgewertet ist.

Gelesen wird aus dem Verlauf des Recorders (keine eigenen Zuhörer): beim ersten Mal die letzten BACKFILL_S, danach stündlich und bei jedem
Abruf der Karte ab der zuletzt angefangenen Stunde. Laufzeitdaten: nicht in der Sicherung.
"""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import timedelta
from typing import Any

from homeassistant.core import CALLBACK_TYPE, HomeAssistant
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .battery_history import _history
from .const import CONF_STATUS_NET_IFACE, DATA_NET_PEAKS, DOMAIN, STORAGE_VERSION
from .options_api import effective
from .storage_util import PeriodicSaver
from .system_stats import _BYTES, _measured, _plain, counter_intervals, minute_rates, net_choice, net_interfaces

_LOGGER = logging.getLogger(__name__)

STORAGE_KEY = f"{DOMAIN}.net_peaks"
SAVE_DELAY = 300
# Der Recorder behält die Zählerstände als Standard 10 Tage: so weit zurück lässt sich beim ersten Mal nachfüllen
BACKFILL_S = 10 * 86400
# Längster Zeitraum der Karte (12 Monate) plus Reserve
KEEP_S = 400 * 86400
# Abrufe in kurzer Folge (die Karte frischt alle paar Sekunden auf) werten nicht jedes Mal neu aus
MIN_UPDATE_S = 60
FIRST_RUN_S = 120
INTERVAL = timedelta(hours=1)


class NetPeaks:
    """Höchste Minutenrate je Zähler und Stunde, über die Aufbewahrung des Recorders hinaus."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._saver = PeriodicSaver(self._store, self._data, SAVE_DELAY)
        self._hours: dict[str, dict[int, float]] = {}
        self._since: dict[str, float] = {}
        self._done: dict[str, float] = {}
        self._locks: dict[str, asyncio.Lock] = {}

    def _data(self) -> dict[str, Any]:
        return {"hours": {eid: {str(h): v for h, v in hours.items()} for eid, hours in self._hours.items()}, "since": self._since, "done": self._done}

    async def async_load(self) -> None:
        try:
            stored = await self._store.async_load()
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Aufzeichnung der Netzwerk-Spitzen konnte nicht geladen werden: %s", err)
            stored = None
        if not isinstance(stored, dict):
            return

        def number(v: Any) -> bool:
            return isinstance(v, (int, float)) and not isinstance(v, bool)

        for eid, hours in (stored.get("hours") or {}).items():
            if isinstance(hours, dict):
                self._hours[str(eid)] = {int(h): float(v) for h, v in hours.items() if str(h).isdigit() and number(v)}
        self._since = {str(k): float(v) for k, v in (stored.get("since") or {}).items() if number(v)}
        self._done = {str(k): float(v) for k, v in (stored.get("done") or {}).items() if number(v)}

    async def async_save(self) -> None:
        await self._saver.async_save()

    async def async_update(self, entity_id: str, now: float | None = None) -> None:
        """Den Verlauf des Zählers seit der letzten Auswertung lesen und die Stunden nachführen."""
        now = now if now is not None else time.time()
        if "recorder" not in self.hass.config.components:
            return
        lock = self._locks.setdefault(entity_id, asyncio.Lock())
        async with lock:
            done = self._done.get(entity_id)
            if done is not None and 0 <= now - done < MIN_UPDATE_S:
                return
            # Ab der zuletzt angefangenen Stunde neu (sie war beim letzten Mal noch nicht zu Ende); nach einer langen Pause oder beim
            # ersten Mal so weit zurück, wie der Recorder als Standard reicht
            start = now - BACKFILL_S if done is None or now - done > BACKFILL_S or done > now else done - done % 3600
            state = self.hass.states.get(entity_id)
            unit = str(state.attributes.get("unit_of_measurement") or "") if state is not None else ""
            bits = _BYTES.get(unit, 1024**2) * 8
            from homeassistant.components.recorder import get_instance  # noqa: PLC0415

            try:
                points = await get_instance(self.hass).async_add_executor_job(
                    _history, self.hass, entity_id, dt_util.utc_from_timestamp(start), dt_util.utc_from_timestamp(now), _plain
                )
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Netzwerk-Zähler %s für die Spitzen nicht lesbar: %s", entity_id, err)
                return
            intervals = counter_intervals(_measured(points, start, now), bits)
            hours = self._hours.setdefault(entity_id, {})
            for minute, rate in minute_rates(intervals).items():
                hour = int(minute - minute % 3600)
                if rate > hours.get(hour, -1.0):
                    hours[hour] = round(rate, 3)
            if intervals and entity_id not in self._since:
                self._since[entity_id] = intervals[0][0]
            self._done[entity_id] = now
            for hour in [h for h in hours if h < now - KEEP_S]:
                del hours[hour]
            self._saver.schedule()

    def peak(self, entity_id: str, start: float) -> tuple[float | None, float | None]:
        """(Höchste Minutenrate seit start in Mbit/s, Beginn der Aufzeichnung); nur ganze Stunden im Zeitraum. (None, None) ohne Werte."""
        values = [v for h, v in self._hours.get(entity_id, {}).items() if h >= start]
        if not values:
            return None, None
        return max(values), self._since.get(entity_id)

    def forget(self, known: set[str]) -> None:
        """Zähler, die es nicht mehr gibt, vergessen."""
        for eid in [e for e in self._hours if e not in known]:
            self._hours.pop(eid, None)
            self._since.pop(eid, None)
            self._done.pop(eid, None)
            self._locks.pop(eid, None)
            self._saver.schedule()


async def async_setup(hass: HomeAssistant) -> CALLBACK_TYPE:
    """Aufzeichnung laden und stündlich nachführen, auch wenn niemand die Status-App öffnet (sonst löschte der Recorder die Zählerstände vorher)."""
    peaks = NetPeaks(hass)
    await peaks.async_load()
    hass.data[DATA_NET_PEAKS] = peaks

    async def tick(_now: Any = None) -> None:
        found = net_interfaces(hass)
        iface, _scope = net_choice(hass, found, str(effective(hass).get(CONF_STATUS_NET_IFACE) or ""))
        for entry in found.get(iface or "", {}).values():
            if not entry.disabled_by:
                await peaks.async_update(entry.entity_id)
        peaks.forget({e.entity_id for pair in found.values() for e in pair.values()})

    unsub_first = async_call_later(hass, FIRST_RUN_S, tick)
    unsub_interval = async_track_time_interval(hass, tick, INTERVAL)

    def unsub() -> None:
        unsub_first()
        unsub_interval()
        # Nach einem gescheiterten Einrichten ruft Home Assistant nur die Abmeldungen auf: bliebe die Aufzeichnung stehen, startete das nächste
        # Laden ihren Takt nicht wieder. Beim normalen Entladen ist sie hier schon gespeichert und weg.
        if hass.data.get(DATA_NET_PEAKS) is peaks:
            hass.data.pop(DATA_NET_PEAKS)

    return unsub
