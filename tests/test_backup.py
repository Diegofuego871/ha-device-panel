"""Einstellungen sichern und wiederherstellen (2.98.0): Export, Vorschau, Import, Rückgängig, fehlende Verweise."""

from __future__ import annotations

from typing import Any

import pytest
import voluptuous as vol
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.device_panel import backup, options_api
from custom_components.device_panel.const import DATA_DEVICE_SETTINGS, DATA_MAGIC, DATA_ROUTINES, DOMAIN

from .test_outage_notify import _device, _options, setup  # noqa: F401  (Fixture "setup")

ALL = list(backup.SECTIONS)


def _switch(hass: HomeAssistant, device: dr.DeviceEntry, key: str = "plug", state: str = "off") -> str:
    entry = er.async_get(hass).async_get_or_create("switch", "test", f"{device.id}-{key}", device_id=device.id, original_name=key)
    hass.states.async_set(entry.entity_id, state)
    return entry.entity_id


async def _ws(client, msg_id: int, **msg: Any) -> dict[str, Any]:
    await client.send_json({"id": msg_id, **msg})
    return await client.receive_json()


def _entry(hass: HomeAssistant):
    return hass.config_entries.async_entries(DOMAIN)[0]


async def test_export_roundtrip_is_all_unchanged(hass: HomeAssistant, setup) -> None:  # noqa: F811
    """Eine frische Sicherung gegen den gleichen Zustand: nichts ändert sich, nichts wird übersprungen (Schema nimmt eigene Werte an)."""
    device = _device(hass, "Steckdose")
    plug = _switch(hass, device)
    await hass.data[DATA_ROUTINES].async_save_routine(
        {"device_id": device.id, "entity_id": plug, "name": "Licht", "action": "on", "kind": "countdown", "delay_s": 600}
    )
    file = await backup.async_export(hass, ALL)
    assert file["format"] == backup.FORMAT and set(file["sections"]) == set(ALL)
    report = await backup.async_import(hass, file, None, dry_run=True)
    assert report["totals"]["changed"] == 0, report
    assert report["totals"]["skipped"] == 0, report
    assert report["totals"]["unchanged"] > 20
    # Optionen werden auf die Bereiche verteilt, keiner fehlt und keiner doppelt
    parts = [backup.section_keys(s) for s in ("monitor", "display", "devices", "ai", "routines", "magic")]
    assert sum(len(p) for p in parts) == len(backup._SCHEMA_KEYS) == len(set().union(*parts))


async def test_tab_switches_option_roundtrip(hass: HomeAssistant, setup) -> None:  # noqa: F811
    """Reiter "Schalter" im Geräte-Fenster (seit 2.251.0): Sichern, zurücksetzen, wiederherstellen; der Schlüssel steht im Bereich "display"."""
    assert "show_tab_switches" in backup.section_keys("display") and "show_tab_switches" not in backup.section_keys("monitor")
    hass.config_entries.async_update_entry(_entry(hass), options={**_entry(hass).options, "show_tab_switches": True})
    file = await backup.async_export(hass, ["display"])
    assert file["sections"]["display"]["options"]["show_tab_switches"] is True
    hass.config_entries.async_update_entry(_entry(hass), options={**_entry(hass).options, "show_tab_switches": False})
    assert options_api.current_values(_entry(hass))["show_tab_switches"] is False
    report = await backup.async_import(hass, file, ["display"], dry_run=False)
    assert report["sections"]["display"]["changed"] == 1 and report["totals"]["skipped"] == 0
    assert options_api.current_values(_entry(hass))["show_tab_switches"] is True


async def test_no_credentials_in_file(hass: HomeAssistant, setup) -> None:  # noqa: F811
    text = str(await backup.async_export(hass, ALL)).lower()
    for word in ("token", "password", "api_key", "secret"):
        assert word not in text


