"""
Empfängergruppen (seit 2.248.0): eigene Benachrichtigungsgruppen als eigener Dienst "notify.<name>".

Warum ein eigener Dienst: Die Gruppe aus "Einstellungen › Helfer › Gruppe" besteht aus Benachrichtigungs-ENTITÄTEN; die Companion-App hat nur den
alten Dienst "notify.mobile_app_*". Eine Helfer-Gruppe kann darum keine Handys enthalten. Die Gruppe hier ist ein Dienst und steht damit in ganz
Home Assistant bereit (auch in Automationen) und in jeder Auswahl eines Push-Ziels, wie jeder andere Empfänger.

Sicherheitsregeln (abgestimmt mit der Schwester-Integration Alarmageddon, dort geprüft; gelten hier ebenso, denn auch Ausfallmeldungen sind wichtig):
- Jedes Mitglied wird einzeln aufgerufen, mit eigenem Zeitlimit und eigenem try/except: ein fehlendes, scheiterndes oder hängendes Mitglied hält die
  übrigen nie auf. Ins Log nur Gruppenname, Dienst und Ausnahmetyp, nie der Inhalt der Meldung.
- message, title und data gehen unverändert weiter (data trägt Aktionsknöpfe und kritische Push-Meldungen).
- Keine Schleifen: eine Gruppe in einer Gruppe wird beim Speichern abgelehnt; zur Laufzeit schützt ein ContextVar-Stapel (die Gruppen, durch die der
  aktuelle Aufruf schon läuft) gegen den Fall, dass ein fremder Dienst die Gruppe wieder aufruft. Ein "läuft gerade"-Flag taugt nicht (zwei
  Automationen gleichzeitig würden sich sperren).
- Nie einen fremden Dienst überschreiben: ein Name, den es als Dienst schon gibt (auch "notify", "send_message", "persistent_notification"), wird beim
  Anlegen abgelehnt. Erscheint der Name erst nach dem Speichern, bleibt die Gruppe unangemeldet ("registered": false) statt zu überschreiben.
- Der Name ist nach dem Anlegen fest (er ist der Dienstname; Automationen und gespeicherte Ziele verweisen darauf), die Mitglieder sind jederzeit
  änderbar. Ein Mitglied, das schon in der Gruppe stand und gerade fehlt (Handy aus, App nicht geladen), bleibt beim Speichern; ein NEUES muss als Dienst existieren.
- Grenzen: höchstens MAX_GROUPS Gruppen, MAX_MEMBERS Mitglieder, Name NAME_MAX Zeichen; gespeicherte Werte (auch aus einer Sicherung) prüft valid_groups.

Gruppen, die Home Assistant selbst mitbringt ("notify: - platform: group"), lassen sich nur lesen (interne Schnittstelle: alles in try/except; fehlt oder
ändert sich etwas, bleibt die Liste leer, nie ein Fehler). Gruppen der Helfer (Entitäten) bleiben weg.
"""

from __future__ import annotations

import asyncio
from contextvars import ContextVar
import logging
import re
import secrets
from typing import Any

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers.storage import Store
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import slugify
import voluptuous as vol

from .const import DATA_RECIPIENT_GROUPS, DOMAIN, STORAGE_VERSION

_LOGGER = logging.getLogger(__name__)

STORE_KEY = f"{DOMAIN}.recipient_groups"
MAX_GROUPS = 20
MAX_MEMBERS = 20
NAME_MAX = 40
CALL_TIMEOUT_S = 10.0
# Dienste von notify, die keine Empfänger sind oder dem System gehören (nie als Gruppenname, nie als Mitglied)
RESERVED = frozenset({"notify", "send_message", "persistent_notification"})
_MEMBER_RE = re.compile(r"^notify\.[a-z0-9_]{1,80}$")
_ALNUM_RE = re.compile(r"[^\W_]")
_ID_RE = re.compile(r"^[0-9a-f]{8,32}$")

# Gruppen, durch die der aktuelle Aufruf schon läuft (jede Aufgabe erbt den Stand beim Erzeugen)
_STACK: ContextVar[tuple[str, ...]] = ContextVar("device_panel_recipient_stack", default=())

SERVICE_SCHEMA = vol.Schema(
    {
        vol.Required("message"): str,
        vol.Optional("title"): vol.Any(None, str),
        vol.Optional("data"): vol.Any(None, dict),
    },
    extra=vol.ALLOW_EXTRA,
)


