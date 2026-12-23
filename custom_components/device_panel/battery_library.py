"""
Batterietyp aus der öffentlichen Bibliothek (seit 2.264.0): die Gerätebibliothek von Battery Notes (andrew-codechimp/HA-Battery-Notes,
MIT-Lizenz, Copyright Andrew Jackson) als dritte Quelle nach dem eigenen Wert und Battery Notes selbst.

Seit 2.265.0 lädt die Integration nur noch die eigene, geprüfte Kopie in diesem Repository (data/battery_library.json); der Workflow
battery-library.yml gleicht sie täglich mit der Quelle ab (.github/scripts/battery_library_sync.py). Die Nutzer vertrauen so nur diesem
Repository, und verschwindet die Quelle, bleibt der letzte Stand und lässt sich hier weiterführen.

Nur ohne installiertes Battery Notes: Battery Notes nutzt dieselbe Bibliothek, was es nicht findet, findet das Panel auch nicht. Geladen wird
die Datei einmal am Tag, nur solange die Option "battery_library" an ist (Standard). Gesendet wird nichts, die Anfrage holt nur die öffentliche Datei. Die letzte gelungene Fassung liegt in .storage, damit die Werte
auch ohne Netz und gleich nach einem Neustart gelten.

Die Zuordnung folgt Battery Notes (library.py, get_device_battery_details): Hersteller und Modell wie im Geräteregister (Gross- und
Kleinschreibung egal), wahlweise Modellanfang, -ende oder -teil, dazu Modell-ID und Hardware-Version; widersprechen sich mehrere Treffer,
gilt keiner. So zeigt das Panel denselben Typ, den Battery Notes zeigen würde.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from datetime import timedelta
from typing import Any, NamedTuple

from aiohttp import ClientError, ClientTimeout
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.storage import Store

from .const import CONF_BATTERY_LIBRARY, DOMAIN
from .http_limit import read_limited

_LOGGER = logging.getLogger(__name__)

URL = "https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/data/battery_library.json"
SOURCE_URL = "https://github.com/Diegofuego871/ha-device-panel/tree/main/data"
BN_DOMAIN = "battery_notes"
DATA_KEY = f"{DOMAIN}_battery_library"
STORE_KEY = f"{DOMAIN}.battery_library"
STORE_VERSION = 1
# Battery Notes prüft ebenfalls einmal am Tag; öfter ändert sich die Bibliothek nicht nennenswert
REFRESH_S = 24 * 3600
# Nach einem Fehler nicht gleich wieder: erst nach einer Stunde, nach jedem weiteren Fehlschlag doppelt so lange (höchstens einen Tag).
# So fragt keine Installation stündlich vergeblich, wenn die Datei dauerhaft verschwunden ist.
RETRY_S = 3600
# Erste Prüfung nach dem Start: HA soll erst fertig starten, die Datei braucht niemand in der ersten Minute
FIRST_DELAY_S = 90
CHECK_INTERVAL = timedelta(hours=1)
TIMEOUT = ClientTimeout(total=30)
# Heute rund 400 KB; das Zehnfache reicht für Jahre, alles darüber ist sicher keine Bibliothek
MAX_BYTES = 5_000_000
# Typen, die keine Angabe sind: "MANUAL" heisst in Battery Notes "von Hand eintragen"
SKIP_TYPES = frozenset({"manual"})
MAX_TYPE_LEN = 40
MATCH_METHODS = frozenset({"startswith", "endswith", "contains"})
# Suche im Geräte-Fenster: höchstens so viele Treffer zeigen, höchstens so viele Wörter auswerten
SEARCH_LIMIT = 60
SEARCH_WORDS = 6
# Suche ohne geladene Bibliothek: höchstens ein Versuch pro Minute
ON_DEMAND_PAUSE_S = 60


class LibDevice(NamedTuple):
    """Ein Eintrag der Bibliothek, so knapp gespeichert, wie die Zuordnung ihn braucht."""

    manufacturer: str
    model: str
    method: str | None
    model_id: str | None
    hw_version: str | None
    battery_type: str
    quantity: int

    @property
    def text(self) -> str:
        """Typ und Anzahl wie der Sensor von Battery Notes: "2× AAA", bei einer Batterie nur "CR2032"."""
        return f"{self.quantity}× {self.battery_type}" if self.quantity > 1 else self.battery_type


async def _async_download(hass: HomeAssistant) -> tuple[bytes | None, str | None]:
    """Die Datei holen; (Inhalt, Fehler). Eigene Funktion, damit Tests sie ersetzen können (kein Netz in Tests)."""
    try:
        async with async_get_clientsession(hass).get(URL, timeout=TIMEOUT) as resp:
            if resp.status >= 400:
                return None, f"HTTP {resp.status}"
            raw = await read_limited(resp, MAX_BYTES)
    except (asyncio.TimeoutError, ClientError) as err:
        return None, str(err) or type(err).__name__
    return (raw, None) if raw is not None else (None, "too large")


def parse_library(data: Any) -> tuple[list[LibDevice], set[str]]:
    """Geräte und ausgenommene Integrationen aus der Datei; ungültige Einträge fallen einzeln weg (wie bei Battery Notes)."""
    if not isinstance(data, dict) or not isinstance(data.get("devices"), list):
        raise ValueError("no devices list")
    devices: list[LibDevice] = []
    for item in data["devices"]:
        if not isinstance(item, dict):
            continue
        manufacturer, model, battery_type = item.get("manufacturer"), item.get("model"), item.get("battery_type")
        if not all(isinstance(x, str) and x.strip() for x in (manufacturer, model, battery_type)):
            continue
        optional = [item.get(key) for key in ("model_match_method", "model_id", "hw_version")]
        if any(x is not None and not isinstance(x, str) for x in optional):
            continue
        method, model_id, hw_version = optional
        if method is not None and method not in MATCH_METHODS:
            continue
        quantity = item.get("battery_quantity", 1)
        if isinstance(quantity, bool) or not isinstance(quantity, int) or not 1 <= quantity <= 99:
            continue
        battery_type = battery_type.strip()
        if battery_type.casefold() in SKIP_TYPES or len(battery_type) > MAX_TYPE_LEN or not battery_type.isprintable():
            continue
        devices.append(LibDevice(manufacturer, model, method, model_id, hw_version, battery_type, quantity))
    ignored = {str(x).casefold() for x in data.get("ignored_domains") or [] if isinstance(x, str)}
    return devices, ignored


def _basic(lib: LibDevice, model: str) -> bool:
    want, have = lib.model.casefold(), model.casefold()
    if lib.method == "startswith":
        return have.startswith(want)
    if lib.method == "endswith":
        return have.endswith(want)
    if lib.method == "contains":
        return want in have
    return have == want


def _cf(value: str | None) -> str:
    return (value or "").casefold()


def match(candidates: list[LibDevice], model: str, model_id: str | None, hw_version: str | None) -> LibDevice | None:
    """Der passende Eintrag nach den Regeln von Battery Notes (Hersteller schon gefiltert); None ohne oder bei widersprüchlichen Treffern."""
    found = [x for x in candidates if _basic(x, model)]
    if not found:
        return None
    if model_id is None and hw_version is None:
        # Ohne eigene Angaben nur allgemeine Einträge (ohne Modell-ID und Hardware-Version)
        found = [x for x in found if x.model_id is None and x.hw_version is None]
        if not found:
            return None
    else:
        found = [
            x
            for x in found
            if not (model_id is None and x.model_id is not None)
            and not (hw_version is None and x.hw_version is not None)
            and not (model_id is not None and x.model_id is not None and _cf(x.model_id) != _cf(model_id))
            and not (hw_version is not None and x.hw_version is not None and _cf(x.hw_version) != _cf(hw_version))
        ]
        if not found:
            return None
    if len(found) > 1:
        partial = [x for x in found if _partial(x, model_id, hw_version)]
        if partial:
            found = partial
            if len(found) > 1:
                full = [x for x in found if _cf(x.hw_version) == _cf(hw_version) and _cf(x.model_id) == _cf(model_id)]
                if full:
                    found = full
    first = found[0]
    # Mehrere Treffer gelten nur, wenn sie gleich sind; sonst lieber keiner als ein falscher
    if any(x != first for x in found[1:]):
        return None
    return first


def _partial(lib: LibDevice, model_id: str | None, hw_version: str | None) -> bool:
    if hw_version is None and model_id is None:
        return lib.hw_version is None and lib.model_id is None
    if hw_version is not None and model_id is not None and _cf(lib.hw_version) == _cf(hw_version) and _cf(lib.model_id) == _cf(model_id):
        return True
    if hw_version is not None and _cf(lib.hw_version) == _cf(hw_version):
        return True
    return model_id is not None and _cf(lib.model_id) == _cf(model_id)


class BatteryLibrary:
    """Hält die Bibliothek, lädt sie bei Bedarf neu und ordnet Geräte zu."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, STORE_VERSION, STORE_KEY)
        self._by_manufacturer: dict[str, list[LibDevice]] = {}
        self._ignored: set[str] = set()
        self.fetched: float | None = None
        self.count = 0
        self.error: str | None = None
        self._attempt: float | None = None
        # Fehlschläge in Folge (für die wachsende Pause) und wann der letzte war (für den Hinweis in den Einstellungen)
        self.fails = 0
        self.failed_at: float | None = None
        self._unsubs: list[CALLBACK_TYPE] = []
        self._task: asyncio.Task | None = None

    # -- Zustand ---------------------------------------------------------------------------------------------------

    def enabled(self) -> bool:
        from .options_api import effective  # noqa: PLC0415 - options_api lädt viel; erst hier, wenn es gebraucht wird

        return bool(effective(self.hass).get(CONF_BATTERY_LIBRARY, True))

    def bn_installed(self) -> bool:
        """Battery Notes eingerichtet: dann gelten seine Werte, die Bibliothek wird weder geladen noch genutzt."""
        return BN_DOMAIN in self.hass.config.components or bool(self.hass.config_entries.async_entries(BN_DOMAIN))

    def active(self) -> bool:
        return self.enabled() and not self.bn_installed()

    def info(self) -> dict[str, Any]:
        """Für die Einstellungen: ob sie gilt, wie viele Geräte sie kennt, wann sie geladen wurde, ein Fehler."""
        return {
            "enabled": self.enabled(),
            "bn_installed": self.bn_installed(),
            "count": self.count,
            "fetched": self.fetched,
            "error": self.error,
            "failed_at": self.failed_at,
            "source": SOURCE_URL,
        }

    def _apply(self, devices: list[LibDevice], ignored: set[str]) -> None:
        by: dict[str, list[LibDevice]] = {}
        for device in devices:
            by.setdefault(device.manufacturer.casefold(), []).append(device)
        self._by_manufacturer, self._ignored, self.count = by, ignored, len(devices)

    # -- Ablauf ----------------------------------------------------------------------------------------------------

    async def async_start(self) -> None:
        stored = await self._store.async_load()
        if isinstance(stored, dict):
            try:
                devices, ignored = parse_library(stored.get("library"))
            except ValueError:
                devices, ignored = [], set()
            if devices:
                self._apply(devices, ignored)
                fetched = stored.get("fetched")
                self.fetched = float(fetched) if isinstance(fetched, (int, float)) else None
        self._unsubs.append(async_track_time_interval(self.hass, self._tick, CHECK_INTERVAL))
        self._unsubs.append(async_call_later(self.hass, FIRST_DELAY_S, self._tick))

    async def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        if self._task is not None and not self._task.done():
            self._task.cancel()
        self._task = None

    @callback
    def _tick(self, _now: Any = None) -> None:
        if self._task is None or self._task.done():
            self._task = self.hass.async_create_background_task(self.async_refresh(), f"{DOMAIN} battery library")

    @callback
    def options_changed(self) -> None:
        """Option eingeschaltet: gleich laden, nicht erst bei der nächsten Stunden-Prüfung."""
        if self.active():
            self._attempt = None
            self.fails = 0
            self._tick()

    def retry_after(self) -> float:
        """Pause nach dem letzten Fehlschlag: 1, 2, 4 … Stunden, höchstens ein Tag."""
        return float(min(RETRY_S * 2 ** max(self.fails - 1, 0), REFRESH_S))

    async def async_refresh(self, force: bool = False, on_demand: bool = False) -> bool:
        """
        Laden, wenn nötig (an, kein Battery Notes, älter als ein Tag, letzter Fehler länger als eine Stunde her). on_demand: die Suche im
        Geräte-Fenster (seit 2.267.0) lädt auch mit Battery Notes, solange der Schalter an ist; die Werte für die Geräte gelten dann trotzdem nicht.
        """
        if not (self.enabled() if on_demand else self.active()):
            return False
        now = time.time()
        if not force:
            if self.fetched is not None and now - self.fetched < REFRESH_S:
                return False
            if self._attempt is not None and now - self._attempt < self.retry_after():
                return False
        self._attempt = now
        raw, error = await _async_download(self.hass)
        data: Any = None
        if error is None:
            try:
                data = json.loads(raw or b"")
                devices, ignored = parse_library(data)
                if not devices:
                    error = "no devices"
            except (ValueError, UnicodeDecodeError) as err:
                error = str(err) or type(err).__name__
        if error is not None:
            # Die alte Fassung bleibt gültig; ein Fehler kommt nur in die Einstellungen und ins Debug-Protokoll
            self.error, self.failed_at = error, now
            self.fails += 1
            _LOGGER.debug("Battery library not loaded: %s", error)
            return False
        self._apply(devices, ignored)
        self.fetched, self.error, self.failed_at, self.fails = now, None, None, 0
        # Gespeichert wird die Datei, wie sie kam, nur ohne Unbekanntes: so liest der nächste Start sie mit denselben Regeln
        await self._store.async_save({"fetched": now, "library": {"ignored_domains": sorted(ignored), "devices": data["devices"]}})
        _LOGGER.debug("Battery library loaded: %s devices", self.count)
        return True

    # -- Suche (seit 2.267.0) ---------------------------------------------------------------------------------------

    async def async_ensure_loaded(self) -> None:
        """
        Für die Suche: ist nichts geladen, einmal laden (auch mit Battery Notes); nach einem Fehlschlag nicht bei jedem Tastendruck. Ein Stand, der
        älter als ein Tag ist, wird im Hintergrund erneuert (mit Battery Notes läuft kein Zeitgeber); gesucht wird solange im alten.
        """
        if not self.enabled():
            return
        if self.count:
            if self.fetched is not None and time.time() - self.fetched >= REFRESH_S and (self._task is None or self._task.done()):
                self._task = self.hass.async_create_background_task(self.async_refresh(on_demand=True), f"{DOMAIN} battery library")
            return
        # Lädt gerade jemand (der Zeitgeber oder eine andere Suche), darauf warten statt "nichts geladen" zu antworten. asyncio.wait statt await:
        # wird der Abruf beim Entladen abgebrochen, bekommt die Suche trotzdem ihre Antwort.
        if self._task is not None and not self._task.done():
            await asyncio.wait({self._task})
            return
        if self._attempt is not None and time.time() - self._attempt < ON_DEMAND_PAUSE_S:
            return
        self._task = self.hass.async_create_background_task(self.async_refresh(force=True, on_demand=True), f"{DOMAIN} battery library")
        await asyncio.wait({self._task})

    def search(self, query: str, prefer: str | None = None, limit: int = SEARCH_LIMIT) -> tuple[list[dict[str, Any]], int]:
        """
        Einträge, in denen alle Wörter vorkommen (Hersteller, Modell, Modell-ID, Hardware, Typ; Gross- und Kleinschreibung egal).
        Einträge des Herstellers prefer zuerst, sonst nach Hersteller und Modell. Gibt (höchstens limit Treffer, Zahl aller Treffer) zurück.
        """
        words = [w for w in str(query or "").casefold().split() if w][:SEARCH_WORDS]
        if not words or not self._by_manufacturer:
            return [], 0
        found: list[LibDevice] = []
        for devices in self._by_manufacturer.values():
            for device in devices:
                hay = " ".join(x for x in (device.manufacturer, device.model, device.model_id, device.hw_version, device.text) if x).casefold()
                if all(w in hay for w in words):
                    found.append(device)
        own = (prefer or "").casefold()
        found.sort(key=lambda x: (x.manufacturer.casefold() != own, x.manufacturer.casefold(), x.model.casefold(), x.model_id or "", x.hw_version or ""))
        items = [
            {"manufacturer": x.manufacturer, "model": x.model, "model_id": x.model_id or None, "hw_version": x.hw_version or None, "type": x.text}
            for x in found[:limit]
        ]
        return items, len(found)

    # -- Zuordnung -------------------------------------------------------------------------------------------------

    def lookup(self, device: dr.DeviceEntry, domain: str | None = None) -> str | None:
        """Typ und Anzahl für ein Gerät, None ohne Treffer oder ohne Bibliothek. Ob sie gilt (active), prüft der Aufrufer einmal für alle."""
        if not self._by_manufacturer:
            return None
        if not device.manufacturer or not device.model:
            return None
        if domain and domain.casefold() in self._ignored:
            return None
        candidates = self._by_manufacturer.get(device.manufacturer.casefold())
        if not candidates:
            return None
        found = match(candidates, device.model, getattr(device, "model_id", None), device.hw_version)
        return found.text if found else None


def get(hass: HomeAssistant) -> BatteryLibrary | None:
    return hass.data.get(DATA_KEY)


def library_type(hass: HomeAssistant, device_id: str) -> str | None:
    """Typ eines einzelnen Geräts aus der Bibliothek (für die Batterie-Meldung); None, wenn sie nicht gilt oder nichts passt."""
    library = get(hass)
    if library is None or not library.active():
        return None
    device = dr.async_get(hass).async_get(device_id)
    if device is None:
        return None
    from .devices import primary_domain  # noqa: PLC0415 - devices importiert dieses Modul

    return library.lookup(device, primary_domain(hass, device))
