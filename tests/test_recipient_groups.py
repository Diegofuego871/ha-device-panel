"""
Empfängergruppen (2.248.0): eigene Gruppen als Dienst notify.<name>. Geprüft sind die Schutzmassnahmen, die auch bei der Schwester-Integration
Alarmageddon gelten: unverändert weiterleiten, jedes Mitglied einzeln (Fehler, Hänger, Fehlendes), Namenskollisionen, keine Schleifen, fremde Dienste
bleiben unberührt, Neuladen, Sicherung, Gruppen von Home Assistant nur lesen.
"""

from __future__ import annotations

import asyncio
from typing import Any

import pytest
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
import voluptuous as vol
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.device_panel import backup, recipient_groups as rg
from custom_components.device_panel.const import DATA_RECIPIENT_GROUPS, DOMAIN


@pytest.fixture
async def setup(hass: HomeAssistant):
    entry = MockConfigEntry(domain=DOMAIN, title="Device Panel", options={"status_notify": False})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return hass.data[DATA_RECIPIENT_GROUPS]


async def ws(client: Any, command: str, **payload: Any) -> dict[str, Any]:
    ws.n += 1
    await client.send_json({"id": ws.n, "type": f"{DOMAIN}/{command}", **payload})
    return await client.receive_json()


ws.n = 0


def test_names_and_members() -> None:
    assert rg.service_name("Familie") == "familie" and rg.service_name("  Mama & Papa ") == "mama_papa"
    # slugify("!!!") liefert "unknown": ohne Buchstabe oder Ziffer gibt es keinen Namen (sonst entstünde ein Dienst "unknown")
    assert rg.service_name("!!!") == "" and rg.valid_name("!!!") is None and rg.valid_name("   ") is None and rg.valid_name(5) is None
    assert rg.valid_name("  Familie   Gross ") == "Familie Gross" and rg.valid_name("x" * (rg.NAME_MAX + 1)) is None
    assert rg.valid_member("notify.mobile_app_anna") == "notify.mobile_app_anna"
    for bad in ("mobile_app_anna", "notify.", "notify.Anna", "light.x", "notify.send_message", "notify.notify", 5, None):
        assert rg.valid_member(bad) is None, bad
    assert rg.valid_members(["notify.a", "notify.a", "kaputt", "notify.b"]) == ["notify.a", "notify.b"]
    assert len(rg.valid_members([f"notify.m{i}" for i in range(50)])) == rg.MAX_MEMBERS


def test_valid_groups_drops_damage_and_duplicates() -> None:
    good = {"id": "0123456789abcdef", "name": "Familie", "members": ["notify.a"]}
    raw = [
        good,
        {**good, "name": "Zweiter"},  # doppelte Kennung
        {"id": "fedcba9876543210", "name": "FAMILIE", "members": []},  # gleicher Dienstname
        {"id": "aaaaaaaaaaaaaaaa", "name": "notify", "members": []},  # reservierter Name
        {"id": "bbbbbbbbbbbbbbbb", "name": "", "members": []},
        {"id": "nicht-hex", "name": "Ok", "members": []},
        "kein dict",
        {"id": "cccccccccccccccc", "name": "Eltern", "members": "kaputt"},
    ]
    assert rg.valid_groups(raw) == [good, {"id": "cccccccccccccccc", "name": "Eltern", "members": []}]
    assert rg.valid_groups("kaputt") == [] and len(rg.valid_groups([{"id": f"{i:016x}", "name": f"G{i}", "members": []} for i in range(40)])) == rg.MAX_GROUPS


