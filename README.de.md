[English](https://github.com/Diegofuego871/ha-device-panel/blob/main/README.md)

<div align="center">

<img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/custom_components/device_panel/brand/icon@2x.png" alt="Device Panel" width="112" height="112">

<h1>Device Panel</h1>

<p><b>Weisst du, ob gerade alle deine Geräte laufen?</b><br>Device Panel zeigt jedes Gerät in Home Assistant auf einen Blick und meldet sich, wenn eines ausfällt, eine Batterie leer wird oder der Empfang nachlässt. Ohne eine einzige Automation.</p>

<p><a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=Diegofuego871&repository=ha-device-panel&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open your Home Assistant instance and open a repository inside the Marketplace."></a></p>

<p><a href="https://diegofuego871.github.io/ha-device-panel/docs/tour/"><img src="https://img.shields.io/badge/%E2%96%B6%20Interaktive%20Tour-18BCF2?style=for-the-badge" alt="Interaktive Tour" height="36"></a> <a href="https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.de.md"><img src="https://img.shields.io/badge/%F0%9F%93%96%20Handbuch-2E8B57?style=for-the-badge" alt="Handbuch" height="36"></a></p>

<p>
<a href="https://hacs.xyz/"><img src="https://img.shields.io/badge/Marketplace-Default-41BDF5.svg" alt="Marketplace Default"></a>
<a href="https://github.com/Diegofuego871/ha-device-panel/releases"><img src="https://img.shields.io/github/v/release/Diegofuego871/ha-device-panel?label=Release" alt="Neuste Version"></a>
<img src="https://img.shields.io/badge/Home%20Assistant-2024.12%2B-41BDF5.svg" alt="Home Assistant 2024.12+">
<a href="https://analytics.home-assistant.io/custom_integrations.json"><img src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FDiegofuego871%2Fha-device-panel%2Fmain%2Fbadges%2Finstalls.json&amp;label=aktive%20Installationen" alt="Aktive Installationen (Home-Assistant-Statistik)"></a>
<a href="https://github.com/Diegofuego871/ha-device-panel/blob/main/LICENSE"><img src="https://img.shields.io/github/license/Diegofuego871/ha-device-panel?label=Lizenz" alt="Lizenz: MIT"></a>
<a href="https://github.com/Diegofuego871/ha-device-panel/actions/workflows/tests.yml"><img src="https://img.shields.io/github/actions/workflow/status/Diegofuego871/ha-device-panel/tests.yml?branch=main&label=Tests" alt="Tests"></a>
<a href="https://github.com/Diegofuego871/ha-device-panel/actions/workflows/validate.yml"><img src="https://img.shields.io/github/actions/workflow/status/Diegofuego871/ha-device-panel/validate.yml?branch=main&label=Marketplace%20%2F%20hassfest" alt="Marketplace / hassfest"></a>
</p>

<p><a href="https://www.buymeacoffee.com/Diego871" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" width="217" height="60"></a></p>

</div>

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/overview-ok.png" alt="Übersicht: alle Geräte online, Verfügbarkeit, Ausfall-Puls und Geräteliste" width="900"></p>

## Was du bekommst

- ✅ **Alles auf einen Blick:** wer online ist, wer ausgefallen ist und seit wann, wer instabil läuft, dazu ein Ausfall-Puls über 24 Stunden
- 🔔 **Meldungen ohne Automation:** eine Vorgabe für alle Geräte, Ausnahmen pro Integration, Label oder Gerät, mit Ruhezeit und Sammelmeldung
- 📈 **Verlauf pro Gerät:** jeder Ausfall mit Dauer, bis zu 12 Monate, dazu die vermutete Ursache, wenn mehrere Geräte zusammen ausfallen
- 🔋 **Batterie und Empfang:** Warnschwellen, Batterie-Verlauf mit Prognose, Empfangsverlauf und der Funkweg bei Bluetooth und Thread
- 🪫 **Welche Batterie hinein muss:** der Batterietyp jedes Geräts (zum Beispiel CR2032 oder 2× AAA), aus einer eingebauten öffentlichen Bibliothek mit über 2400 Geräten, aus Battery Notes oder von dir eingetragen; als Spalte und Filter und gleich in der Meldung bei schwacher Batterie
- ⏱️ **Routinen und Magic Push:** eigene Schaltzeiten und eigene Meldungen, direkt am Gerät eingerichtet
- ⬆️ **Updates an einem Ort:** Geräte, Apps, Integrationen und Home Assistant in einem Fenster starten
- 🛟 **Auch wenn Home Assistant selbst ausfällt:** HealthCheck-Dienste wie Healthchecks.io melden, wenn Home Assistant, das Netz oder der Strom weg ist
- 📱 **Am Handy wie am Computer:** dasselbe Panel als Karten, Deutsch und Englisch, hell und dunkel, mit Sicherung und Einrichtungsassistent

## So sieht es aus

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/overview-ok-mobile.png" alt="Handy: Übersicht, alle Geräte online" width="250"> <img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/popup-mobile.png" alt="Handy: Fenster eines Geräts" width="250"> <img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/battery-mobile.png" alt="Handy: Batterie-Verlauf mit Prognose" width="250"></p>

## Und wenn etwas ausfällt

Dann siehst du sofort, **wer** weg ist, **seit wann** und **warum vermutlich**: Fallen mehrere Geräte gleichzeitig aus, nennt das Panel die gemeinsame Ursache, zum Beispiel die Integration oder ihren Hub. Die Push-Meldung kommt einmal, auf Wunsch gesammelt und nicht mitten in der Nacht.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/overview-mobile.png" alt="Handy: Übersicht mit ausgefallenen Geräten" width="250"> <img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/pulse.png" alt="Fenster mit dem Ausfall-Puls und den Geräten mit Ausfällen in 24 Stunden" width="330"></p>

## Einmal einstellen, wo nötig überschreiben

Jede Einstellung hat bis zu vier Ebenen: **Allgemein → Integration → Label → Gerät**. Die genauere Ebene gewinnt, und jede Zeile im Panel nennt, woher ihr Wert stammt. Das Handbuch erklärt das Prinzip mit Grafiken: [Die vier Ebenen](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.de.md#die-vier-ebenen).

## Installation

Device Panel steht im Standard-Katalog des **Marketplace** (Einstellungen › Marketplace in Home Assistant).

1. Marketplace → nach "Device Panel" suchen (oder den blauen Knopf oben benutzen, er öffnet die Integration in deinem Marketplace).
2. "Device Panel" herunterladen und Home Assistant neu starten.
3. Einstellungen → Geräte & Dienste → Integration hinzufügen → "Device Panel".

<details>
<summary><b>Manuelle Installation, Updates und Entfernen</b></summary>

Ersatzweg, falls die Suche es nicht findet (zum Beispiel mit einer alten Version): Marketplace → "Add from link" → `https://github.com/Diegofuego871/ha-device-panel`, Typ "Integration".

Updates: Damit der Marketplace sofort nach einer neuen Version von Device Panel sucht (er prüft nur alle paar Stunden), lege im Launcher eine App der Art "Aktion" an mit dem Befehl `marketplace/repository/refresh` und den Daten `{"repository": "1400201233"}` (die ID des Repositorys von Device Panel, dieselbe wie früher bei HACS; mit dem Marketplace von Home Assistant 2026.11 geprüft). Die Einstellungen (Zahnrad) zeigen die installierte und die neueste Version und aktualisieren über den Marketplace. Solange eine Vorabversion installiert ist, steht hinter dem Titel der Version eine violette Pille "Vorabversion" (sie verschwindet, sobald das Release offiziell ist). Vorabversionen (`b` oder `rc` in der Nummer oder bei GitHub als Pre-release markiert) sind optional: "Vorabversionen anzeigen" (Einstellungen › Panel › Updates), danach im Marketplace-Gerät "Pre-release" selbst einschalten (der Hinweis im Panel führt dorthin); das Panel ändert keine Entitäten des Marketplace. Optional "Updates automatisch installieren" (braucht die tägliche Prüfung): Eine gefundene Version (auch eine Vorabversion, wenn Vorabversionen angezeigt werden) wird über den Marketplace installiert, den Neustart von Home Assistant machst du selbst; ein roter Punkt am Zahnrad zeigt, dass der Neustart aussteht. Solange es arbeitet, zeigt die Versionsleiste in den Einstellungen nach dem Titel eine kleine "Auto"-Pille. Die tägliche Prüfung kann zu einer festen Uhrzeit laufen, und ein optionaler Push (einmal pro Version, Empfänger wählbar) meldet eine gefundene oder installierte Version.

### Manuell

`custom_components/device_panel` nach `config/custom_components/` kopieren und Home Assistant neu starten.

### Entfernen

Einstellungen → Geräte & Dienste → "Device Panel" → ⋮ → Löschen. Das löscht auch die eigenen Dateien der Integration (`.storage/device_panel.*`). Die Register von Home Assistant werden nie verändert. Danach im Marketplace entfernen und neu starten.

</details>

## Handbuch

<p><a href="https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.de.md"><img src="https://img.shields.io/badge/%F0%9F%93%96%20Handbuch-2E8B57?style=for-the-badge" alt="Handbuch" height="44"></a></p>

Alle Funktionen im Detail, mit Bildern und Grafiken:

- [Die vier Ebenen](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.de.md#die-vier-ebenen)
- [Übersicht und Geräteliste](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.de.md#übersicht-und-geräteliste)
- [Alles zu einem Gerät](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.de.md#alles-zu-einem-gerät)
- [Meldungen](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.de.md#meldungen)
- [Magic Push: eigene Meldungen](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.de.md#magic-push-eigene-meldungen)
- [Routinen](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.de.md#routinen)
- [Updates](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.de.md#updates)
- [HealthCheck-Dienste](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.de.md#healthcheck-dienste)
- [App-Launcher und Protokoll](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.de.md#app-launcher-und-protokoll)
- [Einstellungen im Panel](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.de.md#einstellungen-im-panel)
- [KI-Einschätzung (optional)](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.de.md#ki-einschätzung-optional)
- [Entitäten für Automationen](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.de.md#entitäten-für-automationen)
- [Dashboard-Karten](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.de.md#dashboard-karten)
- [Auf dem Handy](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.de.md#auf-dem-handy)
- [Gut zu wissen](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.de.md#gut-zu-wissen)

Alle Bilder zeigen erfundene Daten.
## Entwicklung und Tests

- Python mit echtem Home Assistant: `pip install pytest-homeassistant-custom-component` (Python 3.13), dann `python -m pytest`.
- Panel: `cd tests/panel && npm ci && npx playwright-core install chromium && node run.mjs`. Die Printscreens im README und im Handbuch stammen aus `node readme-shots.mjs` (erfundene Daten), die Grafiken aus `node docs/graphics/render.mjs`.

## Änderungsprotokoll

Siehe [CHANGELOG.de.md](https://github.com/Diegofuego871/ha-device-panel/blob/main/CHANGELOG.de.md).

## Lizenz

MIT, siehe [LICENSE](https://github.com/Diegofuego871/ha-device-panel/blob/main/LICENSE).
