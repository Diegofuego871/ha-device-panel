[Deutsch](https://github.com/Diegofuego871/ha-device-panel/blob/main/README.de.md)

<div align="center">

<img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/custom_components/device_panel/brand/icon@2x.png" alt="Device Panel" width="112" height="112">

<h1>Device Panel</h1>

<p><b>Do you know whether all your devices are running right now?</b><br>Device Panel shows every device in Home Assistant at a glance and tells you when one goes offline, a battery runs low or the signal gets weak. Without a single automation.</p>

<p><a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=Diegofuego871&repository=ha-device-panel&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open your Home Assistant instance and open a repository inside the Marketplace."></a></p>

<p><a href="https://diegofuego871.github.io/ha-device-panel/docs/tour/"><img src="https://img.shields.io/badge/%E2%96%B6%20Interactive%20tour-18BCF2?style=for-the-badge" alt="Interactive tour" height="36"></a> <a href="https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.md"><img src="https://img.shields.io/badge/%F0%9F%93%96%20Manual-2E8B57?style=for-the-badge" alt="Manual" height="36"></a></p>

<p>
<a href="https://hacs.xyz/"><img src="https://img.shields.io/badge/Marketplace-Default-41BDF5.svg" alt="Marketplace Default"></a>
<a href="https://github.com/Diegofuego871/ha-device-panel/releases"><img src="https://img.shields.io/github/v/release/Diegofuego871/ha-device-panel?label=release" alt="Latest release"></a>
<img src="https://img.shields.io/badge/Home%20Assistant-2024.12%2B-41BDF5.svg" alt="Home Assistant 2024.12+">
<a href="https://analytics.home-assistant.io/custom_integrations.json"><img src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FDiegofuego871%2Fha-device-panel%2Fmain%2Fbadges%2Finstalls.json" alt="Active installs (Home Assistant analytics)"></a>
<a href="https://github.com/Diegofuego871/ha-device-panel/blob/main/LICENSE"><img src="https://img.shields.io/github/license/Diegofuego871/ha-device-panel?label=licence" alt="Licence: MIT"></a>
<a href="https://github.com/Diegofuego871/ha-device-panel/actions/workflows/tests.yml"><img src="https://img.shields.io/github/actions/workflow/status/Diegofuego871/ha-device-panel/tests.yml?branch=main&label=tests" alt="Tests"></a>
<a href="https://github.com/Diegofuego871/ha-device-panel/actions/workflows/validate.yml"><img src="https://img.shields.io/github/actions/workflow/status/Diegofuego871/ha-device-panel/validate.yml?branch=main&label=Marketplace%20%2F%20hassfest" alt="Marketplace / hassfest"></a>
</p>

<p><a href="https://www.buymeacoffee.com/Diego871" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" width="217" height="60"></a></p>

</div>

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/overview-ok.png" alt="Overview: all devices online, availability, outage pulse and device list" width="900"></p>

## What you get

- ✅ **Everything at a glance:** who is online, who is offline and since when, who is unstable, plus an outage pulse over 24 hours
- 🔔 **Notifications without automations:** one default for all devices, exceptions per integration, label or device, with quiet hours and a summary
- 📈 **History per device:** every outage with its duration, up to 12 months, plus the likely cause when several devices fail together
- 🔋 **Battery and signal:** warning thresholds, battery history with a forecast, signal history and the radio path for Bluetooth and Thread
- 🪫 **Which battery it takes:** the battery type of each device (e.g. CR2032 or 2× AAA), from a built-in public library of more than 2400 devices, from Battery Notes or entered by you; as a column and filter, and right in the low-battery notification
- ⏱️ **Routines and Magic Push:** your own switching times and your own notifications, set up right at the device
- ⬆️ **Updates in one place:** start devices, apps, integrations and Home Assistant from one window
- 🛟 **Even when Home Assistant itself fails:** HealthCheck services such as Healthchecks.io tell you when Home Assistant, the network or the power is gone
- 📱 **On the phone as on the computer:** the same panel as cards, English and German, light and dark, with backup and a setup wizard

## What it looks like

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/overview-ok-mobile.png" alt="Phone: overview, all devices online" width="250"> <img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/popup-mobile.png" alt="Phone: window of a device" width="250"> <img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/battery-mobile.png" alt="Phone: battery history with forecast" width="250"></p>

## And when something fails

Then you see at once **who** is gone, **since when** and **why, probably**: if several devices fail at the same time, the panel names the common cause, for example the integration or its hub. The push notification comes once, as a summary if you like, and not in the middle of the night.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/overview-mobile.png" alt="Phone: overview with offline devices" width="250"> <img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/pulse.png" alt="Window with the outage pulse and the devices with outages in 24 hours" width="330"></p>

## Set it once, override where needed

Every setting has up to four levels: **General → Integration → Label → Device**. The more specific level wins, and every row in the panel says where its value comes from. The manual explains the principle with graphics: [The four levels](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.md#the-four-levels).

## Installation

Device Panel is in the default catalog of the **Marketplace** (Settings › Marketplace in Home Assistant).

1. Marketplace → search for "Device Panel" (or use the blue button above, it opens the integration in your Marketplace).
2. Download "Device Panel" and restart Home Assistant.
3. Settings → Devices & services → Add integration → "Device Panel".

<details>
<summary><b>Manual installation, updates and removal</b></summary>

Fallback, if the search does not find it (for example with an old version): Marketplace → "Add from link" → `https://github.com/Diegofuego871/ha-device-panel`, type "Integration".

Updates: to make the Marketplace look for a new version of Device Panel right away (it checks only every few hours), create an app of the kind "Action" in the launcher with the command `marketplace/repository/refresh` and the data `{"repository": "1400201233"}` (the ID of the repository of Device Panel, the same as in HACS before; tested with the Marketplace of Home Assistant 2026.11). The settings (gear icon) show the installed and the newest version and update via the Marketplace. While a pre-release is installed, a violet pill "pre-release" stands behind the version title (it disappears once the release is made official). Pre-releases (`b` or `rc` in the number, or marked as pre-release on GitHub) are optional: "Show pre-releases" (Settings › Panel › Updates), then switch on "Pre-release" on the Marketplace device yourself (the note in the panel links there); the panel does not change Marketplace entities. Optionally "Install updates automatically" (needs the daily check): a found version (a pre-release too, if pre-releases are shown) is installed through the Marketplace, you only restart Home Assistant yourself; a red dot on the gear shows that the restart is pending. While it works, the version bar in the settings shows a small "Auto" pill after the title. The daily check can run at a set time, and an optional push (once per version, recipient selectable) tells you about a found or installed version.

### Manual

Copy `custom_components/device_panel` to `config/custom_components/` and restart Home Assistant.

### Removal

Settings → Devices & services → "Device Panel" → ⋮ → Delete. This also deletes the integration's own files (`.storage/device_panel.*`). The registries of Home Assistant are never changed. Then remove it in the Marketplace and restart.

</details>

## Manual

<p><a href="https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.md"><img src="https://img.shields.io/badge/%F0%9F%93%96%20Manual-2E8B57?style=for-the-badge" alt="Manual" height="44"></a></p>

All features in detail, with pictures and graphics:

- [The four levels](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.md#the-four-levels)
- [Overview and device list](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.md#overview-and-device-list)
- [Everything about one device](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.md#everything-about-one-device)
- [Notifications](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.md#notifications)
- [Magic Push: your own messages](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.md#magic-push-your-own-messages)
- [Routines](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.md#routines)
- [Updates](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.md#updates)
- [HealthCheck services](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.md#healthcheck-services)
- [App launcher and history](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.md#app-launcher-and-history)
- [Settings in the panel](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.md#settings-in-the-panel)
- [AI assessment (optional)](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.md#ai-assessment-optional)
- [Entities for automations](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.md#entities-for-automations)
- [Dashboard cards](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.md#dashboard-cards)
- [On the phone](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.md#on-the-phone)
- [Good to know](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.md#good-to-know)

All pictures show invented data.
## Development and tests

- Python with a real Home Assistant: `pip install pytest-homeassistant-custom-component` (Python 3.13), then `python -m pytest`.
- Panel: `cd tests/panel && npm ci && npx playwright-core install chromium && node run.mjs`. The screenshots in the README and the manual come from `node readme-shots.mjs` (invented data), the graphics from `node docs/graphics/render.mjs`.

## Changelog

See [CHANGELOG.md](https://github.com/Diegofuego871/ha-device-panel/blob/main/CHANGELOG.md).

## License

MIT, see [LICENSE](https://github.com/Diegofuego871/ha-device-panel/blob/main/LICENSE).