async def test_service_forwards_message_title_data_unchanged(hass: HomeAssistant, setup) -> None:
    anna = async_mock_service(hass, "notify", "mobile_app_anna")
    ben = async_mock_service(hass, "notify", "mobile_app_ben")
    await setup.async_add("Familie", ["notify.mobile_app_anna", "notify.mobile_app_ben"])
    data = {"push": {"category": "alarm"}, "actions": [{"action": "A", "title": "Stumm"}], "ttl": 0}
    await hass.services.async_call("notify", "familie", {"message": "Hallo", "title": "Titel", "data": data}, blocking=True)
    for calls in (anna, ben):
        assert len(calls) == 1 and calls[0].data == {"message": "Hallo", "title": "Titel", "data": data}
    await hass.services.async_call("notify", "familie", {"message": "Nur Text", "target": "egal"}, blocking=True)  # unbekannte Felder: erlaubt, ignoriert
    assert anna[1].data == {"message": "Nur Text"}
    with pytest.raises(vol.Invalid):  # ohne message wird der Aufruf abgelehnt
        await hass.services.async_call("notify", "familie", {"title": "x"}, blocking=True)


async def test_one_broken_member_never_stops_the_others(hass: HomeAssistant, setup, monkeypatch: pytest.MonkeyPatch) -> None:
    ok = async_mock_service(hass, "notify", "mobile_app_ok")

    async def boom(call: ServiceCall) -> None:
        raise RuntimeError("geheimer Inhalt der Meldung")

    async def hang(call: ServiceCall) -> None:
        await asyncio.sleep(3600)

    hass.services.async_register("notify", "mobile_app_boom", boom)
    hass.services.async_register("notify", "mobile_app_hang", hang)
    monkeypatch.setattr(rg, "CALL_TIMEOUT_S", 0.05)
    await setup.async_add("Alle", ["notify.mobile_app_boom", "notify.mobile_app_hang", "notify.mobile_app_ok"])
    await hass.services.async_call("notify", "alle", {"message": "geheimer Inhalt der Meldung"}, blocking=True)
    assert len(ok) == 1
    # Ein Mitglied, das es nicht (mehr) gibt, stört ebenso nicht: es steht noch in der Gruppe, der Aufruf scheitert still
    hass.services.async_remove("notify", "mobile_app_boom")
    await hass.services.async_call("notify", "alle", {"message": "nochmal"}, blocking=True)
    assert len(ok) == 2


async def test_log_never_contains_the_message(hass: HomeAssistant, setup, caplog: pytest.LogCaptureFixture) -> None:
    async def boom(call: ServiceCall) -> None:
        raise RuntimeError("geheim")

    hass.services.async_register("notify", "mobile_app_boom", boom)
    await setup.async_add("Alle", ["notify.mobile_app_boom"])
    # Kein Mitglied erreicht: der Aufruf scheitert sichtbar (Automationen und das Panel erfahren es), auch dort ohne den Text
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call("notify", "alle", {"message": "TOPSECRET"}, blocking=True)
    assert "TOPSECRET" not in str(err.value) and "geheim" not in str(err.value)
    assert "TOPSECRET" not in caplog.text and "geheim" not in caplog.text and "RuntimeError" in caplog.text and "Alle" in caplog.text


async def test_name_collisions(hass: HomeAssistant, setup) -> None:
    async_mock_service(hass, "notify", "mobile_app_anna")
    async_mock_service(hass, "notify", "fremd")
    await setup.async_add("Familie", ["notify.mobile_app_anna"])
    for name, code in (("familie", "name_taken"), ("FAMILIE", "name_taken"), ("  Familie ", "name_taken"), ("fremd", "name_taken"), ("notify", "name_taken"),
                       ("send_message", "name_taken"), ("persistent_notification", "name_taken"), ("", "name_required"), ("!!!", "name_required"), ("x" * 41, "name_required")):
        with pytest.raises(rg.GroupError) as err:
            await setup.async_add(name, [])
        assert err.value.code == code, name


async def test_members_are_checked(hass: HomeAssistant, setup) -> None:
    async_mock_service(hass, "notify", "mobile_app_anna")
    await setup.async_add("Familie", ["notify.mobile_app_anna"])
    for members, code in (
        (["notify.gibt_es_nicht"], "unknown_member"),
        (["notify.familie"], "group_member"),  # Gruppe in Gruppe
        (["licht.x"], "invalid_member"),
        ("kaputt", "invalid_member"),
        ([f"notify.m{i}" for i in range(rg.MAX_MEMBERS + 1)], "unknown_member"),
    ):
        with pytest.raises(rg.GroupError) as err:
            await setup.async_add("Neu", members)
        assert err.value.code == code, members
    # Doppelte zählen einmal
    group = await setup.async_add("Doppelt", ["notify.mobile_app_anna", "notify.mobile_app_anna"])
    assert group["members"] == ["notify.mobile_app_anna"]