async def test_import_changes_options_and_skips_unknown(hass: HomeAssistant, setup) -> None:  # noqa: F811
    file = await backup.async_export(hass, ["monitor"])
    file["sections"]["monitor"]["options"].update(
        battery_low=22,
        notify_service="notify.mobile_app_alt",
        battery_low_integrations={"gibtsnicht": 30},
        charge_boost=True,  # gibt es nicht
        notify_group_min=99,  # ausserhalb des Bereichs
    )
    preview = await backup.async_import(hass, file, None, dry_run=True)
    rep = preview["sections"]["monitor"]
    assert _entry(hass).options.get("battery_low") is None  # Vorschau schreibt nichts
    whats = {s["what"]: s["reason"] for s in rep["skipped"]}
    assert whats["charge_boost"] == "unknown" and "notify_group_min" in whats
    assert {n["what"] for n in rep["notes"] if n["kind"] == "target"} == {"notify.mobile_app_alt"}
    assert {n["what"] for n in rep["notes"] if n["kind"] == "integration"} == {"gibtsnicht"}
    assert rep["changed"] == 3  # battery_low, notify_service, battery_low_integrations
    assert any(e["what"] == "battery_low" and e["old"] == 15 and e["new"] == 22 for e in rep["examples"])
    applied = await backup.async_import(hass, file, None, dry_run=False)
    assert applied["sections"]["monitor"]["changed"] == 3
    options = options_api.current_values(_entry(hass))
    assert options["battery_low"] == 22 and options["notify_service"] == "notify.mobile_app_alt"
    assert options["battery_low_integrations"] == {"gibtsnicht": 30}  # fehlende Integration: übernommen
    # Zweiter Import derselben Datei: nichts mehr zu tun
    again = await backup.async_import(hass, file, None, dry_run=True)
    assert again["sections"]["monitor"]["changed"] == 0


async def test_notify_delay_conflict_is_skipped(hass: HomeAssistant, setup) -> None:  # noqa: F811
    file = await backup.async_export(hass, ["monitor"])
    file["sections"]["monitor"]["options"].update(offline_after=10, notify_delay=5)  # Meldung vor dem Ausfall
    report = await backup.async_import(hass, file, None, dry_run=False)
    rep = report["sections"]["monitor"]
    assert {s["what"] for s in rep["skipped"]} >= {"offline_after", "notify_delay"}
    assert options_api.current_values(_entry(hass))["offline_after"] == 2  # unverändert


async def test_devices_import_and_replace(hass: HomeAssistant, setup) -> None:  # noqa: F811
    a, b = _device(hass, "Rauchmelder"), _device(hass, "Lampe")
    client_file: dict[str, Any]
    from custom_components.device_panel.devices import async_set_device_settings, async_set_type_override

    await async_set_device_settings(hass, a.id, battery=30, notify=False, signal=-80)
    await async_set_type_override(hass, a.id, "light")
    client_file = await backup.async_export(hass, ["devices"])
    snapshot = await backup.async_export(hass, ["devices"])
    body = client_file["sections"]["devices"]
    assert body["settings"][a.id] == {"battery": 30, "notify": False, "signal": -80}
    assert body["types"] == {a.id: "light"} and body["names"][a.id] == "Rauchmelder"
    # Wieder auf Standard, dann aus der Datei wiederherstellen; dazu ein unbekanntes Gerät und ein ungültiger Wert
    await async_set_device_settings(hass, a.id, battery=None, notify=True, signal=None)
    await async_set_type_override(hass, a.id, None)
    body["settings"]["nichtda"] = {"battery": 10}
    body["settings"][b.id] = {"battery": 500}  # ausserhalb
    preview = await backup.async_import(hass, client_file, ["devices"], dry_run=True)
    assert hass.data[DATA_DEVICE_SETTINGS]["battery"] == {}  # nichts geschrieben
    rep = preview["sections"]["devices"]
    assert rep["changed"] == 4  # battery, notify, signal, Typ
    # Detailfenster: alle Änderungen und alles Gleiche mit Gerätename
    assert {(c["device"], c["what"]) for c in rep["changes"]} == {("Rauchmelder", "battery"), ("Rauchmelder", "notify"), ("Rauchmelder", "signal"), ("Rauchmelder", "type")}
    assert len(rep["changes"]) == rep["changed"] and len(rep["same"]) == rep["unchanged"]
    unknown = [s for s in rep["skipped"] if s["reason"] == "device_unknown"]
    assert [(s["id"], s["parts"]) for s in unknown] == [("nichtda", ["battery"])] and unknown[0]["name"] is None
    assert any(s["what"] == "battery" and s["reason"] == "invalid" for s in rep["skipped"])
    await backup.async_import(hass, client_file, ["devices"], dry_run=False)
    assert hass.data[DATA_DEVICE_SETTINGS]["battery"] == {a.id: 30}
    assert a.id in hass.data[DATA_DEVICE_SETTINGS]["notify_off"]
    # Rückgängig: Zustand der Sicherung "vorher" (ohne Einstellungen) genau herstellen, auch das Neue entfernen
    before = {**snapshot, "sections": {"devices": {"options": {"exclude_devices": []}, "settings": {}, "types": {}, "connections": {}, "names": {}}}}
    await backup.async_import(hass, before, ["devices"], dry_run=False, replace=True)
    assert hass.data[DATA_DEVICE_SETTINGS]["battery"] == {} and not hass.data[DATA_DEVICE_SETTINGS]["notify_off"]
    assert hass.data[DATA_DEVICE_SETTINGS]["signal"] == {}