class GroupError(Exception):
    """Fehler beim Anlegen, Ändern oder Entfernen; `code` steht fest und geht ans Panel."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


# -- Prüfen ----------------------------------------------------------------------------------------


def service_name(name: str) -> str:
    """Dienstname einer Gruppe: aus dem Namen; "" ohne Buchstabe oder Ziffer (slugify("!!!") liefert "unknown", das wäre ein Dienst "unknown")."""
    if not _ALNUM_RE.search(name):
        return ""
    return slugify(name)


def valid_name(value: Any) -> str | None:
    """Name bereinigt (Leerraum), None wenn er nicht taugt."""
    if not isinstance(value, str):
        return None
    name = " ".join(value.split())
    if not name or len(name) > NAME_MAX or not service_name(name):
        return None
    return name


def valid_member(value: Any) -> str | None:
    return value if isinstance(value, str) and _MEMBER_RE.match(value) and value.split(".", 1)[1] not in RESERVED else None


def valid_members(raw: Any) -> list[str]:
    """Mitglieder ohne Ungültige und Doppelte, höchstens MAX_MEMBERS."""
    out: list[str] = []
    for item in raw if isinstance(raw, list) else []:
        if (member := valid_member(item)) is not None and member not in out:
            out.append(member)
    return out[:MAX_MEMBERS]


def valid_groups(raw: Any) -> list[dict[str, Any]]:
    """Gespeicherte oder aus einer Sicherung gelesene Gruppen: Beschädigtes fällt einzeln weg, Doppelte (Kennung oder Dienstname) ebenso, nie ein Fehler."""
    out: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    seen_services: set[str] = set()
    for item in raw if isinstance(raw, list) else []:
        if not isinstance(item, dict):
            continue
        gid = item.get("id")
        name = valid_name(item.get("name"))
        if not isinstance(gid, str) or not _ID_RE.match(gid) or gid in seen_ids or name is None:
            continue
        service = service_name(name)
        if service in seen_services or service in RESERVED:
            continue
        seen_ids.add(gid)
        seen_services.add(service)
        out.append({"id": gid, "name": name, "members": valid_members(item.get("members"))})
        if len(out) >= MAX_GROUPS:
            break
    # Keine Gruppe in einer Gruppe (wie beim Anlegen): Führt in einer veränderten Sicherung jede alle anderen, wächst die Zahl der Meldungen ins Uferlose
    nested = {f"notify.{service_name(g['name'])}" for g in out}
    for group in out:
        group["members"] = [m for m in group["members"] if m not in nested]
    return out


# -- Gruppen von Home Assistant (nur lesen) ---------------------------------------------------------


def ha_groups(hass: HomeAssistant) -> list[dict[str, Any]]:
    """
    Gruppen aus der Konfiguration von Home Assistant ("notify: - platform: group"), nur lesbar. Interne Schnittstelle (der Name steht in einem
    privaten Feld): alles in try/except, bei jeder Abweichung leer. Woher die Gruppe stammt (Datei, Paket, Include), ist nicht zu sehen;
    darum heisst die Marke "Home Assistant", nicht "YAML".
    """
    out: list[dict[str, Any]] = []
    try:
        from homeassistant.components.notify import legacy  # noqa: PLC0415 - interne Schnittstelle, nur bei Bedarf

        for platform in list((hass.data.get(legacy.NOTIFY_SERVICES) or {}).get("group") or []):
            name = getattr(platform, "_service_name", None)
            if not isinstance(name, str) or not name:
                continue
            members = []
            for entity in getattr(platform, "entities", None) or []:
                action = entity.get("action") if isinstance(entity, dict) else None
                if isinstance(action, str) and action and f"notify.{action}" not in members:
                    members.append(f"notify.{action}")
            out.append({"name": name, "service": name, "members": members[:MAX_MEMBERS]})
    except Exception:  # noqa: BLE001 - interne Schnittstelle: nie ein Fehler in der Übersicht
        _LOGGER.debug("Reading the notify groups of Home Assistant failed", exc_info=True)
        return []
    return sorted(out, key=lambda g: g["name"].casefold())


def group_services(hass: HomeAssistant) -> dict[str, str]:
    """Alle Gruppen als Dienst "notify.<name>" -> "own" (Empfängergruppen dieser Integration) oder "ha" (Gruppen von Home Assistant); für die Auswahl der Ziele."""
    out = {f"notify.{g['service']}": "ha" for g in ha_groups(hass)}
    groups = hass.data.get(DATA_RECIPIENT_GROUPS)
    if groups is not None:
        out.update({f"notify.{service}": "own" for service in groups._registered})
    return out


# -- Die Gruppen -----------------------------------------------------------------------------------


class RecipientGroups:
    """Eine Instanz für alle Gruppen (hass.data[DATA_RECIPIENT_GROUPS])."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORE_KEY)
        self._groups: list[dict[str, Any]] = []
        self._registered: set[str] = set()  # Dienstnamen, die wir angemeldet haben (nur diese melden wir wieder ab)

    async def async_load(self) -> None:
        stored = await self._store.async_load()
        self._groups = valid_groups(stored.get("groups")) if isinstance(stored, dict) else []

    async def async_start(self) -> None:
        self.async_sync()

    async def async_stop(self) -> None:
        for service in list(self._registered):
            self.hass.services.async_remove("notify", service)
        self._registered.clear()

    def items(self) -> list[dict[str, Any]]:
        return [dict(g, members=list(g["members"])) for g in self._groups]

    # -- Abgleich mit den Diensten von Home Assistant

    def async_sync(self) -> None:
        """Dienste und Gruppen abgleichen: entfernte abmelden, neue anmelden; ein fremder Dienst gleichen Namens bleibt unberührt."""
        wanted = {service_name(g["name"]): g for g in self._groups}
        for service in list(self._registered):
            if service not in wanted:
                self.hass.services.async_remove("notify", service)
                self._registered.discard(service)
        for service, group in wanted.items():
            if service in self._registered:
                continue
            if self.hass.services.has_service("notify", service):
                _LOGGER.warning("Recipient group '%s' not registered: the service notify.%s already exists", group["name"], service)
                continue
            self.hass.services.async_register("notify", service, self._handler(service), schema=SERVICE_SCHEMA)
            self._registered.add(service)

    def _handler(self, service: str):
        async def handle(call: ServiceCall) -> None:
            await self._forward(service, call)

        return handle

    async def _forward(self, service: str, call: ServiceCall) -> None:
        # Über den Dienstnamen, nicht über die Kennung: Nach dem Wiederherstellen kann eine gleichnamige Gruppe eine andere Kennung haben
        group = next((g for g in self._groups if service_name(g["name"]) == service), None)
        if group is None:
            raise HomeAssistantError(f"Recipient group notify.{service} no longer exists")
        stack = _STACK.get()
        if service in stack:
            _LOGGER.warning("Recipient group '%s' called itself again and was skipped", group["name"])
            return
        payload = {"message": call.data["message"]}
        for key in ("title", "data"):
            if call.data.get(key) is not None:
                payload[key] = call.data[key]
        token = _STACK.set((*stack, service))
        try:
            # Jedes Mitglied als eigene Aufgabe: die Aufgabe erbt den Stapel, ein fremder Dienst, der die Gruppe wieder aufruft, findet sie darin
            tasks = [asyncio.create_task(self._call_member(group["name"], member, payload)) for member in group["members"]]
            results = await asyncio.gather(*tasks)
        finally:
            _STACK.reset(token)
        # Niemand erreicht: der Aufrufer soll es wissen, sonst steht im Protokoll "gesendet"
        if not any(results):
            raise HomeAssistantError(f"Recipient group '{group['name']}': no member was reached")

    async def _call_member(self, group_name: str, member: str, payload: dict[str, Any]) -> bool:
        """True, wenn die Meldung abgegeben ist oder es sein könnte (Zeitlimit: der Dienst ist langsam, eine Wiederholung käme doppelt)."""
        service = member.split(".", 1)[1]
        try:
            async with asyncio.timeout(CALL_TIMEOUT_S):
                await self.hass.services.async_call("notify", service, payload, blocking=True)
        except TimeoutError:
            _LOGGER.warning("Recipient group '%s': %s did not answer in time", group_name, member)
        except Exception as err:  # noqa: BLE001 - ein Mitglied darf nie die übrigen aufhalten
            _LOGGER.warning("Recipient group '%s': %s failed (%s)", group_name, member, type(err).__name__)
            return False
        return True

    # -- Übersicht für das Panel

    def candidates(self) -> list[str]:
        """Dienste, die sich als Mitglied wählen lassen: alle von notify, ohne Systemdienste und ohne Gruppen (eigene und die von Home Assistant)."""
        groups = {service_name(g["name"]) for g in self._groups} | {g["service"] for g in ha_groups(self.hass)}
        names = sorted(self.hass.services.async_services_for_domain("notify"))
        return [f"notify.{n}" for n in names if n not in RESERVED and n not in groups]

    def listing(self) -> dict[str, Any]:
        own = [
            {"id": g["id"], "name": g["name"], "service": f"notify.{service_name(g['name'])}", "members": list(g["members"]),
             "registered": service_name(g["name"]) in self._registered}
            for g in sorted(self._groups, key=lambda g: g["name"].casefold())
        ]
        return {
            "own": own,
            "ha": [{"name": g["name"], "service": f"notify.{g['service']}", "members": g["members"]} for g in ha_groups(self.hass)],
            "candidates": self.candidates(),
            "max": MAX_GROUPS,
            "max_members": MAX_MEMBERS,
            "name_max": NAME_MAX,
        }

    # -- Ändern (die Fehlercodes stehen fest, das Panel übersetzt sie)

    def _check_members(self, members: Any, existing: list[str]) -> list[str]:
        if not isinstance(members, list):
            raise GroupError("invalid_member")
        clean: list[str] = []
        groups = {f"notify.{service_name(g['name'])}" for g in self._groups} | {f"notify.{g['service']}" for g in ha_groups(self.hass)}
        for item in members:
            member = valid_member(item)
            if member is None:
                raise GroupError("group_member" if isinstance(item, str) and item in groups else "invalid_member")
            if member in groups:
                raise GroupError("group_member")
            if member in clean:
                continue
            # Ein neues Mitglied muss es als Dienst geben; eines, das schon in der Gruppe stand, bleibt auch ohne Dienst (Handy aus, App nicht geladen)
            if member not in existing and not self.hass.services.has_service("notify", member.split(".", 1)[1]):
                raise GroupError("unknown_member")
            clean.append(member)
        if len(clean) > MAX_MEMBERS:
            raise GroupError("too_many")
        return clean

    async def async_add(self, name: Any, members: Any) -> dict[str, Any]:
        clean_name = valid_name(name)
        if clean_name is None:
            raise GroupError("name_required")
        service = service_name(clean_name)
        if service in RESERVED or self.hass.services.has_service("notify", service) or service in {service_name(g["name"]) for g in self._groups}:
            raise GroupError("name_taken")
        if len(self._groups) >= MAX_GROUPS:
            raise GroupError("too_many")
        group = {"id": secrets.token_hex(8), "name": clean_name, "members": self._check_members(members, [])}
        self._groups.append(group)
        await self._save()
        self.async_sync()
        return dict(group, members=list(group["members"]))

    async def async_update(self, group_id: Any, members: Any) -> dict[str, Any]:
        group = next((g for g in self._groups if g["id"] == group_id), None)
        if group is None:
            raise GroupError("not_found")
        group["members"] = self._check_members(members, group["members"])
        await self._save()
        return dict(group, members=list(group["members"]))

    async def async_remove(self, group_id: Any) -> None:
        group = next((g for g in self._groups if g["id"] == group_id), None)
        if group is None:
            raise GroupError("not_found")
        self._groups.remove(group)
        await self._save()
        self.async_sync()

    async def async_set_items(self, items: list[dict[str, Any]]) -> None:
        """Alle Gruppen setzen (Wiederherstellung einer Sicherung); die Werte sind schon mit valid_groups geprüft."""
        self._groups = valid_groups(items)
        await self._save()
        self.async_sync()

    async def _save(self) -> None:
        await self._store.async_save({"groups": self._groups})


async def async_get_groups(hass: HomeAssistant) -> RecipientGroups:
    """Die eine Instanz (laden mit Sperre, falls mehrere Stellen zugleich fragen)."""
    if (groups := hass.data.get(DATA_RECIPIENT_GROUPS)) is not None:
        return groups
    async with hass.data.setdefault(f"{DATA_RECIPIENT_GROUPS}_lock", asyncio.Lock()):
        if (groups := hass.data.get(DATA_RECIPIENT_GROUPS)) is None:
            groups = RecipientGroups(hass)
            await groups.async_load()
            hass.data[DATA_RECIPIENT_GROUPS] = groups
    return groups


async def async_stop_groups(hass: HomeAssistant) -> None:
    if (groups := hass.data.pop(DATA_RECIPIENT_GROUPS, None)) is not None:
        await groups.async_stop()