async def test_update_keeps_a_missing_member_but_new_ones_must_exist(hass: HomeAssistant, setup) -> None:
    async_mock_service(hass, "notify", "mobile_app_anna")
    async_mock_service(hass, "notify", "mobile_app_ben")
    group = await setup.async_add("Familie", ["notify.mobile_app_anna", "notify.mobile_app_ben"])
    hass.services.async_remove("notify", "mobile_app_ben")  # Handy aus, App nicht geladen
    updated = await setup.async_update(group["id"], ["notify.mobile_app_anna", "notify.mobile_app_ben"])
    assert updated["members"] == ["notify.mobile_app_anna", "notify.mobile_app_ben"]
    with pytest.raises(rg.GroupError) as err:
        await setup.async_update(group["id"], ["notify.mobile_app_anna", "notify.mobile_app_clara"])
    assert err.value.code == "unknown_member"
    with pytest.raises(rg.GroupError) as err:
        await setup.async_update("gibtsnicht", [])
    assert err.value.code == "not_found"
    # Der Name ist fest: die Mitglieder ändern sich, der Dienst bleibt
    assert hass.services.has_service("notify", "familie") and setup.items()[0]["name"] == "Familie"


async def test_limits(hass: HomeAssistant, setup) -> None:
    for i in range(rg.MAX_GROUPS):
        await setup.async_add(f"Gruppe {i}", [])
    with pytest.raises(rg.GroupError) as err:
        await setup.async_add("Eine zu viel", [])
    assert err.value.code == "too_many"


async def test_remove_unregisters_the_service(hass: HomeAssistant, setup) -> None:
    group = await setup.async_add("Familie", [])
    assert hass.services.has_service("notify", "familie")
    await setup.async_remove(group["id"])
    assert not hass.services.has_service("notify", "familie") and setup.items() == []
    with pytest.raises(rg.GroupError):
        await setup.async_remove(group["id"])


async def test_no_loop_group_in_group_over_a_foreign_service(hass: HomeAssistant, setup) -> None:
    """Ein fremder Dienst (zum Beispiel eine Gruppe von Home Assistant) ruft die Gruppe wieder auf: der zweite Durchgang wird übersprungen, nichts läuft endlos."""
    seen: list[str] = []

    async def echo(call: ServiceCall) -> None:
        seen.append(call.data["message"])
        # Der fremde Dienst ruft die Gruppe zurück
        await hass.services.async_call("notify", "kreis", {"message": "zurück"}, blocking=True)

    hass.services.async_register("notify", "fremde_gruppe", echo)
    await setup.async_add("Kreis", ["notify.fremde_gruppe"])
    await asyncio.wait_for(hass.services.async_call("notify", "kreis", {"message": "los"}, blocking=True), 5)
    assert seen == ["los"]


async def test_group_is_a_push_target_everywhere(hass: HomeAssistant, setup) -> None:
    """Die Gruppe ist ein Dienst von notify und steht damit in der Auswahl jedes Push-Ziels (Meldungen, Magic Push, Routinen); nach dem Entfernen nicht mehr."""
    from custom_components.device_panel import options_api

    group = await setup.async_add("Test Gruppe", [])
    assert {"value": "notify.test_gruppe", "kind": "service", "group": "own"} in options_api.notify_targets(hass, "none")
    await setup.async_remove(group["id"])
    assert all(t["value"] != "notify.test_gruppe" for t in options_api.notify_targets(hass, "none"))