async def test_capacity_in_backup(hass: HomeAssistant, setup) -> None:  # noqa: F811
    """Akku-Kapazität (2.203.0) gehört zur Sicherung der Geräteeinstellungen: sichern, zurücksetzen, wiederherstellen, ungültigen Wert überspringen."""
    from custom_components.device_panel.devices import async_set_device_settings

    a, b = _device(hass, "Saugroboter"), _device(hass, "Zahnbürste")
    await async_set_device_settings(hass, a.id, charge_wh=59.9)
    file = await backup.async_export(hass, ["devices"])
    assert file["sections"]["devices"]["settings"][a.id] == {"charge_wh": 59.9}
    await async_set_device_settings(hass, a.id, charge_wh=None)
    file["sections"]["devices"]["settings"][b.id] = {"charge_wh": 99999}  # ausserhalb
    report = await backup.async_import(hass, file, ["devices"], dry_run=False)
    assert hass.data[DATA_DEVICE_SETTINGS]["charge_wh"] == {a.id: 59.9}
    assert any(s["what"] == "charge_wh" and s["reason"] == "invalid" for s in report["sections"]["devices"]["skipped"])
    again = await backup.async_import(hass, file, ["devices"], dry_run=True)
    assert not [c for c in again["sections"]["devices"]["changes"] if c["what"] == "charge_wh"]


async def test_battery_type_in_backup(hass: HomeAssistant, setup) -> None:  # noqa: F811
    """Batterietyp (2.263.0) gehört zur Sicherung: sichern, zurücksetzen, wiederherstellen, ungültigen Wert überspringen."""
    from custom_components.device_panel.devices import async_set_device_settings

    a, b = _device(hass, "Fensterkontakt"), _device(hass, "Bewegungsmelder")
    await async_set_device_settings(hass, a.id, battery_type="CR2032")
    file = await backup.async_export(hass, ["devices"])
    assert file["sections"]["devices"]["settings"][a.id] == {"battery_type": "CR2032"}
    await async_set_device_settings(hass, a.id, battery_type=None)
    file["sections"]["devices"]["settings"][b.id] = {"battery_type": "x" * 99}  # zu lang
    report = await backup.async_import(hass, file, ["devices"], dry_run=False)
    assert hass.data[DATA_DEVICE_SETTINGS]["battery_type"] == {a.id: "CR2032"}
    assert any(s["what"] == "battery_type" and s["reason"] == "invalid" for s in report["sections"]["devices"]["skipped"])


async def test_hidden_devices_must_exist(hass: HomeAssistant, setup) -> None:  # noqa: F811
    device = _device(hass, "Weg")
    file = await backup.async_export(hass, ["devices"])
    file["sections"]["devices"]["options"]["exclude_devices"] = sorted([device.id, "a" * 32])
    report = await backup.async_import(hass, file, ["devices"], dry_run=False)
    assert options_api.current_values(_entry(hass))["exclude_devices"] == [device.id]
    assert any(s["reason"] == "device_unknown" for s in report["sections"]["devices"]["skipped"])


async def test_deleted_device_not_exported_and_report_names_devices(hass: HomeAssistant, setup) -> None:  # noqa: F811
    from custom_components.device_panel.devices import async_set_device_settings, async_set_type_override

    gone, kept = _device(hass, "Gelöscht"), _device(hass, "Bleibt")
    for d in (gone, kept):
        await async_set_device_settings(hass, d.id, battery=30)
        await async_set_type_override(hass, d.id, "light")
    dr.async_get(hass).async_remove_device(gone.id)  # die Ablagen des Panels behalten die ID
    file = await backup.async_export(hass, ["devices"])
    body = file["sections"]["devices"]
    assert set(body["settings"]) == {kept.id} and set(body["types"]) == {kept.id}
    # Die eigene Sicherung lässt sich ohne "unbekannte" Geräte wiederherstellen
    report = await backup.async_import(hass, file, ["devices"], dry_run=True)
    assert not [s for s in report["sections"]["devices"]["skipped"] if s["reason"] == "device_unknown"]
    # Eine fremde Datei: Name aus der Datei, betroffene Teile je Gerät
    body["settings"][gone.id] = {"battery": 20, "notify": False}
    body["types"][gone.id] = "light"
    body["names"][gone.id] = "Gelöscht"
    report = await backup.async_import(hass, file, ["devices"], dry_run=True)
    unknown = [s for s in report["sections"]["devices"]["skipped"] if s["reason"] == "device_unknown"]
    assert unknown == [{"what": "device", "reason": "device_unknown", "id": gone.id, "name": "Gelöscht", "parts": ["battery", "notify", "type"]}]


