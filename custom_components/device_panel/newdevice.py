"""
Push bei neuen Geräten (seit 1.24.0, Reiter "Neu" in "Überwachung und
Meldungen"): Legt Home Assistant ein Gerät an, merkt sich das Panel es und
meldet nach dem Sammelfenster (Minuten) alle, die inzwischen dazukamen, in
einer Meldung. Das Fenster gibt auch Bereich, Hersteller und Modell Zeit, sich
zu füllen; eine neu hinzugefügte Integration mit vielen Geräten ergibt eine
Sammelmeldung statt vieler. Gemeldet werden nur Geräte, die nach dem
Einschalten entstehen. Nicht gemeldet werden ausgeblendete, deaktivierte und
Dienst-Geräte, ausgeschlossene Integrationen und Geräte einer Integration,
die pro Integration auf "keine neuen Geräte melden" steht. Optional eine
anhaltende Benachrichtigung in HA mit den zuletzt gefundenen Geräten (bleibt,
bis sie weggeklickt wird).
"""

from __future__ import annotations

import time
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store

from . import activity, push, push_icon
from .const import (
    CONF_NEW_EXCLUDE,
    CONF_NEW_FIELDS,
    CONF_NEW_PERSISTENT,
    CONF_NEW_WINDOW,
    CONF_NOTIFY_CLICK,
    CONF_NOTIFY_NEW,
    DOMAIN,
    NEW_RECENT_MAX,
    NOTIFY_NONE,
    PERSISTENT_NEW_ID,
    STORAGE_VERSION,
)
from .devices import async_device_facts, primary_domain, shown_devices
from .scope import listed
from .options_api import notify_target, effective

STORE_KEY = f"{DOMAIN}.new"


