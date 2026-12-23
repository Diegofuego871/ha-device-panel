"""
App "Updates" (seit 2.164.0 als "Geräte-Updates", seit 2.188.0 für alle Updates): alle offenen Updates auf einmal starten.

Das Panel zeigt alle Update-Entitäten, die Home Assistant kennt (Geräte, Apps, HACS, Home Assistant Core, Betriebssystem, Supervisor), der Benutzer
wählt aus und startet. Updates, die Home Assistant oder den Rechner neu starten (Core, Betriebssystem), laufen zuletzt und allein, und nur eines je
Start: der Neustart beendet die Warteschlange (sie liegt im Arbeitsspeicher). Ein App-Update hält die Ausfall-Meldungen aller Geräte zurück. Der Server arbeitet die Auswahl als Warteschlange ab, damit sie auch weiterläuft, wenn das Fenster zu ist: höchstens drei
Updates gleichzeitig und höchstens eines je Integration (parallele Updates bei Zigbee oder Z-Wave bremsen das Funknetz). Jedes Update
startet über device_update.async_install; damit ruhen auch die Ausfall-Meldungen des Geräts während des Updates und kurz danach.
Der Fortschritt (Prozent) kommt im Panel direkt aus dem Zustand der Update-Entität; hier steht nur, was der Server weiss: wartet, läuft,
fertig, fehlgeschlagen.
"""

from __future__ import annotations

import time
from collections.abc import Mapping
from functools import partial
from typing import Any

from homeassistant.const import STATE_OFF, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import CALLBACK_TYPE, Context, Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later, async_track_state_change_event

from . import activity
from .const import DOMAIN
from .device_update import FEATURE_BACKUP, FEATURE_INSTALL, HOLD_ALL, UpdateError, async_install_entity
from .updates import update_kind

DATA_UPDATE_QUEUE = f"{DOMAIN}_update_queue"

MAX_PARALLEL = 3
# Läuft nach dem Start nichts (kein Fortschritt, kein Neustart des Geräts), gilt das Update als fehlgeschlagen
NO_PROGRESS_SECONDS = 10 * 60
# Nach dem Update steht die Entität oft noch eine Weile auf "Update verfügbar" (die Integration holt die neue Version erst, wenn das Gerät
# wieder da ist, oder meldet "läuft nicht mehr", bevor es neu startet). Erst wenn sie so lange ohne Fortschritt auf "verfügbar" bleibt und
# die Version dieselbe ist, gilt das Update als fehlgeschlagen. Kommt später "aktuell" oder eine neue Version, gilt es als fertig.
SETTLE_SECONDS = 5 * 60
# Neustart nach den Updates (seit 2.261.0): so lange nach dem letzten fertigen Update noch abwarten, ob die Warteschlange wirklich leer bleibt
RESTART_DELAY_SECONDS = 10
# Höchstdauer eines Updates
MAX_SECONDS = 60 * 60
# Fertige und fehlgeschlagene Einträge bleiben so lange sichtbar
KEEP_SECONDS = 60 * 60


# Updates, die Home Assistant oder den Rechner neu starten: laufen zuletzt und allein
RESTART_IDS = frozenset({"update.home_assistant_core_update", "update.home_assistant_operating_system_update"})
KIND_ORDER = {"core": 0, "addons": 1, "hacs": 2, "devices": 3}


def _needs_restart(kind: str, attrs: Mapping[str, Any]) -> bool:
    """
    Danach muss Home Assistant neu starten, tut es aber nicht von selbst: nur Integrationen aus HACS oder dem Marketplace (bis dahin läuft der alte Code).
    Beide setzen entity_picture nur bei Integrationen, nie bei Karten, Themes oder Vorlagen (HACS update.py, core marketplace/update.py). Firmware, Apps
    und Supervisor brauchen keinen.
    """
    return kind == "hacs" and bool(attrs.get("entity_picture"))