async def test_routines_and_magic_roundtrip(hass: HomeAssistant, setup) -> None:  # noqa: F811
    device = _device(hass, "Steckdose")
    plug = _switch(hass, device)
    sensor = er.async_get(hass).async_get_or_create("sensor", "test", f"{device.id}-t", device_id=device.id, original_name="t")
    hass.states.async_set(sensor.entity_id, "14", {"device_class": "temperature", "unit_of_measurement": "°C"})
    routine = await hass.data[DATA_ROUTINES].async_save_routine(
        {"device_id": device.id, "entity_id": plug, "name": "Licht", "action": "on", "kind": "countdown", "delay_s": 600}
    )
    rule = await hass.data[DATA_MAGIC].async_save_rule(
        {"device_id": device.id, "entity_id": sensor.entity_id, "name": "Kalt", "kind": "below", "value": 12, "for_s": 600, "message": "kalt {value}"}
    )
    file = await backup.async_export(hass, ["routines", "magic"])
    assert [r["id"] for r in file["sections"]["routines"]["items"]] == [routine["id"]]
    assert "created" not in file["sections"]["routines"]["items"][0]
    # Beide löschen, aus der Datei wieder anlegen: gleiche id, kein Duplikat beim zweiten Mal
    await hass.data[DATA_ROUTINES].async_delete_routine(routine["id"])
    await hass.data[DATA_MAGIC].async_delete_rule(rule["id"])
    report = await backup.async_import(hass, file, ["routines", "magic"], dry_run=False)
    assert report["sections"]["routines"]["changed"] == 1 and report["sections"]["magic"]["changed"] == 1
    assert [r["id"] for r in hass.data[DATA_ROUTINES].routines()] == [routine["id"]]
    assert [r["id"] for r in hass.data[DATA_MAGIC].rules()] == [rule["id"]]
    # Die Vorschau nennt, was der Eintrag tut (Entität und Aktion), nicht nur den Namen aus der Datei (2.101.0)
    for section in ("routines", "magic"):
        await_report = report["sections"][section]
        assert await_report["changes"][0]["detail"] and await_report["examples"][0]["detail"] == await_report["changes"][0]["detail"]
    assert report["sections"]["routines"]["changes"][0]["detail"] == f"{plug} · on"
    assert report["sections"]["magic"]["changes"][0]["detail"] == f"{sensor.entity_id} · below 12.0"
    again = await backup.async_import(hass, file, ["routines", "magic"], dry_run=True)
    assert again["totals"]["changed"] == 0 and again["totals"]["skipped"] == 0 and again["sections"]["magic"]["unchanged"] == 4  # die Meldung und die drei Optionen des Bereichs (2.244.0, 2.246.0)
    # Ändert eine fremde Datei bei einer bestehenden Routine die Aktion, zeigt die Vorschau alt → neu
    swapped = {**file, "sections": {"routines": {**file["sections"]["routines"], "items": [{**file["sections"]["routines"]["items"][0], "action": "off"}]}}}
    changed = await backup.async_import(hass, swapped, ["routines"], dry_run=True)
    assert changed["sections"]["routines"]["changes"][0]["detail"] == f"{plug} · on → {plug} · off"
    # Entität gibt es nicht mehr: übersprungen mit Grund, die übrigen bleiben
    hass.states.async_remove(sensor.entity_id)
    er.async_get(hass).async_remove(sensor.entity_id)
    await hass.data[DATA_MAGIC].async_delete_rule(rule["id"])
    gone = await backup.async_import(hass, file, ["magic"], dry_run=False)
    assert gone["sections"]["magic"]["changed"] == 0 and gone["sections"]["magic"]["skipped"][0]["reason"] == "Die Entität gibt es nicht"
    # Rückgängig mit "replace": was die Sicherung nicht kennt, wird entfernt
    extra = await hass.data[DATA_ROUTINES].async_save_routine(
        {"device_id": device.id, "entity_id": plug, "name": "Neu", "action": "off", "kind": "countdown", "delay_s": 300}
    )
    empty = {**file, "sections": {"routines": {"options": file["sections"]["routines"]["options"], "items": []}}}
    await backup.async_import(hass, empty, ["routines"], dry_run=False, replace=True)
    assert hass.data[DATA_ROUTINES].routines() == [] and extra["id"]