class NewDeviceNotifier:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORE_KEY)
        # Seit der letzten Meldung angelegte Geräte (ID -> Zeitpunkt).
        self._pending: dict[str, float] = {}
        # Zuletzt gefundene Geräte für die anhaltende Benachrichtigung.
        self._recent: list[dict[str, Any]] = []
        self._shown = False
        self._unsubs: list[CALLBACK_TYPE] = []
        self._unsub_timer: CALLBACK_TYPE | None = None

    @property
    def pending(self) -> dict[str, float]:
        return self._pending

    async def async_start(self) -> None:
        stored = await self._store.async_load() or {}
        if isinstance(stored, dict) and isinstance(raw := stored.get("recent"), list):
            self._recent = [r for r in raw if isinstance(r, dict) and isinstance(r.get("id"), str)][:NEW_RECENT_MAX]
        # Vor dem Neustart gefunden, aber noch nicht gemeldet (typisch direkt nach dem Einrichten einer Integration)
        if isinstance(stored, dict) and isinstance(raw := stored.get("pending"), dict):
            self._pending = {k: float(v) for k, v in raw.items() if isinstance(k, str) and isinstance(v, (int, float))}
        self._unsubs.append(async_at_started(self.hass, self._on_started))
        self._unsubs.append(self.hass.bus.async_listen(dr.EVENT_DEVICE_REGISTRY_UPDATED, self._on_registry))
        self._unsubs.append(persistent_notification.async_register_callback(self.hass, self._on_notification))

    @callback
    def _on_started(self, _hass: HomeAssistant) -> None:
        """Erst jetzt: vorher sind die Dienste der Handys nicht angemeldet. Vom Zeitfenster gilt der Rest, mindestens eine Minute."""
        if not self._pending or self._unsub_timer is not None:
            return
        opts = effective(self.hass)
        if not opts[CONF_NOTIFY_NEW]:
            self._pending = {}
            self._save()
            return
        left = min(self._pending.values()) + opts[CONF_NEW_WINDOW] * 60 - time.time()
        self._unsub_timer = async_call_later(self.hass, max(60.0, min(left, opts[CONF_NEW_WINDOW] * 60)), self._on_timer)

    @callback
    def _on_registry(self, event: Event) -> None:
        if event.data.get("action") != "create":
            return
        opts = effective(self.hass)
        if not opts[CONF_NOTIFY_NEW]:
            return
        self._pending.setdefault(event.data["device_id"], time.time())
        self._save()
        # Das Fenster beginnt mit dem ersten neuen Gerät.
        if self._unsub_timer is None:
            self._unsub_timer = async_call_later(self.hass, opts[CONF_NEW_WINDOW] * 60, self._on_timer)

    @callback
    def _on_timer(self, _now: Any) -> None:
        self._unsub_timer = None
        self.hass.async_create_task(self.async_flush())

    @callback
    def _on_notification(self, update_type: persistent_notification.UpdateType, items: dict[str, Any]) -> None:
        """Wer unsere Meldung wegklickt, will Ruhe: die Liste der zuletzt gefundenen beginnt neu."""
        if PERSISTENT_NEW_ID not in items:
            return
        self._shown = update_type != persistent_notification.UpdateType.REMOVED
        if update_type == persistent_notification.UpdateType.REMOVED and self._recent:
            self._recent = []
            self._save()

    async def async_options_changed(self) -> None:
        opts = effective(self.hass)
        if not opts[CONF_NOTIFY_NEW]:
            # Ausgeschaltet: nichts Offenes mehr melden.
            if self._pending:
                self._pending = {}
                self._save()
            if self._unsub_timer is not None:
                self._unsub_timer()
                self._unsub_timer = None

    async def async_stop(self) -> None:
        if self._unsub_timer is not None:
            self._unsub_timer()
            self._unsub_timer = None
        for unsub in self._unsubs:
            unsub()
        self._unsubs = []
        # Sofort schreiben: ein verzögerter Termin legte die Datei nach dem
        # Entfernen der Integration sonst neu an.
        await self._store.async_save(self._data())

    def _data(self) -> dict[str, Any]:
        return {"recent": self._recent, "pending": self._pending}

    def _save(self) -> None:
        self._store.async_delay_save(self._data, 1)

    async def async_flush(self) -> None:
        """Gesammelte Geräte melden: ein Gerät einzeln, mehrere in einer Meldung."""
        hass = self.hass
        ids = list(self._pending)
        self._pending = {}
        if ids:
            self._save()
        opts = effective(hass)
        if not ids or not opts[CONF_NOTIFY_NEW]:
            return
        # Nur, was das Panel zeigt (nicht ausgeblendet, nicht deaktiviert, Integration nicht ausgeschlossen).
        shown = {device.id: device for device, _entries in shown_devices(hass, opts)}
        excluded = set(opts[CONF_NEW_EXCLUDE])
        items: list[dict[str, Any]] = []
        for dev in ids:
            device = shown.get(dev)
            if device is None or listed(excluded, primary_domain(hass, device)):
                continue
            items.append({"id": dev, "name": device.name_by_user or device.name or dev, **await async_device_facts(hass, device, opts)})
        if not items:
            return
        for i in items:
            activity.record(hass, "info", "new", "new_no_target" if notify_target(opts, "new") == NOTIFY_NONE else "new_found", i["name"], i["id"])
        if notify_target(opts, "new") != NOTIFY_NONE:
            await self._async_push(opts, items)
        if opts[CONF_NEW_PERSISTENT]:
            self._update_persistent(items)

    def parts(self, opts: dict[str, Any], item: dict[str, Any]) -> list[str]:
        """Inhalt der Meldung nach "Inhalt der Meldung", in fester Folge."""
        out: list[str] = []
        for field in opts[CONF_NEW_FIELDS]:
            if field in ("area", "integration", "model"):
                out.append(item.get(field) or "")
            elif field == "connection" and item.get("connection"):
                out.append(push.text(self.hass, f"conn_{item['connection']}"))
        return [p for p in out if p]

    async def _async_push(self, opts: dict[str, Any], items: list[dict[str, Any]]) -> None:
        hass = self.hass
        target = notify_target(opts, "new")
        if len(items) > 1:
            # Mehrere: eine Sammelmeldung, je Gerät der Name, die Angaben in Klammern.
            lines = []
            for i in items:
                extra = self.parts(opts, i)
                lines.append(f"{i['name']} ({', '.join(extra)})" if extra else i["name"])
            await push.async_push(
                hass, target, push.title(hass, opts, "new", "new_title_many", count=len(items)), ", ".join(lines),
                push.notification_data(
                    hass, f"{DOMAIN}_new", push.panel_url(), icon=await push_icon.async_common_icon(hass, [i["domain"] for i in items])
                ),
                topic="new", quiet={"label": ", ".join(i["name"] for i in items)}, devices=[i["id"] for i in items],
            )
            return
        item = items[0]
        message = " · ".join(self.parts(opts, item)) or push.text(hass, "new_found")
        url = push.device_url(opts[CONF_NOTIFY_CLICK], item["id"])
        await push.async_push(
            hass, target, push.title(hass, opts, "new", "new_title", name=item["name"]), message,
            push.notification_data(hass, f"{DOMAIN}_new_{item['id']}", url, icon=await push_icon.async_integration_icon(hass, item["domain"])),
            topic="new", quiet={"label": item["name"]}, devices=[item["id"]],
        )

    def _update_persistent(self, items: list[dict[str, Any]]) -> None:
        """Anhaltende Benachrichtigung: die zuletzt gefundenen Geräte, neueste zuerst."""
        hass = self.hass
        now = time.time()
        found = [{"id": i["id"], "name": i["name"], "area": i.get("area"), "integration": i.get("integration"), "at": now} for i in items]
        known = {r["id"] for r in found}
        self._recent = (found + [r for r in self._recent if r["id"] not in known])[:NEW_RECENT_MAX]
        lines = [
            "- " + " · ".join(x for x in (f"[{push.md_text(r['name'])}]({push.panel_url(r['id'])})", push.md_text(r.get("integration")), push.md_text(r.get("area"))) if x)
            for r in self._recent
        ]
        message = "\n".join([push.text(hass, "new_persistent_intro"), "", *lines, "", push.text(hass, "new_persistent_outro")])
        persistent_notification.async_create(hass, message, push.text(hass, "new_persistent_title"), PERSISTENT_NEW_ID)
        self._shown = True
        self._save()
