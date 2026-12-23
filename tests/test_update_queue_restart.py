"""Updates-App (seit 2.261.0): Neustart von Home Assistant, sobald alle gewählten Updates durch sind."""

from __future__ import annotations

import time
from datetime import timedelta
from unittest.mock import patch

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.device_panel import update_queue
from custom_components.device_panel.update_queue import RESTART_DELAY_SECONDS, UpdateQueue


def _item(status: str, restart: bool = False) -> dict:
    return {
        "status": status, "restart": restart, "needs_restart": True, "platform": "x", "entity_id": "update.x", "installed": "1", "settling": False, "cancel": [], "settle_cancel": None,
        "device_id": None, "kind": "devices", "error": None, "latest": "2", "title": "x", "ended": time.time(),
    }


async def _queue(hass: HomeAssistant, statuses: list[str], restart_after: bool = True) -> tuple[UpdateQueue, list[ServiceCall]]:
    calls: list[ServiceCall] = []

    async def fake_restart(call: ServiceCall) -> None:
        calls.append(call)

    hass.services.async_register("homeassistant", "restart", fake_restart)
    q = UpdateQueue(hass)
    q.items = {f"update.u{n}": {**_item(s), "entity_id": f"update.u{n}"} for n, s in enumerate(statuses)}
    q.restart_after = restart_after
    q._restart_ids = set(q.items)
    return q, calls


async def _later(hass: HomeAssistant) -> None:
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=RESTART_DELAY_SECONDS + 1))
    await hass.async_block_till_done()


async def test_restarts_after_all_done(hass: HomeAssistant) -> None:
    q, calls = await _queue(hass, ["running", "waiting"])
    q._end(q.items["update.u0"], "done", pump=False)
    await _later(hass)
    assert calls == []  # das zweite wartet noch
    q.items["update.u1"]["status"] = "running"
    q._end(q.items["update.u1"], "done", pump=False)
    await _later(hass)
    assert len(calls) == 1
    assert q.restart_after is False  # gilt nur für diesen Start


async def test_no_restart_when_a_update_failed(hass: HomeAssistant) -> None:
    q, calls = await _queue(hass, ["running", "running"])
    q._end(q.items["update.u0"], "done", pump=False)
    q._end(q.items["update.u1"], "failed", "boom", pump=False)
    await _later(hass)
    assert calls == []
    assert q.restart_after is False


async def test_no_restart_without_the_switch(hass: HomeAssistant) -> None:
    q, calls = await _queue(hass, ["running"], restart_after=False)
    q._end(q.items["update.u0"], "done", pump=False)
    await _later(hass)
    assert calls == []


async def test_new_update_during_the_delay_postpones_the_restart(hass: HomeAssistant) -> None:
    q, calls = await _queue(hass, ["running"])
    q._end(q.items["update.u0"], "done", pump=False)
    q.items["update.late"] = {**_item("waiting"), "entity_id": "update.late"}
    q._check_restart()  # ein Eintrag wartet wieder: der Termin entfällt
    await _later(hass)
    assert calls == []


async def test_enqueue_sets_the_switch_only_for_normal_updates(hass: HomeAssistant) -> None:
    entries = [
        {"entity_id": "update.a", "device_id": None, "platform": "hacs", "kind": "hacs", "restart": False, "needs_restart": True, "features": 1, "installed": "1", "latest": "2", "title": "A"},
        {"entity_id": "update.home_assistant_core_update", "device_id": None, "platform": "hassio", "kind": "core", "restart": True, "features": 1, "installed": "1", "latest": "2", "title": "Core"},
    ]
    with patch.object(update_queue, "available", lambda _h: entries), patch.object(UpdateQueue, "_pump", lambda self: None), patch.object(UpdateQueue, "_listen", lambda self: None):
        q = UpdateQueue(hass)
        q.enqueue(["update.a"], False, True)
        assert q.restart_after is True and q._restart_ids == {"update.a"}
        q2 = UpdateQueue(hass)
        q2.enqueue(["update.a", "update.home_assistant_core_update"], False, True)
        assert q2.restart_after is False  # Core startet selbst neu
        q3 = UpdateQueue(hass)
        q3.enqueue(["update.a"], False, False)
        assert q3.restart_after is False