async def test_check_file() -> None:
    for bad in ({}, {"format": "x", "sections": {}}, {"format": backup.FORMAT, "format_version": 99, "sections": {}}, {"format": backup.FORMAT, "format_version": 1}):
        with pytest.raises(vol.Invalid):
            backup.check_file(bad)


async def test_websocket(hass: HomeAssistant, setup, hass_ws_client) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    res = await _ws(client, 1, type=f"{DOMAIN}/backup_export", sections=["monitor", "display"])
    assert res["success"] and set(res["result"]["file"]["sections"]) == {"monitor", "display"}
    file = res["result"]["file"]
    file["sections"]["monitor"]["options"]["battery_low"] = 33
    res = await _ws(client, 2, type=f"{DOMAIN}/backup_import", data=file)  # Standard: Vorschau
    assert res["success"] and res["result"]["totals"]["changed"] == 1
    assert options_api.current_values(_entry(hass))["battery_low"] == 15
    res = await _ws(client, 3, type=f"{DOMAIN}/backup_import", data=file, dry_run=False)
    assert res["success"] and options_api.current_values(_entry(hass))["battery_low"] == 33
    bad = await _ws(client, 4, type=f"{DOMAIN}/backup_import", data={"format": "x", "sections": {}})
    assert not bad["success"] and bad["error"]["code"] == "invalid_format"
    wrong = await _ws(client, 5, type=f"{DOMAIN}/backup_export", sections=["gibtsnicht"])
    assert not wrong["success"]
    await _options(hass)


async def test_every_device_setting_is_in_the_backup(hass: HomeAssistant, setup) -> None:  # noqa: F811
    """Sicherungsnetz: jede neue Einstellung pro Gerät (Schlüssel in device_settings) muss in die Sicherung, sonst schlägt dieser Test an."""
    from custom_components.device_panel.devices import device_settings

    stored = set(device_settings(hass)) - {"notify_off", "notify_mute"}  # "notify_mute" ist vorübergehend (24 Std. stumm)
    assert stored == set(backup._DEVICE_SETTING_KEYS) - {"notify"}


async def test_flaky_roundtrip_all_levels(hass: HomeAssistant, setup) -> None:  # noqa: F811
    """"Instabil ab" (2.182.0): Option pro Integration/Label gehört in "monitor", der Wert pro Gerät in "devices"; Sichern, zurücksetzen, wiederherstellen."""
    from custom_components.device_panel.devices import async_set_device_settings

    device = _device(hass, "Rauchmelder")
    await async_set_device_settings(hass, device.id, flaky=7)
    entry = _entry(hass)
    hass.config_entries.async_update_entry(entry, options={**entry.options, "flaky_outages": 4, "flaky_outages_integrations": {"zha": 6, "label:garage": 9}})
    file = await backup.async_export(hass, ["monitor", "devices"])
    assert file["sections"]["monitor"]["options"]["flaky_outages_integrations"] == {"zha": 6, "label:garage": 9}
    assert file["sections"]["devices"]["settings"][device.id] == {"flaky": 7}
    # Zurücksetzen, dann wiederherstellen
    hass.config_entries.async_update_entry(entry, options={k: v for k, v in entry.options.items() if k not in ("flaky_outages", "flaky_outages_integrations")})
    await async_set_device_settings(hass, device.id, flaky=None)
    assert hass.data[DATA_DEVICE_SETTINGS]["flaky"] == {}
    await backup.async_import(hass, file, ["monitor", "devices"], dry_run=False)
    assert hass.data[DATA_DEVICE_SETTINGS]["flaky"] == {device.id: 7}
    values = options_api.current_values(entry)
    assert values["flaky_outages"] == 4 and values["flaky_outages_integrations"] == {"zha": 6, "label:garage": 9}
    # Ungültiger Wert in der Datei wird übersprungen
    file["sections"]["devices"]["settings"][device.id] = {"flaky": 99}
    rep = await backup.async_import(hass, file, ["devices"], dry_run=True)
    assert any(s["what"] == "flaky" and s["reason"] == "invalid" for s in rep["sections"]["devices"]["skipped"])