def available(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Offene Updates, die sich installieren lassen: Geräte, Apps, HACS, Home Assistant (nach Art, Integration und Name)."""
    registry = er.async_get(hass)
    out: list[dict[str, Any]] = []
    for state in hass.states.async_all("update"):
        entry = registry.async_get(state.entity_id)
        if entry is None or entry.disabled_by or state.state != "on":
            continue
        kind = update_kind(hass, state.entity_id)
        features = int(state.attributes.get("supported_features") or 0)
        if not features & FEATURE_INSTALL:
            continue
        attrs = state.attributes
        out.append(
            {
                "entity_id": state.entity_id,
                "device_id": entry.device_id,
                "platform": entry.platform,
                "kind": kind,
                "restart": state.entity_id in RESTART_IDS,
                "needs_restart": _needs_restart(kind, attrs),
                "features": features,
                "installed": attrs.get("installed_version"),
                "latest": attrs.get("latest_version"),
                "title": str(attrs.get("title") or attrs.get("friendly_name") or state.entity_id),
            }
        )
    return sorted(out, key=lambda i: (i["restart"], KIND_ORDER[i["kind"]], i["platform"], i["title"].lower()))


class UpdateQueue:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.items: dict[str, dict[str, Any]] = {}
        self._unsub: CALLBACK_TYPE | None = None
        self._pumping = False
        # Entladen: noch laufende Dienste melden ihr Ende, starten aber nichts mehr
        self._stopped = False
        # Wer den Start auslöste (Logbuch von Home Assistant)
        self._context: Context | None = None
        # Neustart von Home Assistant, sobald alle eingereihten Updates durch sind (seit 2.261.0); gilt für den laufenden Start und ist danach wieder aus
        self.restart_after = False
        self._restart_cancel: CALLBACK_TYPE | None = None
        self._restart_ids: set[str] = set()
        # Der Neustart entfiel, weil ein Update scheiterte: gelingt dessen Wiederholung, wird er nachgeholt
        self._restart_skipped = False

    def snapshot(self) -> list[dict[str, Any]]:
        now = time.time()
        for eid in [e for e, i in self.items.items() if i["status"] in ("done", "failed") and now - i["ended"] > KEEP_SECONDS]:
            del self.items[eid]
        keys = ("entity_id", "device_id", "platform", "kind", "restart", "status", "error", "installed", "latest", "title", "settling")
        return [{k: i[k] for k in keys} for i in self.items.values()]

    def enqueue(self, entity_ids: list[str], backup: bool, restart_after: bool = False, context: Context | None = None) -> list[dict[str, Any]]:
        """Gewählte Updates einreihen; was schon wartet oder läuft, bleibt wie es ist; Fertiges und Fehlgeschlagenes wird neu eingereiht."""
        by_id = {u["entity_id"]: u for u in available(self.hass)}
        self._context = context
        # Der Wunsch "danach neu starten" gilt für den ganzen Durchgang: "Erneut versuchen" (oder ein zweites Fenster) hebt ihn nicht auf, solange
        # noch etwas läuft, und nach einem Fehlschlag lebt er mit der Wiederholung wieder auf
        going = self.restart_after and any(i["status"] in ("waiting", "running") for i in self.items.values())
        again = self._restart_skipped and bool(entity_ids) and all(e in self._restart_ids and self.items.get(e, {}).get("status") == "failed" for e in entity_ids)
        if self.restart_after and self._restart_cancel is not None:
            going = True  # die kurze Frist vor dem Neustart
        restart_after = bool(restart_after) or going or again
        before = set(self._restart_ids) if going or again else set()
        # Nur ein Update, das neu startet, je Start: danach ist die Warteschlange weg; ein zweites (Core und Betriebssystem) bliebe liegen
        restart_taken = any(i["restart"] and i["status"] in ("waiting", "running") for i in self.items.values())
        for eid in sorted(entity_ids, key=lambda e: by_id.get(e, {}).get("restart", False)):
            cur = self.items.get(eid)
            if eid not in by_id or (cur and cur["status"] in ("waiting", "running")):
                continue
            u = by_id[eid]
            if u["restart"]:
                if restart_taken:
                    continue
                restart_taken = True
            self.items[eid] = {**u, "backup": backup, "context": context, "status": "waiting", "error": None, "seen": False, "settling": False, "started": 0.0, "ended": 0.0, "cancel": [], "settle_cancel": None}
        # Nur wenn wirklich etwas eingereiht wurde; ein Update, das selbst neu startet (Core, Betriebssystem), braucht den Schalter nicht
        queued = any(i["status"] in ("waiting", "running") for i in self.items.values())
        self.restart_after = restart_after and queued and not any(i["restart"] and i["status"] in ("waiting", "running") for i in self.items.values())
        # Nur die Updates dieses Starts entscheiden (ein altes, fehlgeschlagenes aus einem früheren Start bleibt unbeachtet)
        self._restart_ids = before | {e for e, i in self.items.items() if i["status"] in ("waiting", "running")} if self.restart_after else set()
        # Ohne eine Integration darunter bringt der Neustart nichts (seit 2.269.0; der Schalter erscheint dann auch nicht)
        if not any(self.items.get(e, {}).get("needs_restart") for e in self._restart_ids):
            self.restart_after = False
            self._restart_ids = set()
        self._restart_skipped = False
        self._listen()
        self._pump()
        return self.snapshot()

    def _listen(self) -> None:
        if self._unsub:
            self._unsub()
        self._unsub = async_track_state_change_event(self.hass, list(self.items), self._on_state)

    def _pump(self) -> None:
        if self._pumping or self._stopped:
            return
        self._pumping = True
        try:
            # Endete eines sofort, macht es vielleicht einem früheren Eintrag Platz (Core wartet, bis alles andere durch ist): nochmals durchgehen
            while self._pump_once():
                pass
        finally:
            self._pumping = False

    def _pump_once(self) -> bool:
        """Ein Durchgang; True, wenn dabei ein Eintrag sofort endete."""
        ended = False
        running = [i for i in self.items.values() if i["status"] == "running"]
        busy = {i["platform"] for i in running}
        for item in self.items.values():
            if len(running) >= MAX_PARALLEL:
                break
            if item["status"] != "waiting" or item["platform"] in busy:
                continue
            # Ein Update mit Neustart (Core, Betriebssystem) beginnt erst, wenn alles andere durch ist, und läuft allein
            if item["restart"] and any(i is not item and i["status"] in ("waiting", "running") for i in self.items.values()):
                continue
            if any(i["restart"] and i["status"] == "running" for i in self.items.values()):
                break
            state = self.hass.states.get(item["entity_id"])
            if state is not None and (state.state == STATE_OFF or (item["installed"] is not None and state.attributes.get("installed_version") not in (None, item["installed"]))):
                # Inzwischen anderswo eingespielt: erledigt, kein Fehler
                self._end(item, "done", pump=False)
                ended = True
                continue
            # Zuerst als laufend führen: eine Aufgabe, die sofort anläuft, meldet ihren Fehler schon während async_install
            item["status"] = "running"
            item["started"] = time.time()
            # Zurückhaltung der Ausfall-Meldungen: ein Gerät für sein Update, eine App für alle Geräte (Geräte hängen an ihr), sonst nichts
            hold = item["device_id"] if item["kind"] == "devices" and item["device_id"] else HOLD_ALL if item["kind"] == "addons" else None
            try:
                async_install_entity(
                    self.hass,
                    item["entity_id"],
                    hold,
                    bool(item["backup"]) and bool(item["features"] & FEATURE_BACKUP),
                    lambda msg, i=item: self._service_error(i, msg),
                    item["context"],
                )
            except UpdateError as err:
                self._end(item, "failed", str(err), pump=False)
                ended = True
                continue
            if item["status"] != "running":
                ended = True
                continue
            # Die Termine müssen callbacks sein (partial auf eine @callback-Methode): eine einfache lambda liefe als Executor-Job in einem Thread,
            # und der Start des nächsten Updates von dort bricht ab (Home Assistant erlaubt hass.async_create_task nur in der Ereignisschleife)
            item["cancel"] = [
                async_call_later(self.hass, NO_PROGRESS_SECONDS, partial(self._timeout, item, False)),
                async_call_later(self.hass, MAX_SECONDS, partial(self._timeout, item, True)),
            ]
            running.append(item)
            busy.add(item["platform"])
        return ended

    @callback
    def _timeout(self, item: dict[str, Any], hard: bool, _now: Any = None) -> None:
        if item["status"] == "running" and (hard or not item["seen"]):
            self._end(item, "failed", "timeout" if hard else "no progress")

    def _service_error(self, item: dict[str, Any], message: str) -> None:
        """Die Integration hat den Start abgelehnt oder das Update mit einem Fehler beendet: der Text ist der Grund."""
        if item["status"] == "running":
            self._end(item, "failed", message[:300])

    def _unsettle(self, item: dict[str, Any]) -> None:
        if item.get("settle_cancel"):
            item["settle_cancel"]()
        item.update(settle_cancel=None, settling=False)

    def _settle(self, item: dict[str, Any]) -> None:
        """Wieder "verfügbar" ohne Fortschritt: noch eine Frist, ob die Entität doch noch auf "aktuell" fällt."""
        self._unsettle(item)
        item["settling"] = True
        item["settle_cancel"] = async_call_later(self.hass, SETTLE_SECONDS, partial(self._settled, item))

    @callback
    def _settled(self, item: dict[str, Any], _now: Any = None) -> None:
        item.update(settle_cancel=None, settling=False)
        if item["status"] == "running":
            self._end(item, "failed", "update failed")

    def _end(self, item: dict[str, Any], status: str, error: str | None = None, pump: bool = True) -> None:
        for cancel in item.get("cancel", []):
            cancel()
        self._unsettle(item)
        item.update(status=status, error=error, ended=time.time(), cancel=[])
        if pump:
            self._pump()
        self._check_restart()

    @callback
    def _on_state(self, event: Event) -> None:
        item = self.items.get(event.data["entity_id"])
        if item is None or item["status"] not in ("running", "failed"):
            return
        new = event.data.get("new_state")
        version = new.attributes.get("installed_version") if new is not None else None
        # Fertig: die Entität steht auf "aktuell" oder die installierte Version hat sich geändert; das gilt auch noch für ein schon als
        # fehlgeschlagen gemeldetes Update (die Integration meldet das Ergebnis manchmal erst Minuten später)
        if new is None or new.state == STATE_OFF or (version is not None and item["installed"] is not None and version != item["installed"]):
            self._end(item, "done")
            return
        if item["status"] != "running":
            return
        self._unsettle(item)
        if new.attributes.get("in_progress") or new.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            item["seen"] = True
        elif item["seen"]:
            self._settle(item)

    def _check_restart(self) -> None:
        """Sind alle Updates durch und der Nutzer wollte den Neustart, kurz abwarten und dann neu starten (nicht, wenn eines fehlgeschlagen ist)."""
        if not self.restart_after or self._stopped:
            return
        if any(i["status"] in ("waiting", "running") for i in self.items.values()):
            if self._restart_cancel:
                self._restart_cancel()
                self._restart_cancel = None
            return
        if self._restart_cancel:
            return
        self._restart_cancel = async_call_later(self.hass, RESTART_DELAY_SECONDS, self._restart_now)

    @callback
    def _restart_now(self, _now: Any = None) -> None:
        self._restart_cancel = None
        if not self.restart_after or any(i["status"] in ("waiting", "running") for i in self.items.values()):
            return
        self.restart_after = False
        mine = [i for e, i in self.items.items() if e in self._restart_ids]
        failed = sum(1 for i in mine if i["status"] == "failed")
        done = any(i["status"] == "done" for i in mine)
        if failed or not done:
            if failed:
                self._restart_skipped = True
                activity.record(self.hass, "warning", "updates", "queue_restart_skipped", "Device Panel", None, count=failed)
            return
        activity.record(self.hass, "info", "updates", "queue_restart", "Device Panel")
        self.hass.async_create_task(self.hass.services.async_call("homeassistant", "restart", {}, blocking=False, context=self._context))

    def stop(self) -> None:
        self._stopped = True
        if self._restart_cancel:
            self._restart_cancel()
            self._restart_cancel = None
        if self._unsub:
            self._unsub()
            self._unsub = None
        for item in self.items.values():
            for cancel in item.get("cancel", []):
                cancel()
            self._unsettle(item)


def get_queue(hass: HomeAssistant) -> UpdateQueue:
    queue = hass.data.get(DATA_UPDATE_QUEUE)
    if queue is None:
        queue = hass.data[DATA_UPDATE_QUEUE] = UpdateQueue(hass)
    return queue
