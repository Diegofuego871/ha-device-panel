"""Routinen, während etwas dazwischenkommt: Neuladen, Bearbeiten, Wiederholung, hängende Meldung, Neustart des Teils (behoben in 2.268.0)."""

from __future__ import annotations

import asyncio
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

from custom_components.device_panel import routines
from custom_components.device_panel.const import DATA_ROUTINES, DATA_STATUS

from .test_outage_notify import _device, _options, setup  # noqa: F401  (Fixture "setup")
from .test_routine_trigger import MOTION, _set, _trig
from .test_routines import _raw, _restart, _switch, _tick, _zurich  # noqa: F401  (Fixture "_zurich")


@pytest.fixture(autouse=True)
def _no_gap(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(routines, "CALL_GAP_S", 0)


class Gate:
    """Ein Schaltdienst, der erst antwortet, wenn der Test es will."""

    def __init__(self, hass: HomeAssistant, service: str) -> None:
        self.calls: list[Any] = []
        self.started, self.go = asyncio.Event(), asyncio.Event()
        hass.services.async_register("switch", service, self._handle)

    async def _handle(self, call: Any) -> None:
        self.calls.append(call)
        self.started.set()
        await self.go.wait()


async def _at(hass: HomeAssistant, freezer, when: str, *, settle: bool = True) -> None:
    freezer.move_to(when)
    async_fire_time_changed(hass)
    if settle:
        await hass.async_block_till_done()


def _due(manager: Any, routine: dict[str, Any]) -> str:
    return dt_util.as_local(dt_util.utc_from_timestamp(manager.runtime(routine["id"])["due"])).strftime("%d.%m. %H:%M")


async def test_reload_during_a_run_switches_once(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    """Umschalten, während die Integration neu lädt: der alte Lauf wird abgewartet, weder heute noch morgen schaltet es doppelt."""
    freezer.move_to("2026-03-10 12:00:00+01:00")
    gate = Gate(hass, "toggle")
    device = _device(hass, "Stecker")
    plug = _switch(hass, device)
    manager = hass.data[DATA_ROUTINES]
    saved = await manager.async_save_routine(_raw(device, plug, action="toggle", kind="repeat", repeat="daily", time="13:00", delay_s=None))
    await _at(hass, freezer, "2026-03-10 13:00:01+01:00", settle=False)
    await gate.started.wait()
    hass.data.pop(DATA_ROUTINES)
    stop = asyncio.create_task(manager.async_stop())
    for _ in range(5):
        await asyncio.sleep(0)
    assert not stop.done()
    gate.go.set()
    await stop
    fresh = routines.RoutineManager(hass)
    await fresh.async_start()
    hass.data[DATA_ROUTINES] = fresh
    await hass.async_block_till_done()
    assert len(gate.calls) == 1 and _due(fresh, saved) == "11.03. 13:00" and not manager._handles
    await _at(hass, freezer, "2026-03-11 13:00:02+01:00")
    assert len(gate.calls) == 2


async def test_new_time_saved_during_a_run_counts(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    freezer.move_to("2026-03-10 12:00:00+01:00")
    gate = Gate(hass, "turn_on")
    device = _device(hass, "Stecker")
    plug = _switch(hass, device)
    manager = hass.data[DATA_ROUTINES]
    saved = await manager.async_save_routine(_raw(device, plug, kind="repeat", repeat="daily", time="13:00", delay_s=None))
    await _at(hass, freezer, "2026-03-10 13:00:01+01:00", settle=False)
    await gate.started.wait()
    await manager.async_save_routine({**saved, "time": "18:00"})
    gate.go.set()
    await hass.async_block_till_done()
    assert _due(manager, saved) == "10.03. 18:00"
    # Nur der Name geändert: der Lauf zählt, der nächste ist morgen und nicht gleich nochmals
    gate.started.clear()
    gate.go.clear()
    await _at(hass, freezer, "2026-03-10 18:00:01+01:00", settle=False)
    await gate.started.wait()
    await manager.async_save_routine({**manager.get(saved["id"]), "name": "Neu"})
    gate.go.set()
    await hass.async_block_till_done()
    await _tick(hass, freezer, 5)
    assert len(gate.calls) == 2 and _due(manager, saved) == "11.03. 18:00"


async def test_one_time_routine_renamed_during_its_run_is_done(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    freezer.move_to("2026-03-10 12:00:00+01:00")
    gate = Gate(hass, "turn_on")
    device = _device(hass, "Stecker")
    plug = _switch(hass, device)
    manager = hass.data[DATA_ROUTINES]
    saved = await manager.async_save_routine(_raw(device, plug, delay_s=60))
    freezer.tick(61)
    async_fire_time_changed(hass)
    await gate.started.wait()
    await manager.async_save_routine({**saved, "name": "Neu"})
    gate.go.set()
    await hass.async_block_till_done()
    assert manager.get(saved["id"])["enabled"] is False and manager.runtime(saved["id"])["due"] is None


async def test_failed_target_does_not_stay_the_only_one(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    """Nach einem Lauf mit einem gescheiterten Ziel (und verpasster Wiederholung) schaltet der nächste Lauf wieder alle."""
    freezer.move_to("2026-03-10 12:00:00+01:00")
    on = async_mock_service(hass, "switch", "turn_on")
    a, b = _device(hass, "A"), _device(hass, "B")
    first, second = _switch(hass, a, "la"), _switch(hass, b, "lb", "unavailable")
    manager = hass.data[DATA_ROUTINES]
    saved = await manager.async_save_routine(_raw(a, first, kind="repeat", repeat="daily", time="13:00", delay_s=None, more=[{"device_id": b.id, "entity_id": second, "action": "on"}]))
    await _at(hass, freezer, "2026-03-10 13:00:01+01:00")
    assert manager.runtime(saved["id"])["retry_ids"] == [second]
    await manager.async_stop()
    freezer.tick(3 * 3600)
    hass.states.async_set(second, "off")
    manager = await _restart(hass)
    assert manager.runtime(saved["id"])["retry_ids"] == []
    on.clear()
    await _at(hass, freezer, "2026-03-11 13:00:02+01:00")
    assert sorted(c.data["entity_id"] for c in on) == sorted([first, second])


async def test_new_trigger_during_a_retry_switches_all(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    on = async_mock_service(hass, "switch", "turn_on")
    await _set(hass, MOTION, "off")
    a, b = _device(hass, "A"), _device(hass, "B")
    first, second = _switch(hass, a, "la"), _switch(hass, b, "lb", "unavailable")
    manager = hass.data[DATA_ROUTINES]
    saved = await manager.async_save_routine(_trig(a, first, pause_s=10, more=[{"device_id": b.id, "entity_id": second, "action": "on"}]))
    await _set(hass, MOTION, "on")
    assert manager.runtime(saved["id"])["retry_ids"] == [second]
    hass.states.async_set(second, "off")
    await _set(hass, MOTION, "off")
    freezer.tick(60)
    on.clear()
    await _set(hass, MOTION, "on")
    assert sorted(c.data["entity_id"] for c in on) == sorted([first, second])


async def test_hanging_push_does_not_stop_the_others(hass: HomeAssistant, setup, freezer, monkeypatch) -> None:  # noqa: F811
    monkeypatch.setattr(routines, "NOTIFY_WAIT_S", 0.01)
    never = asyncio.Event()

    async def hang(_call: Any) -> None:
        await never.wait()

    hass.services.async_register("notify", "handy", hang)
    on = async_mock_service(hass, "switch", "turn_on")
    await _options(hass, notify_service="notify.handy")
    device = _device(hass, "Stecker")
    first, second = _switch(hass, device), _switch(hass, device, "q")
    manager = hass.data[DATA_ROUTINES]
    await manager.async_save_routine(_raw(device, first, delay_s=60, push=True))
    await manager.async_save_routine(_raw(device, second, delay_s=120))
    for seconds in (61, 61):
        freezer.tick(seconds)
        async_fire_time_changed(hass)
        # Die Uhr des Event Loops steht mit der gestellten Zeit still: in kleinen Schritten weiter, damit Zeitlimits ablaufen
        for _ in range(40):
            freezer.tick(0.005)
            await asyncio.sleep(0)
    assert [c.data["entity_id"] for c in on] == [first, second]
    never.set()
    await hass.async_block_till_done()


async def test_switches_follow_a_restarted_part(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    """Teil "Routinen" in der Status-App neu gestartet: Schalter und Knopf in Home Assistant steuern das neue Objekt."""
    on = async_mock_service(hass, "switch", "turn_on")
    device = _device(hass, "Stecker")
    plug = _switch(hass, device)
    old = hass.data[DATA_ROUTINES]
    saved = await old.async_save_routine(_raw(device, plug, kind="repeat", repeat="daily", time="13:00", delay_s=None, ha_switch=True))
    await hass.async_block_till_done()
    switch, button = old.switch_entity_id(saved["id"]), old.button_entity_id(saved["id"])
    status = hass.data[DATA_STATUS]
    parts = status.evaluate
    status.evaluate = lambda now=None: [{**p, "state": "fail"} if p["id"] == "routines" else p for p in parts(now)]
    await status.async_restart("routines")
    status.evaluate = parts
    await hass.async_block_till_done()
    new = hass.data[DATA_ROUTINES]
    assert new is not old and new.switch_entity_id(saved["id"]) == switch
    switches = hass.data["entity_components"]["switch"] if "entity_components" in hass.data else hass.data["switch"]
    await switches.get_entity(switch).async_turn_off()
    assert new.get(saved["id"])["enabled"] is False and hass.states.get(switch).state == "off"
    buttons = hass.data["entity_components"]["button"] if "entity_components" in hass.data else hass.data["button"]
    await buttons.get_entity(button).async_press()
    assert len(on) == 1 and new.runtime(saved["id"])["last"]["ok"] is True
    # Eine neue Routine bekommt ihren Schalter auch nach dem Neustart
    more = await new.async_save_routine(_raw(device, plug, name="Zweite", kind="repeat", repeat="daily", time="14:00", delay_s=None, ha_switch=True))
    await hass.async_block_till_done()
    assert new.switch_entity_id(more["id"]) is not None