async def test_panel_settings_roundtrip(hass: HomeAssistant, setup) -> None:  # noqa: F811
    """Vorabversionen anzeigen und Updates automatisch installieren (Einstellungen › Panel › Updates) stehen in der Sicherung (2.197.0)."""
    from custom_components.device_panel import update_check

    await update_check.async_set_panel_settings(hass, {"prerelease": True, "auto_update": True})
    file = await backup.async_export(hass, ["monitor"])
    options = file["sections"]["monitor"]["options"]
    assert options["panel_prerelease"] is True and options["panel_auto_update"] is True
    await update_check.async_set_panel_settings(hass, {"prerelease": False, "auto_update": False})
    # Vorschau ändert nichts und nennt beide Werte
    preview = await backup.async_import(hass, file, ["monitor"], dry_run=True)
    assert update_check.panel_settings(hass)["prerelease"] is False
    assert {c["what"] for c in preview["sections"]["monitor"]["changes"]} == {"panel_prerelease", "panel_auto_update"}
    report = await backup.async_import(hass, file, ["monitor"], dry_run=False)
    assert report["sections"]["monitor"]["skipped"] == []
    assert update_check.panel_settings(hass)["prerelease"] is True and update_check.panel_settings(hass)["auto_update"] is True
    # ein zweites Mal: nichts mehr zu tun
    again = await backup.async_import(hass, file, ["monitor"], dry_run=True)
    assert again["totals"]["changed"] == 0
    # ungültiger Wert wird übersprungen, der Rest bleibt
    bad = {**file, "sections": {"monitor": {"options": {"panel_prerelease": "ja", "panel_auto_update": False}}}}
    report = await backup.async_import(hass, bad, ["monitor"], dry_run=False)
    assert [s["what"] for s in report["sections"]["monitor"]["skipped"]] == ["panel_prerelease"]
    assert update_check.panel_settings(hass)["auto_update"] is False and update_check.panel_settings(hass)["prerelease"] is True


async def test_users_roundtrip(hass: HomeAssistant, setup) -> None:  # noqa: F811
    """Persönliche Einstellungen je Benutzer (2.197.0): sichern, ändern, wiederherstellen; unbekannter Benutzer wird übersprungen."""
    from custom_components.device_panel.compat import user_store as async_user_store  # auch für ältere Versionen von Home Assistant

    anna = await hass.auth.async_create_user("Anna", group_ids=["system-users"])
    ben = await hass.auth.async_create_user("Ben", group_ids=["system-users"])
    store = await async_user_store(hass, anna.id)
    await store.async_set_item("device_panel_favorites", {"ids": ["d1", "d2"], "updated": 5})
    await store.async_set_item("device_panel_view", {"desktop": {"filter": "all"}, "updated": 5})
    await store.async_set_item("core", {"default_panel": "device-panel"})  # gehört Home Assistant
    await store.async_set_item("device_panel_start", {"prev": "lovelace"})  # Zustand, keine Einstellung

    file = await backup.async_export(hass, ["users"])
    items = file["sections"]["users"]["items"]
    # Ben hat nichts und steht leer darin (für "Rückgängig"); Systembenutzer fehlen
    assert set(items) >= {anna.id, ben.id} and items[ben.id]["keys"] == {}
    assert set(items[anna.id]["keys"]) == {"device_panel_favorites", "device_panel_view"}
    assert items[anna.id]["name"] == "Anna"

    # Erster Lauf: Datei und Zustand gleich -> nichts zu tun (der Zeitstempel zählt nicht)
    assert (await backup.async_import(hass, file, ["users"], dry_run=True))["totals"]["changed"] == 0

    await store.async_set_item("device_panel_favorites", {"ids": ["x"], "updated": 9})
    preview = await backup.async_import(hass, file, ["users"], dry_run=True)
    assert preview["totals"]["changed"] == 1
    assert store.data["device_panel_favorites"]["ids"] == ["x"]  # Vorschau schreibt nichts

    report = await backup.async_import(hass, file, ["users"], dry_run=False)
    assert report["sections"]["users"]["changed"] == 1
    assert store.data["device_panel_favorites"]["ids"] == ["d1", "d2"]
    # frischer Zeitstempel: ein Browser mit älterer lokaler Kopie übernimmt den Stand
    assert store.data["device_panel_favorites"]["updated"] > 9
    assert store.data["core"] == {"default_panel": "device-panel"}
    assert store.data["device_panel_start"] == {"prev": "lovelace"}

    # unbekannter Benutzer, ungültiger Wert
    bad = {"format": backup.FORMAT, "format_version": 1, "sections": {"users": {"items": {
        "gibt-es-nicht": {"name": "Cora", "keys": {"device_panel_favorites": {"ids": []}}},
        ben.id: {"name": "Ben", "keys": {"device_panel_favorites": "kein Wörterbuch", "andere_app": {"x": 1}}},
    }}}}
    report = await backup.async_import(hass, bad, ["users"], dry_run=False)
    skipped = report["sections"]["users"]["skipped"]
    assert {(x["reason"], x.get("name") or x.get("device")) for x in skipped} == {("user_unknown", "Cora"), ("invalid", "Ben")}
    ben_store = await async_user_store(hass, ben.id)
    assert "andere_app" not in ben_store.data and "device_panel_favorites" not in ben_store.data

    # Rückgängig (replace): was die Datei für den Benutzer nicht kennt, wird entfernt
    only_view = {**file, "sections": {"users": {"items": {anna.id: {"name": "Anna", "keys": {"device_panel_view": items[anna.id]["keys"]["device_panel_view"]}}}}}}
    await backup.async_import(hass, only_view, ["users"], dry_run=False, replace=True)
    assert not store.data.get("device_panel_favorites")


