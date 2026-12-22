"""Eigenes Panel (seit 2.259.0): Registrierung mit und ohne `handle_safe_area` und die Dateien des Einstiegs."""

from __future__ import annotations

import re
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from homeassistant.components import panel_custom
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components import device_panel
from custom_components.device_panel.const import (
    DOMAIN,
    PANEL_ELEMENT,
    PANEL_MODULE_URL,
    PANEL_PAGE_URL,
    PANEL_STATIC_URL_PATH,
    PANEL_URL_PATH,
)


async def _setup(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="Device Panel")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def test_handles_safe_area_reads_the_signature(monkeypatch) -> None:
    async def old(hass, frontend_url_path, webcomponent_name, *, embed_iframe=False):  # noqa: ANN001
        return None

    async def new(hass, frontend_url_path, webcomponent_name, *, embed_iframe=False, handle_safe_area=False):  # noqa: ANN001
        return None

    monkeypatch.setattr(panel_custom, "async_register_panel", old)
    assert device_panel.handles_safe_area() is False
    monkeypatch.setattr(panel_custom, "async_register_panel", new)
    assert device_panel.handles_safe_area() is True

    # Eine Signatur, die sich nicht lesen lässt: im Zweifel das iframe-Panel
    def broken(_func):  # noqa: ANN001
        raise ValueError("keine Signatur")

    monkeypatch.setattr(device_panel.inspect, "signature", broken)
    assert device_panel.handles_safe_area() is False


async def test_registers_custom_panel_with_safe_area(hass: HomeAssistant, monkeypatch) -> None:
    """Ab Home Assistant 2026.9: eigenes Panel im iframe-Dokument, nur für Administratoren, Abstände vom Panel selbst."""
    register = AsyncMock()
    monkeypatch.setattr(device_panel, "handles_safe_area", lambda: True)
    monkeypatch.setattr(panel_custom, "async_register_panel", register)
    await _setup(hass)
    register.assert_awaited_once()
    kwargs = register.await_args.kwargs
    assert kwargs["frontend_url_path"] == PANEL_URL_PATH
    assert kwargs["webcomponent_name"] == PANEL_ELEMENT == "device-panel"
    assert kwargs["module_url"] == PANEL_MODULE_URL and PANEL_MODULE_URL.startswith(f"{PANEL_STATIC_URL_PATH}/entry.js?v=")
    assert kwargs["embed_iframe"] is True
    assert kwargs["handle_safe_area"] is True
    assert kwargs["require_admin"] is True
    # Nie ohne Anmeldung zugänglich und keine fremden Quellen
    assert not kwargs.get("trust_external")
    assert "js_url" not in kwargs


async def test_falls_back_to_iframe_panel_without_safe_area(hass: HomeAssistant, monkeypatch) -> None:
    """Home Assistant vor 2026.9: eingebautes iframe-Panel wie bisher (Kopf und Abstände von Home Assistant)."""
    register = AsyncMock()
    monkeypatch.setattr(device_panel, "handles_safe_area", lambda: False)
    monkeypatch.setattr(panel_custom, "async_register_panel", register)
    await _setup(hass)
    register.assert_not_awaited()
    panel = hass.data["frontend_panels"][PANEL_URL_PATH]
    assert panel.component_name == "iframe"
    assert panel.config == {"url": PANEL_PAGE_URL}
    assert panel.require_admin is True


def test_no_module_is_imported_without_the_cache_buster() -> None:
    """Ein statischer Import trägt kein ?v=: nach einem Update käme die alte Datei aus dem Zwischenspeicher neben der neuen, das Panel bliebe leer."""
    folder = Path(__file__).parent.parent / "custom_components" / "device_panel" / "panel"
    bad = [
        f"{path.name}:{number}: {line.strip()}"
        for path in sorted(folder.glob("*.js"))
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if re.match(r"\s*(import\s*[\w{*\"']|export\s[^=(]*\sfrom\s)", line)
    ]
    assert not bad, "\n".join(bad)


@pytest.mark.parametrize("name", ["entry.js", "frame.js"])
async def test_entry_files_are_served(hass: HomeAssistant, hass_client_no_auth, name: str) -> None:
    await _setup(hass)
    client = await hass_client_no_auth()
    resp = await client.get(f"{PANEL_STATIC_URL_PATH}/{name}")
    assert resp.status == 200
    text = await resp.text()
    if name == "entry.js":
        # Das Merkmal steht vor dem Laden des Panels, und das Panel kommt mit dem Cache-Buster (nie ein statischer Import)
        assert text.index("__dpOwnHead = true") < text.index("device-panel.js")
        assert "import(`./device-panel.js${V}`)" in text
        assert not any(line.startswith("import ") for line in text.splitlines())
    else:
        assert "--accent-color" in text and "watchTheme" in text