def _available(*ids: str, needs_restart: bool = True) -> list[dict]:
    return [{**_item("available"), "entity_id": e, "features": 0, "title": e, "needs_restart": needs_restart} for e in ids]


async def test_no_restart_without_an_integration(hass: HomeAssistant) -> None:
    """Firmware, Apps und Karten brauchen keinen Neustart: der Server lehnt den Wunsch ab, auch wenn ihn ein altes Panel noch schickt (2.269.0)."""
    q, calls = await _queue(hass, [], restart_after=False)
    firmware = _available("update.shelly", needs_restart=False)
    with patch.object(update_queue, "available", return_value=firmware), patch.object(UpdateQueue, "_pump"):
        q.enqueue(["update.shelly"], False, restart_after=True)
        assert q.restart_after is False and q._restart_ids == set()
        q._end(q.items["update.shelly"], "done", pump=False)
    await _later(hass)
    assert calls == []
    # Mit einer Integration daneben gilt er, und er wartet auf beide
    with patch.object(update_queue, "available", return_value=[*firmware, *_available("update.integration")]), patch.object(UpdateQueue, "_pump"):
        q.enqueue(["update.shelly", "update.integration"], False, restart_after=True)
        assert q.restart_after is True and q._restart_ids == {"update.shelly", "update.integration"}
        q._end(q.items["update.integration"], "done", pump=False)
        await _later(hass)
        assert calls == []
        q._end(q.items["update.shelly"], "done", pump=False)
    await _later(hass)
    assert len(calls) == 1


async def test_retry_of_firmware_after_an_integration_was_updated(hass: HomeAssistant) -> None:
    """Die Integration ist durch, die Firmware scheiterte: gelingt sie im zweiten Versuch, kommt der Neustart, den die Integration braucht."""
    q, calls = await _queue(hass, ["running", "running"])
    q.items["update.u1"]["needs_restart"] = False
    q._end(q.items["update.u0"], "done", pump=False)
    q._end(q.items["update.u1"], "failed", "boom", pump=False)
    await _later(hass)
    assert calls == []
    with patch.object(update_queue, "available", return_value=_available("update.u1", needs_restart=False)), patch.object(UpdateQueue, "_pump"):
        q.enqueue(["update.u1"], False, restart_after=False)
        assert q.restart_after is True
        q._end(q.items["update.u1"], "done", pump=False)
    await _later(hass)
    assert len(calls) == 1


async def test_retry_keeps_the_wish_while_others_run(hass: HomeAssistant) -> None:
    """"Erneut versuchen" neben laufenden Updates: "danach neu starten" gilt weiter, auch für das wiederholte."""
    q, calls = await _queue(hass, ["running", "failed"])
    with patch.object(update_queue, "available", return_value=_available("update.u0", "update.u1")), patch.object(UpdateQueue, "_pump"):
        q.enqueue(["update.u1"], False, restart_after=False)
        assert q.restart_after is True and q._restart_ids == {"update.u0", "update.u1"}
        for item in q.items.values():
            q._end(item, "done", pump=False)
    await _later(hass)
    assert len(calls) == 1


async def test_retry_after_the_failure_brings_the_restart_back(hass: HomeAssistant) -> None:
    q, calls = await _queue(hass, ["running", "running"])
    q._end(q.items["update.u0"], "done", pump=False)
    q._end(q.items["update.u1"], "failed", "boom", pump=False)
    await _later(hass)
    assert calls == [] and q.restart_after is False
    with patch.object(update_queue, "available", return_value=_available("update.u1", "update.neu")), patch.object(UpdateQueue, "_pump"):
        q.enqueue(["update.u1"], False, restart_after=False)
        assert q.restart_after is True
        q._end(q.items["update.u1"], "done", pump=False)
    await _later(hass)
    assert len(calls) == 1
    # Ein neuer Start ohne den Schalter startet nicht neu
    with patch.object(update_queue, "available", return_value=_available("update.neu")), patch.object(UpdateQueue, "_pump"):
        q.enqueue(["update.neu"], False, restart_after=False)
        assert q.restart_after is False