def test_every_store_is_classified() -> None:
    """Jede Datei unter .storage, die die Integration anlegt, ist entweder in der Sicherung oder bewusst nicht (Laufzeit, Verlauf, Zwischenstand)."""
    import re
    from pathlib import Path

    backed_up = {"devices", "magic", "routines", "panel", "healthcheck", "recipient_groups"}  # healthcheck: die Dienste (mit URL); Zustand dort ist Laufzeit
    runtime = {
        "ai", "availability", "availability_alive", "backup_alert", "battery", "battery_library", "charge", "debug", "healthcheck_log", "net_peaks", "new", "notify", "protocol_index", "push_icons", "push_log", "quiet", "signal", "signal_recent", "silence",
        "summary", "timers", "updates",
    }
    found: set[str] = set()
    for path in Path(backup.__file__).parent.glob("*.py"):
        found |= set(re.findall(r'f"\{DOMAIN\}\.([a-z_]+)"', path.read_text()))
    unknown = found - backed_up - runtime
    assert not unknown, f"neue Ablage ohne Entscheidung (Sicherung oder Laufzeit?): {sorted(unknown)}"


async def test_unusable_ids_are_skipped_one_by_one(hass: HomeAssistant, setup) -> None:  # noqa: F811
    """Eine Liste oder ein Objekt als Kennung (beschädigte Datei): der Eintrag fällt weg, die Vorschau und die übrigen Einträge bleiben."""
    good = {"id": "abc123abc123", "name": "Gut", "url": "https://hc.example/ping", "suffix": "", "interval": 300, "cases": []}
    data = {"format": backup.FORMAT, "format_version": 1, "sections": {"monitor": {
        "options": {},
        "healthchecks": [{"id": ["a"], "name": "Dienst"}, good],
        "recipient_groups": [{"id": {"a": 1}, "name": "Gruppe"}, {"id": None}],
    }}}
    report = await backup.async_import(hass, data, None, dry_run=True)
    part = report["sections"]["monitor"]
    assert [s["what"] for s in part["skipped"] if s["reason"] == "invalid"] == ["Dienst", "Gruppe", "?"]
    assert part["changed"] == 1


async def test_charge_rec_in_backup(hass: HomeAssistant, setup) -> None:  # noqa: F811
    """"Ladungen aufzeichnen" am Gerät (2.207.0: ein/aus, automatisch ohne Eintrag) gehört zur Sicherung: sichern, zurücksetzen, wiederherstellen, ungültigen Wert überspringen."""
    from custom_components.device_panel.devices import async_set_device_settings

    a, b = _device(hass, "Saugroboter"), _device(hass, "Zahnbürste")
    await async_set_device_settings(hass, a.id, charge_rec=False)
    file = await backup.async_export(hass, ["devices"])
    assert file["sections"]["devices"]["settings"][a.id] == {"charge_rec": False}
    await async_set_device_settings(hass, a.id, charge_rec=None)
    file["sections"]["devices"]["settings"][b.id] = {"charge_rec": "ja"}  # kein Wahrheitswert
    report = await backup.async_import(hass, file, ["devices"], dry_run=False)
    assert hass.data[DATA_DEVICE_SETTINGS]["charge_rec"] == {a.id: False}
    assert any(s["what"] == "charge_rec" and s["reason"] == "invalid" for s in report["sections"]["devices"]["skipped"])