async def test_two_calls_at_the_same_time_do_not_block_each_other(hass: HomeAssistant, setup) -> None:
    gate = asyncio.Event()
    started: list[str] = []

    async def slow(call: ServiceCall) -> None:
        started.append(call.data["message"])
        await gate.wait()

    hass.services.async_register("notify", "mobile_app_slow", slow)
    await setup.async_add("Familie", ["notify.mobile_app_slow"])
    first = hass.async_create_task(hass.services.async_call("notify", "familie", {"message": "1"}, blocking=True))
    second = hass.async_create_task(hass.services.async_call("notify", "familie", {"message": "2"}, blocking=True))
    await asyncio.sleep(0.05)
    assert sorted(started) == ["1", "2"]  # beide laufen, keine Sperre ("läuft gerade"-Flag)
    gate.set()
    await asyncio.gather(first, second)


async def test_reload_removes_and_restores_services_and_foreign_service_stays(hass: HomeAssistant, setup) -> None:
    async_mock_service(hass, "notify", "mobile_app_anna")
    await setup.async_add("Familie", ["notify.mobile_app_anna"])
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert not hass.services.has_service("notify", "familie")
    # Ein fremder Dienst mit dem Namen der Gruppe erscheint, solange die Integration aus ist: er bleibt unberührt
    foreign = async_mock_service(hass, "notify", "familie")
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    groups = hass.data[DATA_RECIPIENT_GROUPS]
    assert groups.listing()["own"][0]["registered"] is False
    await hass.services.async_call("notify", "familie", {"message": "x"}, blocking=True)
    assert len(foreign) == 1  # es ging an den fremden Dienst, nicht an die Gruppe
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert hass.services.has_service("notify", "familie")  # den fremden Dienst melden wir nicht ab


async def test_reload_brings_the_services_back(hass: HomeAssistant, setup) -> None:
    await setup.async_add("Familie", [])
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert not hass.services.has_service("notify", "familie")
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.services.has_service("notify", "familie") and hass.data[DATA_RECIPIENT_GROUPS].listing()["own"][0]["registered"] is True


async def test_listing_and_ha_groups(hass: HomeAssistant, setup, monkeypatch: pytest.MonkeyPatch) -> None:
    async_mock_service(hass, "notify", "mobile_app_anna")
    async_mock_service(hass, "notify", "mobile_app_ben")
    await setup.async_add("Familie", ["notify.mobile_app_anna"])

    class Fake:
        _service_name = "alle_handys"
        entities = [{"action": "mobile_app_anna"}, {"action": "mobile_app_ben", "data": {"a": 1}}, "kaputt"]

    from homeassistant.components.notify import legacy

    hass.data.setdefault(legacy.NOTIFY_SERVICES, {})["group"] = [Fake()]
    async_mock_service(hass, "notify", "alle_handys")
    info = setup.listing()
    assert info["ha"] == [{"name": "alle_handys", "service": "notify.alle_handys", "members": ["notify.mobile_app_anna", "notify.mobile_app_ben"]}]
    assert info["own"][0]["service"] == "notify.familie" and info["own"][0]["registered"] is True
    # Wählbar sind nur Dienste, keine Gruppen (eigene und die von Home Assistant) und keine Systemdienste
    assert info["candidates"] == ["notify.mobile_app_anna", "notify.mobile_app_ben"]
    with pytest.raises(rg.GroupError) as err:
        await setup.async_add("Neu", ["notify.alle_handys"])
    assert err.value.code == "group_member"
    # Ändert sich die interne Schnittstelle, bleibt die Liste leer (nie ein Fehler)
    hass.data[legacy.NOTIFY_SERVICES]["group"] = [object(), None]
    assert rg.ha_groups(hass) == []
    hass.data[legacy.NOTIFY_SERVICES] = "kaputt"
    assert rg.ha_groups(hass) == []