async def test_push_actions_survive_the_backup(hass: HomeAssistant, setup) -> None:  # noqa: F811
    device = _device(hass, "Steckdose")
    plug = _switch(hass, device)
    sensor = er.async_get(hass).async_get_or_create("sensor", "test", f"{device.id}-t", device_id=device.id, original_name="t")
    hass.states.async_set(sensor.entity_id, "14", {"device_class": "temperature", "unit_of_measurement": "°C"})
    routine = await hass.data[DATA_ROUTINES].async_save_routine(
        {"device_id": device.id, "entity_id": plug, "name": "Licht", "action": "on", "kind": "countdown", "delay_s": 600}
    )
    actions = [{"title": "Licht an", "kind": "routine", "routine_id": routine["id"]}, {"title": "Später", "kind": "remind", "after": "15m"}, {"title": "Erledigt", "kind": "done"}]
    rule = await hass.data[DATA_MAGIC].async_save_rule(
        {"device_id": device.id, "entity_id": sensor.entity_id, "name": "Kalt", "kind": "below", "value": 12, "for_s": 600, "message": "kalt {value}", "push_actions": actions}
    )
    file = await backup.async_export(hass, ["routines", "magic"])
    assert [a["title"] for a in file["sections"]["magic"]["items"][0]["push_actions"]] == ["Licht an", "Später", "Erledigt"]
    await hass.data[DATA_ROUTINES].async_delete_routine(routine["id"])
    await hass.data[DATA_MAGIC].async_delete_rule(rule["id"])
    # Nur die Meldungen zurück, die Routine fehlt: übersprungen mit Grund
    alone = await backup.async_import(hass, file, ["magic"], dry_run=False)
    assert alone["sections"]["magic"]["changed"] == 0 and alone["sections"]["magic"]["skipped"][0]["reason"] == "Die Routine der Push-Aktion gibt es nicht"
    # Beide zusammen: die Vorschau meldet keinen Fehler (die Routine kommt mit der Datei), danach stimmen die Push-Aktionen
    preview = await backup.async_import(hass, file, ["routines", "magic"], dry_run=True)
    assert preview["totals"]["skipped"] == 0
    await backup.async_import(hass, file, ["routines", "magic"], dry_run=False)
    restored = hass.data[DATA_MAGIC].get(rule["id"])
    assert [(a["kind"], a["title"], a["routine_id"]) for a in restored["push_actions"]] == [("routine", "Licht an", routine["id"]), ("remind", "Später", ""), ("done", "Erledigt", "")]


async def test_undo_keeps_what_is_not_valid_right_now(hass: HomeAssistant, setup) -> None:  # noqa: F811
    """"Rückgängig" löscht keine Meldung, deren Entität gerade fehlt; eine andere Fassung unter derselben Kennung bleibt nicht aktiv."""
    from homeassistant.helpers import entity_registry as er

    from .test_magic import _rule, _sensor

    device = _device(hass, "Kühlschrank")
    entity = _sensor(hass, device, "t", "20", "temperature", "°C")
    other = _sensor(hass, device, "u", "20", "temperature", "°C")
    manager = hass.data[DATA_MAGIC]
    rule = await manager.async_save_rule(_rule(device, entity))
    er.async_get(hass).async_remove(entity)
    hass.states.async_remove(entity)
    await hass.async_block_till_done()
    before = await backup.async_export(hass, ["magic"])
    await backup.async_import(hass, before, ["magic"], dry_run=False, replace=True)
    assert [r["id"] for r in manager.rules()] == [rule["id"]]
    await manager.async_save_rule({**_rule(device, other), "id": rule["id"]})
    await backup.async_import(hass, before, ["magic"], dry_run=False, replace=True)
    assert manager.rules() == []


async def test_users_with_the_store_of_older_versions(hass: HomeAssistant, setup) -> None:  # noqa: F811
    """Bis Home Assistant 2025.5 liefert das Frontend ein Paar statt eines Objekts: Sichern und Wiederherstellen gehen damit auch."""
    from unittest.mock import patch

    user = await hass.auth.async_create_user("Anna")
    data = {"device_panel_view": {"updated": 1, "desktop": {}}}
    saved: list[dict] = []

    class OldStore:
        async def async_save(self, value: dict) -> None:
            saved.append(dict(value))

    async def old(_hass: HomeAssistant, _user_id: str) -> tuple:
        return OldStore(), data

    with patch("homeassistant.components.frontend.storage.async_user_store", old):
        file = await backup.async_export(hass, ["users"])
        assert user.id in file["sections"]["users"]["items"]
        data.clear()
        report = await backup.async_import(hass, file, ["users"], dry_run=False)
    assert report["sections"]["users"]["changed"] >= 1 and saved and "device_panel_view" in saved[-1]