async def test_websocket_commands(hass: HomeAssistant, setup, hass_ws_client, hass_admin_user) -> None:
    async_mock_service(hass, "notify", "mobile_app_anna")
    client = await hass_ws_client(hass)
    out = await ws(client, "recipient_groups")
    assert out["success"] and out["result"]["own"] == [] and out["result"]["max"] == rg.MAX_GROUPS and out["result"]["candidates"] == ["notify.mobile_app_anna"]
    out = await ws(client, "recipient_group_add", name="Familie", members=["notify.mobile_app_anna"])
    assert out["success"] and out["result"]["own"][0]["name"] == "Familie" and out["result"]["id"] == out["result"]["own"][0]["id"]
    gid = out["result"]["id"]
    out = await ws(client, "recipient_group_add", name="familie", members=[])
    assert not out["success"] and out["error"]["code"] == "name_taken"
    out = await ws(client, "recipient_group_add", name="Neu", members=["notify.gibt_es_nicht"])
    assert out["error"]["code"] == "unknown_member"
    out = await ws(client, "recipient_group_update", group_id=gid, members=[])
    assert out["success"] and out["result"]["own"][0]["members"] == []
    out = await ws(client, "recipient_group_update", group_id="nix", members=[])
    assert out["error"]["code"] == "not_found"
    out = await ws(client, "recipient_group_remove", group_id=gid)
    assert out["success"] and out["result"]["own"] == []


async def test_websocket_is_for_administrators_only(hass: HomeAssistant, setup, hass_ws_client, hass_read_only_user) -> None:
    token = await hass.auth.async_create_refresh_token(hass_read_only_user, "http://127.0.0.1")
    access = hass.auth.async_create_access_token(token)
    client = await hass_ws_client(hass, access)
    out = await ws(client, "recipient_groups")
    assert not out["success"] and out["error"]["code"] == "unauthorized"


async def test_backup_roundtrip(hass: HomeAssistant, setup) -> None:
    async_mock_service(hass, "notify", "mobile_app_anna")
    async_mock_service(hass, "notify", "mobile_app_ben")
    group = await setup.async_add("Familie", ["notify.mobile_app_anna", "notify.mobile_app_ben"])
    file = await backup.async_export(hass, ["monitor"])
    assert file["sections"]["monitor"]["recipient_groups"] == [group]
    await setup.async_remove(group["id"])
    assert setup.items() == []
    report = await backup.async_import(hass, file, ["monitor"], dry_run=False)
    assert setup.items() == [group] and hass.services.has_service("notify", "familie")
    assert report["sections"]["monitor"]["changed"] >= 1
    # Zweites Wiederherstellen: nichts mehr zu ändern
    again = await backup.async_import(hass, file, ["monitor"], dry_run=False)
    assert again["sections"]["monitor"]["skipped"] == [] and setup.items() == [group]


async def test_backup_skips_damage_collisions_and_old_files(hass: HomeAssistant, setup) -> None:
    async_mock_service(hass, "notify", "fremd")
    keep = await setup.async_add("Bleibt", [])
    file = await backup.async_export(hass, ["monitor"])
    file["sections"]["monitor"]["recipient_groups"] = [
        {"id": "0123456789abcdef", "name": "Neu", "members": ["notify.a"]},
        {"id": "fedcba9876543210", "name": "fremd", "members": []},  # fremder Dienst gleichen Namens
        {"id": "kaputt", "name": "X", "members": []},
        "kein dict",
    ]
    report = await backup.async_import(hass, file, ["monitor"], dry_run=False)
    reasons = sorted(s["reason"] for s in report["sections"]["monitor"]["skipped"])
    assert "name_taken" in reasons and reasons.count("invalid") == 2
    assert sorted(g["name"] for g in setup.items()) == ["Bleibt", "Neu"]
    # Eine ältere Sicherung ohne Gruppen lässt die vorhandenen stehen
    old = await backup.async_export(hass, ["monitor"])
    old["sections"]["monitor"].pop("recipient_groups")
    await backup.async_import(hass, old, ["monitor"], dry_run=False, replace=True)
    assert sorted(g["name"] for g in setup.items()) == ["Bleibt", "Neu"]
    # Vorschau ändert nichts
    file["sections"]["monitor"]["recipient_groups"] = []
    await backup.async_import(hass, file, ["monitor"], dry_run=True, replace=True)
    assert len(setup.items()) == 2 and keep["id"] in {g["id"] for g in setup.items()}
    # Mit replace gilt die Liste der Datei
    await backup.async_import(hass, file, ["monitor"], dry_run=False, replace=True)
    assert setup.items() == []
