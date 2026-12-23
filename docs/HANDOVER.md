# Übergabe: Stand und nächste Schritte

Einstieg für jede neue Claude-Code-Session. Zuerst diese Datei lesen, dann
`CLAUDE.md`, `docs/CONCEPT.md`, `docs/LEARNINGS.md`, `docs/DESIGN.md`.

## Stand (2.269.0, Neustart-Schalter der App "Updates" nur bei Integrationen)

- Frage und Entscheid des Nutzers (2026-12-23): Der Schalter "Danach Home Assistant neu starten" stand auch bei Firmware (Shelly). Neu nur mit einer Integration aus HACS/Marketplace in der Auswahl. Vorher erkennbar an `entity_picture` der
  Update-Entität: HACS (`update.py`) und der eingebaute Marketplace (`marketplace/update.py`, geprüft in 2026.12.0) setzen es nur bei der Kategorie "integration". Feld `needs_restart` in `update_queue.available`; der Server verwirft `restart_after`
  ohne eine solche Integration. Fiele das Merkmal weg, fehlte der Schalter; der Hinweis "Neustart nötig" (`restart_pending.py`) hängt nicht daran.

## Stand (2.268.1, Fenster "Eigene App" breiter)

- Wunsch des Nutzers (2026-12-23, Bildschirmfoto): `dialog.app-dlg` auf dem Computer 640 statt 480 px; ab 601 px zehn Symbole je Reihe und alle zehn Farben in einer Reihe. Handy unverändert (8 und 5 je Reihe). Prüfung in `launcher-e2e`.

## Stand (2.268.0, zweiter Teil des Reviews)

- Nutzer: aus dem Bericht alles umsetzen ausser SEC-B2-01 und SEC-B1-02 (verworfen, nicht wieder vorschlagen), alles in einem Paket. Gerätewechsel mit offenen Änderungen: Rückfrage statt still verwerfen.
- Backend: `renames.py` (umbenannte Entitäten), `quiet.py`/`backup_alert.py`/`magic.py` warten auf Start und Push-Ziele, `routines.py` (`_stopped`, `planned`, `adopt`), `charge.py` `_live_token_gone` (weggewischte Live-Aktivität am fehlenden Token; core#183255 ist weiterhin offen, die Lösung wirkt mit und ohne).
- Geteilte Liste: `devices.async_shared_list` (5 s, WS `list_devices` mit `shared: true`); das Panel sendet `shared` nur im Takt, nach `_fetch(true)` nicht. Das geteilte Ergebnis nie verändern.
- Ablagen: `availability_alive` (Lebenszeichen, reicht nie über das gespeicherte Protokoll hinaus: `_unsaved`), `signal_recent` (24 Std., alle 15 Min.) neben `signal` (lang, alle 6 Std.); beim Laden zusammengeführt. Steht in `signal` noch `blocks`, ist es die alte Form und gilt allein. `thin_via` ab `VIA_MAX` Wechseln.
- Panel: `_escape` gibt dem obersten Fenster sein `cancel`, `mergeIds`/`mergeFields` für Benutzerdaten, `_openWork`, `setTable`/`morphRow` (nur geänderte Zeilen), `card.js` lädt Texte und Stile erst mit einer Karte. Suiten `dataloss-e2e`, `perf-e2e`; Tests `test_lost_messages`, `test_routine_runs`, `test_performance`.
- Zweites Paket in derselben Version (Nutzer: "alle machen"): alle übrigen Befunde. Neu:
  - `panel/clock.js`: Klasse `Date`, die in der Zeitzone aus dem HA-Profil rechnet, dazu `clockOpts` (Zeitformat). Jedes Modul, das mit Ortszeit rechnet, holt sich `const { Date } = await import("./clock.js…")`; nie `globalThis.Date` für Anzeigen. Einstellung über `setClock(hass)`.
  - `panel/server-text.js`: englische Fassung der deutschen Servertexte (`vol.Invalid`), deutscher Text als Schlüssel. Ein neuer Text im Backend gehört dort hinein (Test in `test_translations.py`). `errText` übersetzt von selbst.
  - `panel/pulse.js`: Messpunkt des Pulses für Panel und Karte (`transform` in `cqw`/`cqh`).
  - `panel_files.py`: Panel-Dateien komprimiert aus `.cache/device_panel/<Hash>`; ausgeliefert wird bis zum Neustart derselbe Ordner. Änderungen an Dateien im Integrationsordner wirken darum erst nach einem Neustart von Home Assistant.
  - WS `set_devices_settings` (Assistent, viele Geräte auf einmal), `get_log` entfernt.
  - `labels.safe_error` für jeden Fehlertext fremder Dienste, der gespeichert oder angezeigt wird. Symbole der Meldungen mit HMAC im Namen (`device_panel.push_icons`).
  - Gescheitertes Einrichten räumt auf (`_async_teardown`).
- Bewusst nicht umgesetzt: Git-Historie umschreiben (zwei Commits mit privater Mailadresse), Dependabot (legt Branches an), `noqa`-Marken, Wächter-Prüfungen "gibt es nicht mehr" in den Suiten.
- Ältere Abschnitte dieser Datei liegen in `docs/HANDOVER-ARCHIV.md`.

## Stand (2.267.2, Korrekturen aus dem vollständigen Review)

- Nutzer: vollständiges Review (Performance, Security, Logik, Altlasten) mit unabhängiger Gegenprüfung. Behoben ist, was im Normalbetrieb nichts ändert (Commits "review: ID …"), dazu auf seine Freigabe vier Fehler mit sichtbarer Wirkung: `availability.py` (`watch` überschrieben), `push.py` (`conn_usb`), `routines.py` (`_release_stuck`), `routine-trigger.js` (Komma bei "ist", nur für Entitäten mit Zahl).
- `_release_stuck` (in `_arm`): Zurückschalten ohne Zeitpunkt und ohne Auslöser wird verworfen, das Gerät bleibt an (Entscheid des Nutzers). Läuft auch beim Start und löst so alte hängende Stände.
- Der Bericht mit den offenen Befunden liegt beim Nutzer, nicht im Repository (es ist öffentlich). Weitere Korrekturen erst nach seinem Entscheid, weil sie Verhalten, Meldungen oder Texte ändern.
- Offen: Mindestversion 2024.12 ist nicht mit Tests belegt (zwei Stellen brechen dort ab: `services.py` `call.hass`, `backup.py` Benutzerdaten bis 2025.5).

## Stand (2.267.1, dunkles Band im Geräte-Fenster: Ursache behoben)

- Ursache: `.dev-tabs::after` ohne Bezugsrahmen, seit die Leiste am Handy `static` war (2.243.0); auf Android sichtbar seit 2.261.1. Jetzt `relative` und ohne Schatten bis 600 px. Einzelheiten in `docs/LEARNINGS.md`.
- Gleicher Fehler in der Chip-Leiste (`.chips .chip-pin.too-wide`, am Handy), vom Layout-Wächter gefunden und mitbehoben.
- `morph.js`: Kapsel `.seg-pill` bleibt beim Abgleich nur in `.sub-tabs`/`.mon-tabs` stehen. Simulator: `watchLayout` (`?layoutwatch=0` schaltet ab, `window.__layoutEscapes`); `lib.mjs` `decodePng` liest Bildschirmfotos; Suite `layout-e2e`.
- Offen (Nutzer entscheidet): Glas-Effekt auf Touch-Geräten wurde in 2.261.1 wegen der falschen Diagnose entfernt und könnte zurück.

## Stand (2.267.0, Bibliothek durchsuchen im Geräte-Fenster)

- Nutzer: im Geräte-Fenster die Bibliothek durchsuchen und einen Eintrag als Typ setzen. WS `device_panel/battery_library_search` (Admin; `BatteryLibrary.search`, `async_ensure_loaded` lädt einmal bei Bedarf auch mit Battery Notes, höchstens ein Versuch pro Minute). Panel: `_btLibHtml`/`_btLibResHtml`/`_btLibSearch` (Zustand `this._btLib`, 250 ms warten, überholte Antworten verwerfen, 60 s Zwischenspeicher), Auswahl = eigener Wert über `_setDeviceSettings`. Simulator: `window.__btLibEntries`, `__btLibDelay`, `__btLibCalls`.

## Stand (eigene Einträge der öffentlichen Bibliothek, ohne neue Version)

- Nutzer: eigene Batterietypen ergänzen und mit der Kopie zusammenführen. `data/battery_library_own.json` (von Hand, `devices` wie die Quelle); `battery_library_sync.py` nimmt sie als drittes Argument: gleicher Schlüssel (Hersteller, Modell, Modell-ID, Hardware-Version, Zuordnung; Gross- und Kleinschreibung egal) ersetzt, sonst ergänzt; ein ungültiger oder doppelter eigener Eintrag lässt den Lauf fehlschlagen. Der Workflow läuft auch bei einem Push auf diese Datei. Die Integration selbst ist unverändert (lädt dieselbe Datei), darum keine neue Version.
- Neuen Eintrag aufnehmen: in `battery_library_own.json` eintragen (Hersteller und Modell genau wie im Geräte-Fenster), lokal `python3 .github/scripts/battery_library_sync.py QUELLE data/battery_library.json data/battery_library_own.json` (QUELLE = frisch geladene library.json von Battery Notes), Gegenprobe mit `battery_library.match`, `tests/test_library_sync.py`.
- Eigene Einträge bisher: Shelly "BLU H&T" (CR2032), Aqara "Aqara Vibration Sensor T1" über Matter (CR2032), Dyson "LEC floor-care vacuum" nur mit Hardware "PS/50" (V16 Piston, Akku SV53; das Modell melden wohl mehrere Dyson-Sauger, darum an die Hardware gebunden).

## Stand (2.266.1, Batterietyp in der anhaltenden Benachrichtigung)

- Nutzer: anhaltende Benachrichtigung (Seitenleiste) ohne Typ. `battery.py` `_update_persistent` hängt `_type_text` an, wenn ein Typ bekannt ist, unabhängig von `battery_fields`.

## Stand (2.266.0, Batterietyp ab Werk in der Batterie-Meldung)

- Nutzer: Batterietyp gleich in die Push-Mitteilung. `DEFAULT_BATTERY_FIELDS` und `NEW_INSTALL_OPTIONS` mit `battery_type`; einmalige Umstellung über `ConfigFlow.MINOR_VERSION = 2` und `async_migrate_entry` (gespeicherte Liste bekommt `battery_type` dazu, danach nie wieder). Text `battery.py` `_type_text` ("Batterie CR2032", Akku als "Akku"), Vorschau `_btPushText`. README DE/EN mit eigener Zeile zum Batterietyp.

## Stand (2.265.0, eigene Kopie der öffentlichen Bibliothek)

- Nutzer: Bibliothek im eigenen Repository führen, täglich abgleichen, Nutzer sollen nur diesem Repository vertrauen. Workflow `.github/workflows/battery-library.yml` (täglich 02:41 UTC, `workflow_dispatch`), Prüfung `.github/scripts/battery_library_sync.py` (nur Standardbibliothek; Exit 1 = nicht übernommen), Ablage `data/battery_library.json` (ein Gerät pro Zeile) mit `data/LICENSE-battery-library` (MIT, nicht ändern). Bremse: weniger als 500 Geräte oder mehr als 20 % weniger als bisher. `battery_library.URL` zeigt auf die eigene Datei.
- Fällt die Quelle weg: Datei hier von Hand weiterführen (Prüfskript lokal: `python3 .github/scripts/battery_library_sync.py QUELLE data/battery_library.json`); die Prüfung auf scharfes S in `tests/check.sh` nimmt die fremden Dateien aus.
- Schlägt der Workflow an der Bremse an: Quelle ansehen; ist die Schrumpfung echt, die Datei einmal von Hand übernehmen (Bremse gilt gegen den bisherigen Stand).

## Stand (2.264.0, Batterietyp aus der öffentlichen Bibliothek)

- Nutzer: dritte Quelle ohne installiertes Battery Notes, mit Schalter (Standard an). `battery_library.py`: `library.json` von raw.githubusercontent.com (nicht vom Server des Autors), alle 24 h, nach Fehlern 1, 2, 4 … h (höchstens 24 h, `retry_after`), erste Prüfung 90 s nach dem Start; gespeichert in `.storage/device_panel.battery_library`; Zuordnung wie Battery Notes (`library.py` `get_device_battery_details`), `MANUAL` weg, `ignored_domains` beachtet. Option `battery_library` (BOOL_OPTIONS, Sicherung über das Schema). Feld `battery_type_lib` in `list_devices`, `battery_type_of` mit Rückfall, `get_options` liefert `battery_library` (Stand).
- Tests: Abruf über `battery_library._async_download`, in `tests/conftest.py` standardmässig ersetzt (Fixture `battery_library_offline`). Simulator: `window.__batTypeLib`, `window.__batLib`.
- Benennung (Nutzer): in der Oberfläche einheitlich "Öffentliche Bibliothek" / "Public library"; Battery Notes nur nennen, wo es nötig ist (ⓘ-Hinweis, Handbuch, CHANGELOG als Quelle; Pille "Battery Notes", wenn es installiert ist). Störung: alte Fassung gilt weiter, Hinweis `batLibStale` unter dem Schalter.
- Panel: `devBatType`/`devBatSrc`, `_btText` ("Rechargeable" → "Akku"), Schalter in `_batteryHtml` über "Meldung"; Platzhalter "z. B. CR2032".

## Stand (2.263.0, Batterietyp, Issue #10)

- Nutzer: Batterietyp aus Battery Notes oder eigenem Wert; Spalte/Kartenfeld `battype` standardmässig aus, Filter-Chip nur mit eingeschalteter Spalte (`_btActive`), Kachel in der Übersicht, Feld unter Einstellungen › Batterie, Angabe in der Batterie-Meldung (`BATTERY_FIELDS` + `battery_type`). Kein Schalter für Battery Notes: nur lesend, BN-Wert als Platzhalter (nicht als Feldwert, sonst eingefroren).
- Server: `battery_type.py` (Sensor Plattform `battery_notes`, `unique_id` endet auf `_battery_type`, am Gerät; Zustand "2× AAA"), `device_settings["battery_type"]`, Felder `battery_type_setting`/`battery_type_bn` in `list_devices`, Sicherung in `backup.py`. Simulator: `window.__devSettings.batType`, `window.__batTypeBn`.
- Kachel "Zuletzt gemeldet" kommt mit Inhalt (`_seenInnerHtml`); vorher leer gebaut und nachträglich gefüllt, auf iOS blieb eine Linie. Auf dem iPhone noch zu bestätigen.

## Stand (2.262.0, letztes Backup in der Status-App)

- Nutzer: letztes erfolgreiches Backup mit Dauer in der Status-App, Tipp zur Backup-Seite. `backup_alert.BackupAlert.last()` (letzter Lauf aus `_runs`, sonst neuerer Sensorzeitpunkt ohne Dauer), über `info()["last"]` im Status-Snapshot; `status-ui.js` `lastBackupHtml()` unter den Diensten, `[data-st-bkopen]` → `_navigate("/config/backup")`. Simulator: `window.__backupInfo.last`.

## Stand (2.261.3, morph.js für alle, Neustart-Schalter orange)

- Abgleich liegt jetzt in `panel/morph.js` (`lastHtml`, `morphInto`, `setInner`, `isMorphing`); `setHtml` im Panel nutzt ihn, Module bekommen `setInner` über ihre Helfer (bisher `updapp.js`, `status-ui.js`). Weiterhin `innerHTML` direkt: apps.js, magic-push.js, routines.js, protocol.js u. a.; bei Linien dort ebenso umstellen.
- Updates-App: Schalter `.ua-ropt.on` orange, Hinweis im Ablauf `.ua-rst.ua-after` (Abstand 12 px).

## Stand (2.261.2, Abgleich statt innerHTML)

- Nutzer (Bild 13.12.): Linie mit 2.261.1 weiter da. Ursache vermutlich das komplette Ersetzen (`setHtml` → innerHTML) gescrollter Fenster; im Reiter "Einstellungen" jede Minute ("Zuletzt gemeldet: vor …" in "Ausfall bei Stille"). `setHtml` gleicht jetzt per `morphHtml` ab (Text, Attribute, Knoten; Formularwerte wie bei innerHTML; `lastHtml` der abgeglichenen Elemente wird gelöscht; verschachtelter Aufruf über `morphing` per Mikrotask nachgeholt; Fehler → innerHTML; am Handy Picker-Fokus weg wie bisher). Andere Module (apps.js, updapp.js, magic-push.js …) setzen weiter innerHTML direkt. Nicht am iPhone geprüft. Die Unschärfe-Abschaltung aus 2.261.1 bleibt.

## Stand (2.261.1, keine Unschärfe auf Touch-Geräten)

- Nutzer (Bilder 12.12., iPhone): dunkle Querlinien durch Zeilen der Geräte-Einstellungen ("überall"), wie früher bei der Kachel "Zuletzt gemeldet". Ursache: `backdrop-filter` in scrollenden Fenstern (WebKit), 2.254.2 entfernte nur die Unschärfe des Fusses. Lösung: die beiden Material-Blöcke in `styles.js` gelten nur noch mit `(hover: hover) and (pointer: fine)`; `.dlg-addbar` auf Touch deckend. Test `savecheck-e2e` (kein Element mit Unschärfe am Handy). Nicht am iPhone geprüft; falls doch noch eine Linie: `::backdrop`-Unschärfe als nächstes.

## Stand (2.261.0, Neustart nach den Updates)

- Nutzer: Option in der Fusszeile der Updates-App, standardmässig aus, wählbar vor "Updates starten"; danach automatischer Neustart. Offizielles Release (Notes seit dem letzten offiziellen, v2.256.1).
- `update_queue.py`: `restart_after` + `_restart_ids` (Updates dieses Starts), `_check_restart` (10 s Wartezeit, `RESTART_DELAY_SECONDS`), `_restart_now` (kein Neustart bei Fehler, `homeassistant.restart` serverseitig); WS `updates_start` mit `restart_after`, `updates_list` liefert `restart_after`. Panel: `updapp.js` `restartOption`/`restartOptHtml`, Schalter nur ohne Core/OS in der Auswahl; nicht in der Sicherung (gilt je Start).

## Stand (2.260.0, Vollbild-Fenster am Handy mit Abstand oben und gerundet)

- Nutzer (Bild 10.12., iPhone): Kreuz der Vollbild-Fenster zu weit oben; Wunsch: schwarzer Streifen oben, oben gerundet. Umgesetzt: `--dp-top` = Statusleiste + 44 px (Höhe der Menüleiste), `border-radius: 22px 22px 0 0`, nur im eigenen Panel (`:host([own-head])`), Regeln am Ende von `styles.js`. Die Symbole des Geräte-Fensters liegen damit wieder genau über der Werkzeugleiste (`toolbarsep-e2e`). Magic Push/Routinen mit Tastatur: Fenster beginnt 44 px unter der sichtbaren Fläche.

## Stand (2.259.0, eigenes Panel bis an den unteren Rand)

- Nutzer: Wie Alarmageddon 2.0.0 auf ein eigenes Panel (kein Mockup, keine Hauptversion): schwarzer Kopf nur mit dem Hamburger, dunkler Streifen unten weg. Übergabe der Alarmageddon-Session (Quelltext dort: `panel.py`, `entry.js`, `frame.js`, Suite `ownpanel-e2e`). Der Menüknopf folgt Alarmageddon (nur wo Home Assistant ihn zeigen würde); "immer" des Nutzers dort so gelesen, am Computer mit sichtbarer Seitenleiste gibt es keine Leiste.
- Server: `_async_register_panel` in `__init__.py` (`handles_safe_area()`, `panel_custom` in den Abhängigkeiten, Rückfall iframe-Panel). Panel: `panel/entry.js`, `panel/frame.js`, `_syncMenu`/`_watchNotes`/`_upgradeProps` und Setter `narrow`/`panel`/`route` in `device-panel.js`, `styles.js` (`--dp-sb`/`--dp-st`, `:host([own-head])`, `.menubar`, Vollbild-Fenster unter der Statusleiste).
- Offen: auf dem iPhone und unter Android prüfen (Chromium-Tests zeigen iOS nicht); Fenster ohne Fusszeile haben unten keinen Zusatzabstand. Simulator: eigenes Panel ist Standard (`?inset=oben,unten`, `?early=1`, `?sidebar=always_hidden`, `?kiosk=1`, `?notes=1`, `?iframe=1` für den Rückfall).

## Stand (2.258.0, schneller Takt für Launcher und Neustart-Hinweis)

- Nutzer: Der Launcher soll bei offenem Panel (zum Beispiel während eines Updates) gleich zeigen, dass ein Neustart fällig ist. Befund: `list_devices` alle 10 s plus 30 s Zwischenspeicher (`restart_pending.CACHE_S`); `updapp.load` fragte alle 3 s frisch, gab den Stand aber nicht an den Launcher weiter.
- Neu: WS-Befehl `device_panel/quick_state` (`__init__.py`, Administratoren): `updates` + `restart_needed` frisch (`async_pending(cached=False)` füllt auch den Zwischenspeicher). Panel: `_quickState`/`_applyQuick`/`_quickWanted` in `device-panel.js`, Takt `QUICK_MS` 3 s nur bei offenem Launcher oder laufendem Update (`_upd.started`); `_closeUpdate` prüft gleich nach; `updapp.load` setzt `host._restartNeeded`. Simulator: `quick_state`, Zähler `window.__quickCalls`.

## Stand (2.257.0, Zusatzangaben an Launcher-Kacheln: Zahl oben rechts, Text oben links)

- Nutzer: Zahl bei "Updates" war winzig; Mockup `docs/mockups/app-zahl-v3`, gewählt "B-Raster". `_badge(a)` in `apps.js`: Text `.ap-badge` (oben links, Neustart/Offen/Fehler), Zahl `.ap-count` (runde Marke oben rechts); `.ap-ext` (Link/Blitz) ebenfalls rund oben rechts. Kachel min-height 88 px, Oberpolster 26 px; Liste: Text hinter dem Namen, Zahl rechts.
- Tests `restartdot-e2e`, `updapp-e2e` angepasst (Lage). Offen: Vorschau `.ap-prev` (88 px breit) nur per Auge geprüft.

## Stand (2.256.1, Kachel "Zuletzt gemeldet" ohne Neuaufbau des Fensters)

- Nutzer (7.12., 21:47): die dunkle Linie tritt "immer nur bei dieser neuen Karte" auf, auch mit 2.256.0 (zwei Zeilen). Befund: `_renderDevice` vergleicht das HTML des ganzen Fensters (`setHtml`); seit 2.252.0 ändert die Kachel es jede Minute ("vor 4 Min.") und bei jeder Meldung, also baute sich das Fenster laufend komplett neu auf (innerHTML, Scrollstand zurückgesetzt).
- `_deviceSectionHtml` gibt nur noch das Gerüst der Kachel (`[data-seen-v]`, Knopf ohne `data-entity`); `_paintSeen(dlg, d)` füllt Zeit, Hinweis "Ausfall wegen Stille", `data-entity`, `title` nach jedem `_renderDevice` (auch wenn sich das Fenster nicht ändert).
- Unsicher: das zweite Bild (Eve Türe, "vor 1 T.") ändert sich nicht jede Minute und zeigt die Linie trotzdem. Falls 2.256.1 sie nicht beseitigt: Test "Transparenz reduzieren" (iOS) schaltet die Glas-Unschärfe ab (`@media not (prefers-reduced-transparency: reduce)`), dann wäre `backdrop-filter` des Fensters die Ursache.

## Stand (2.256.0, Kachel "Zuletzt gemeldet" führt zur Entität)

- Bild des Nutzers (iPhone, 7.12., 19:43): die dunkle Linie läuft weiterhin durch die Kachel "Zuletzt gemeldet" (trotz 2.254.2, Fuss ohne Unschärfe). Ursache nicht gefunden (nur Chromium hier; möglich: verschachtelte `backdrop-filter` von Fenster, Kopf und Reitern in Safari).
- Ausweg auf Wunsch des Nutzers: die Kachel nennt die Entität nicht mehr (zwei statt drei Zeilen), ist ein Knopf `.tile.tile-link.seen-tile` (`data-dlg="seen-ent"`, Pfeil `.cbtn`); der Tipp setzt `_devTab = "ent"`, leert Suche und Filter, merkt `_entFlash` (`ENT_FLASH_MS` 2800) und rückt die Zeile in die Mitte; `li.entity.flash` mit `ent-flash` (zwei Pulse), bei `data-anim="off"` ruhige Fläche.
- Simulator: `last_seen_entity.entity_id` passt jetzt zur Batterie-Entität aus `detail()`. Offen: ob die Linie auf dem iPhone damit aus der Kachel ist.
- README neu, Handbuch separat (7.12., ohne neue Version, nur Doku): README ist die Visitenkarte (rund 900 Wörter): Kopf mit Nutzen-Satz, Marketplace-Knopf, grossen Knöpfen "Tour" und "Handbuch" (shields `for-the-badge`), allen Abzeichen und Buy Me a Coffee; grünes Bild `overview-ok` (Simulator `?scene=ok`, `readme-shots.mjs`), "Was du bekommst", drei Handy-Bilder, "Und wenn etwas ausfällt", Ebenen in einem Satz, Installation, Liste der Kapitel des Handbuchs. Der bisherige Inhalt steht unverändert in `docs/MANUAL.de.md` / `docs/MANUAL.md` mit Inhaltsverzeichnis und dem Kapitel "Die vier Ebenen" (Grafik) am Anfang. `tests/test_translations.py` prüft auch das Handbuch. Wünsche des Nutzers: Abzeichen, Marketplace-Knopf, Kaffee oben; Bilder in der Companion-App nicht gequetscht (siehe CLAUDE.md). Mockup: `docs/mockups/readme-v1`. Vorschau nur mit eigenem kleinem Renderer geprüft, nicht auf GitHub und nicht in der Companion-App.

## Stand (2.255.0, Komet wie in Alarmageddon)

- Wunsch des Nutzers: die Sternschnuppe am Punkt wie der Komet in Alarmageddon (`panel/styles.js` dort: `ag-wz-orbit`, `ag-wz-land`, Schweif `::before`, `ag-wz-burst`), ohne Zauberstab, an allen Knöpfen mit Punkt.
- `styles.js` Abschnitt "Sternschnuppe": der Punkt (`::after`) dreht um die Knopfmitte (`transform-origin` aus `--cs` = Knopfgrösse 42/38 px, `--cr` = Abstand je Achse) und wird um seine eigene Mitte skaliert
  (`rotate translate scale translate`, gleiche Funktionsliste in allen Schlüsselbildern). Der Schweif (`::before`) ist ein Ring, dessen Band auf der Bahn des Punktes liegt, mit `rotate(47deg)` steht sein Kopf auf dem Punkt;
  Drehung (`dp-comet`) und Punkt (`dp-land`) haben dieselben Schlüsselbilder (2 % → 15 %, `cubic-bezier(.5, 0, .3, 1)`), die Deckkraft des Schweifs eine eigene, gleichmässige Zeitleiste (`dp-comet-vis`, in `BEAT_RE`).
  Aufblitzen bei 15 % (scale 2.2, Leuchten, `brightness(1.8)`), Ring der Explosion = `outline` des Punktes mit wachsendem `outline-offset`. Takt weiter 10 s.
- Geprüft in Chromium (Desktop, Handy, hell/dunkel, rot am Zahnrad); `outline` folgt der Rundung in Safari erst ab 16.4.

## Stand (2.254.3, kein Neustart-Hinweis während eines Marketplace-Updates)

- Bild des Nutzers (23:02): oben "Neustart nötig: Alarmageddon (1.154.0 → 1.156.0)", darunter dieselbe Zeile noch "Update läuft: 50 %". Ursache: `restart_pending` vergleicht das manifest.json auf der Platte mit dem laufenden Code, der Marketplace schreibt es aber früh; der Hinweis stand also mitten im Herunterladen, und der Knopf "Neu starten" lud zum Abbruch ein. Mögliche Verbindung zur Meldung "Update fertig, nach Neustart wieder offen": ein Neustart während des Herunterladens lässt das Update unvollständig (nicht an einer echten Installation bestätigt).
- `restart_pending._installing`: hält der Marketplace (oder HACS) gerade eine Update-Entität mit `in_progress`, gibt `async_pending` nichts zurück und speichert auch nichts zwischen (nach dem Ende ist der Hinweis sofort da). Firmware-Updates anderer Quellen halten ihn nicht zurück. Test `test_no_hint_while_the_marketplace_is_still_installing`.
- Rückfrage bei laufendem Update (Wunsch des Nutzers, gleiche Version, Tag stand noch aus): `device-panel.js` `_updatesRunning()` (Update-Entitäten mit `in_progress` und die Warteschlange der App) und `_askRestart(onYes)` ersetzen die direkten `_askConfirm`-Aufrufe in `updapp.js` und `apps.js`; Texte `restartBusyTitle/Note/No/Yes`, "Warten" hat den Fokus. Suite `restartbusy-e2e`. PANEL_VERSION 576.

## Stand (2.254.2, Fuss der Fenster ohne Unschärfe)

- Bilder des Nutzers (iPhone, zwei Hue-Dimmer): dunkle Linie quer durch die erste Zeile der Kachel "Zuletzt gemeldet". Gemessen in beiden Bildern: die Linie liegt genau 42 px über der Oberkante des Fusses (`.dlg-actions`), also 3 × den Radius der Unschärfe (`backdrop-filter: blur(14px)`); WebKit zieht die Kante der Unschärfe so weit über das Element hinaus. Entscheid des Nutzers: Fuss ohne Unschärfe (statt mehr Abstand unten, der die Linie beim Scrollen nicht verhindert hätte).
- `styles.js`: Fuss der Glas-Fenster nur noch mit Verlauf (92 statt 85 % am Ende), ohne `backdrop-filter`; Kopf und Reiter behalten ihre Unschärfe. Nicht in echtem Safari geprüft (hier nur Chromium); auf dem iPhone des Nutzers zu bestätigen. Prüfung in `silent-e2e`.

## Stand (2.254.1, Korrekturen aus der Prüfung des Neustart-Hinweises)

- Befunde von `/code-review` zu 2.254.0 (Tag `v2.254.0` stand schon, daher neue Patch-Version): (1) die Pille "Neustart" an "Updates" verdrängte die Zahl der offenen Updates, auch im Tooltip: jetzt "Neustart · N" (`apps.js _badge`) und Tooltip mit beidem (`_dotWhy`); (2) `async_pending` schützt sich selbst mit `try/except` (die Geräteliste ruft es bei jedem Abruf); (3) Tooltip nennt höchstens drei Namen und "+N" (`restartNames`); (4) Importreihenfolge in `test_restart_pending.py`.
- Tests: `test_any_failure_means_nothing_pending`, `restartdot-e2e` (Tooltip "A, B, C +2", Zahl in Pille und Tooltip).

## Stand (2.254.0, Routine bearbeiten beginnt bei Schritt 1)

- Nutzerwunsch (Fotos): Beim Bearbeiten einer Routine öffnete der Assistent bei Schritt 2 "Wann"; er soll bei Schritt 1 beginnen. `routines.js` `startWizard`: `step` beim Bearbeiten = `this.steps()[0]` (bei einer Szene ohne "Was" die erste vorhandene Seite). "Speichern" (`nav-quick`) gab es auf Schritt 1 schon.
- Tests: `routine-e2e`, `routineopts-e2e`, `routinetrigger-e2e` angepasst (ein "Weiter" mehr, Prüfung Schritt 1).
- Korrektur in derselben Version (Tag v2.254.0 stand noch aus): Meldung des Nutzers "Neustart steht an, aber keine Sternschnuppe am Launcher". Ursache: `_gearRestart` (Punkt, Pille an den Einstellungen) kam nur aus der Update-Entität von HACS/Marketplace (`installed_version` neuer als der laufende Code); die Prüfung Platte gegen laufenden Code (`restart_pending.py`, 2.212.0) gab es nur in der App "Updates", und erst nach deren Öffnen. Nicht durch die letzten Schritte kaputtgegangen (Punkt-Logik seit 2.236.0 unverändert), sondern eine Lücke.
- Jetzt: `list_devices` liefert `restart_needed` (`async_pending(cached=True)`, 30 s Zwischenspeicher `CACHE_S`); Panel `_restartNeeded`, `_gearDot` (Device Panel selbst oder Entität), `apps.js` `restartOthers()`: andere Integration = rot an "Updates" (Pille "Neustart", Tooltip `appupRestartDot`), im Launcher-Knopf vor Routinen und Debug. Tests: `test_restart_pending` (Zwischenspeicher, Feld), Suite `restartdot-e2e`; Simulator `window.__restartNeeded`.

## Stand (Tests schneller, ohne neue Version: Prüfkette parallel, GitHub in vier Teilen)

- Nutzerwunsch: Wartezeit vor dem Commit senken, lokal und auf GitHub. Gemessen (4 Kerne): Python 84 s → 26 s mit `-n auto`; die Panel-Suiten sind lokal durch die Kerne begrenzt (3 → 10 Arbeiter bringt rund 10 %), der Gewinn liegt auf GitHub.
- `tests/check.sh`: statische Prüfungen, Python (`-n auto`) und Panel-Suiten nebeneinander, Protokolle in `tests/panel/output/check/`.
- `tests/panel/run.mjs`: so viele Arbeiter wie Kerne, längste Suiten zuerst (`durations.json`, neu messen mit `PANEL_DURATIONS=1`), Dauer je Suite und gesamt, `--shard=I/N`.
- `.github/workflows/tests.yml`: Python mit `-n auto` und pip-Zwischenspeicher; Panel als Matrix `Panel Teil 1..4` (`--shard`), npm-Zwischenspeicher; der Job "Panel (Playwright)" fasst die Teile unter dem alten Namen zusammen.
- Offen (Entscheid des Nutzers): lokal nur gezielte Suiten und den vollen Lauf GitHub überlassen.

## Stand (2.253.0, Durchschnitt und Spitze der Status-App korrekt, "Zuletzt gemeldet" nennt die Entität)

- Nutzerbefund (Fotos Netzwerk 24 Std. Spitze 393,9, 7 Tage 109,7 Mbit/s): "Spitze" war der höchste Punkt der Kurve, und deren Punkte mitteln je nach Zeitraum über 5 Minuten bis einen Tag. Entscheid des Nutzers: Spitze des Netzwerks = höchste Rate über 1 Minute, eigene Aufzeichnung; reicht sie nicht über den Zeitraum, "seit <Datum>".
- `system_stats.py`: `minute_rates` (Uhrminuten, `NET_PEAK_WINDOW_S` 60, zählt ab `NET_PEAK_MIN_S` 45 gemessenen Sekunden), `_net_peak` (Verlauf: genau für den Zeitraum; Statistik: aus der Aufzeichnung), `max_since` je Richtung (ab `NET_PEAK_SINCE_S` nach Beginn), Achse aus der Kurve statt aus der Spitze. `_stat_rows` liest Mittel und Maximum der Langzeitstatistik; `_points` liefert Kennzahlen (`avg` über die Zeit via `step_mean`, `max`, `peaks`); CPU/RAM zeichnen ab 30 Tagen die Maxima je Abschnitt. Der Rest seit der letzten vollen Stunde kommt aus dem Verlauf.
- `net_peak.py` `NetPeaks` (Ablage `device_panel.net_peaks`, Laufzeitdaten): je Zähler `hours` {Stundenbeginn: Mbit/s}, `since`, `done`; `async_update` liest den Verlauf ab der zuletzt angefangenen Stunde (erstes Mal und nach langer Pause `BACKFILL_S` 10 Tage), höchstens alle 60 s; `async_setup` führt stündlich nach (und 2 Minuten nach dem Start) für die gewählte Schnittstelle. Nur ganze Stunden im Zeitraum zählen.
- Panel `status-ui.js`: Ø und Spitze des Netzwerks in den Kacheln `[data-st-net-sum]` (`data-st-net-avg`, `data-st-net-peak`, `data-st-net-since`), Hinweis `data-st-net-note`; der Fuss trägt nur noch den Zeitraum. Die Kurve des Netzwerks bleibt das Mittel je Abschnitt (bewusst: für die Zeit vor der Aufzeichnung gäbe es keine Spitzenkurve).
- "Zuletzt gemeldet": `silence.last_seen` gibt die Entität mit, `devices.device_last_seen` Namen ohne Gerätenamen, Feld `last_seen_entity` {entity_id, name}; Kachel `.seen-by`.
- Tests: `tests/test_system_peaks.py` (6), `statusnet-e2e`, `silent-e2e`.

## Stand (2.252.0, "Ausfall bei Stille" auf vier Ebenen, "Zuletzt gemeldet", global 24 Std., Status-App 3 s)

- Nutzerwunsch und Issue #9 (Mockups `docs/mockups/silent-v1`): Gerät gilt als ausgefallen, wenn keine Lebenszeichen-Entität länger als X etwas gemeldet hat. Standard aus. Gespeichert in Minuten (0 = aus, 10 bis 525600; 1 Monat = 30 Tage); die Einheit (Minuten, Stunden, Tage, Monate) ist nur Anzeige.
- Backend: `silence.py` `SilenceWatch` (eigene Ablage `device_panel.silence`, Laufzeitdaten, nicht in der Sicherung): `seen` (letzte echte Meldung je Entität: `last_reported` gestiegen seit der ersten Beobachtung im Lauf), `guess` (nur "mindestens"), `marked` (still bis zur nächsten echten Meldung, überlebt Neustart), `gaps` (Stillstand von HA zählt für nicht markierte nicht). Gelesen im 30-Sekunden-Takt von `availability.evaluate` (keine Zuhörer; abweichend vom Mockup-Text, einfacher und gleich wirksam). Optionen `silent_after`, `silent_after_integrations` (`options_api.silent_for`, mehrere Labels: aus gewinnt, sonst die längere Zeit), Geräteeinstellung `silent` (None erben, 0 aus, Minuten). `devices.py`: `device_quiet`, `device_status(..., quiet)`, Felder `silent_after`, `silent_setting`, `silent_default`, `silent`, `last_seen`, `last_seen_at_least`. Meldung: `outage.py` "keine Meldung seit …".
- Panel `device-panel.js`: gemeinsame Unterzeile `_silentSubHtml(scope, minutes, where)` (Zahl + Reiterleiste der Einheit, Scopes "global", "integ:<Schlüssel>", "dev"; Zustand `this._silentUi`), `_silentInput` (Tippen: Entwurf leise nachführen, kein Neuaufbau, sonst ginge ein Klick auf die Einheit verloren), `_silentUnit`, `_silentPut`; global Schalter `data-silent-sw` in "Erkennung", Integration/Label `data-silent-mode`, Gerät `data-dlg="dev-silent"`; `_settingsErrors` lässt `silent_after: 0` zu und sperrt bei getippter ungültiger Zeit. `RESET_KINDS`, Übersichten und Zähler um "silent" ergänzt. Kachel "Zuletzt gemeldet" (`.seen-tile`), Spalte `seen` in `COLUMNS` (Standard aus, sortierbar), auf dem Handy als Angabe der Karte (`CARD_FIELDS`) und Sortierung. Assistent (`wizard.js`): Zeile auf der Label-Seite mit festen Zeiten (`LABEL_SILENT`).
- Globaler Höchstwert "Ausgefallen nach" und "Erst melden nach": 1440 statt 60 (`const.LIMITS`).
- Status-App (`status-ui.js`): Takt 3 s (`REFRESH_MS`), Live-Werte bei jedem Takt in jedem Zeitraum (`loadNow`), `LOAD_EVERY` 3 (Teile alle 9 s), `SYS_DAY_EVERY` 10 (30 s), `SYS_LONG_EVERY` 100 (5 min); erstes Laden mit den drei Punkten (`firstLoadHtml`, `.pl-ldwrap.empty`) statt "Lädt …". Die übrigen Texte "Lädt …" (Magic Push, Routinen, Protokoll, Empfängergruppen) bleiben: Listen ohne Zeitraum und ohne Grafik, die Design-Regel meint Grafiken.
- Tests: `tests/test_silence.py`, `tests/panel/suites/silent-e2e.mjs`; angepasst `statusrefresh-e2e`, `statusloader-e2e`, `notify-e2e` (1441), `test_overrides`, `test_consistency`, `test_backup`, `test_availability`, `test_update_check`.
- Offen: Ein Punkt des Nutzers war abgeschnitten ("Ebenfalls ab sam…"); nachfragen.

## Stand (2.251.0, Reiter "Schalter" einstellbar, Neuinstallation ohne tägliche Update-Suche)

- Nutzerwunsch (Fotos: Einstellungen › Panel › Updates, Einstellungen › Geräte im Panel): (1) Der Reiter "Schalter" im Geräte-Fenster ist ein- und ausschaltbar, **standardmässig aus, auch bei bestehenden Installationen** (in den Release Notes erwähnt), ein einfacher Schalter ohne Unter-Option, Lage unter "Deaktivierte Geräte anzeigen" in "Was das Panel zeigt". (2) Neuinstallationen: die tägliche Suche nach Updates aus (das war der eingekreiste Schalter; "Updates automatisch installieren" war schon standardmässig aus: `update_check.PANEL_DEFAULTS`). Zweite Lesart "nur die automatische Installation" ist durch den Stand abgedeckt, die Annahme steht in der Antwort an den Nutzer.
- Backend: Option `show_tab_switches` (`const.CONF_SHOW_TAB_SWITCHES`, `options_api.BOOL_OPTIONS` mit Standard False, `list_devices` liefert `show_tab_switches`, Sicherung im Bereich "display" über `_DISPLAY_KEYS`). `NEW_INSTALL_OPTIONS["update_check"] = False`: gilt nur beim Anlegen (config_flow), bestehende Einträge ohne Wert behalten `DEFAULT_UPDATE_CHECK = True`.
- Panel: `device-panel.js` `_showTabSwitches` (nur `=== true`), `showSwitches` im Popup (Tab nur mit Schalter und Schaltbarem; verborgener Reiter fällt auf die Übersicht), Zeile `show_tab_switches` im Abschnitt "devices". Simulator: Option und Payload `show_tab_switches`; **URL-Parameter `?tabsw=1` schaltet den Reiter im Nachbau an** (für Suiten, die den Reiter brauchen, zum Beispiel `switches-e2e`).
- Tests: `tabswitches-e2e` (neu), `test_routines` (Standard, Geräteliste, set_options), `test_init` (Neuinstallation `update_check` aus, bestehende an), `test_backup` (Rundlauf), angepasste Suiten mit `?tabsw=1`.
## Stand (2.250.1, Korrektur Issues #6 und #7: Empfang ohne Wert)

- Ursache: `devices._thread_signal` liefert für ein nicht erreichbares Matter-Gerät über Thread `{"kind": "dbm", "value": None}` (gewollt: das Gerät behält seinen Reiter "Empfang"); `summary._warning` prüfte nur, ob das Empfangs-Objekt da ist, und `signal_weak` verglich `None < Zahl`. Der Koordinator der Zusammenfassung scheiterte, alle Sensoren des Panels waren "nicht verfügbar". Alle anderen Aufrufer prüfen `value is not None` schon.
- Behoben: `signal_weak` mit `signal.get("value")` und None gleich "nicht schwach" (Pull Request #8 von `sagaciouszu`, per Squash gemergt, Commit a0aee14); in `summary.py` `_weak` und `_safe` (Fehler je Gerät gelten als "nicht mitgezählt" und stehen einmal im Log, `_LOGGED`), verwendet für "warning" (auch in `_availability`) und "signal_weak". Tests in `test_summary.py`.
- Der Stand 2.251.0 (Reiter "Schalter" einstellbar, Neuinstallation ohne tägliche Update-Suche) lag zu diesem Zeitpunkt noch ungepusht im Arbeitsverzeichnis und wird auf diesen Stand aufgesetzt.

## Stand (2.250.0, Auffrischung Status › System: Werte 5 s, Kurven 30 s / 5 min)

- Nutzerwunsch: aktuelle Werte (markiert: Festplatte 71 %, Netzwerk Eingang/Ausgang; gilt für alle vier Karten) alle 5 Sekunden in jedem Zeitraum-Reiter, Kurven mit 24 Std. alle 30 Sekunden, längere Zeiträume alle 5 Minuten. System Monitor liest seine Sensoren selbst nur alle 15 Sekunden (`DEFAULT_SCAN_INTERVAL` in `homeassistant/helpers/entity_component.py`), schneller ändert sich kein Wert.
- Backend `system_stats.py`: `live_value` (Wert und Grösse genau wie `async_metric`, ohne Verlauf), `async_now`, WS `device_panel/status_system_now`; `status_system` mit `lists` (Standard true; `false` lässt `candidates` und `interfaces` weg). `NET_CURRENT_S` 300 auf 60.
- Panel `status-ui.js`: Takt 5 s (`REFRESH_MS`); `LOAD_EVERY` 2 (Teile alle 10 s), `SYS_DAY_EVERY` 6 (24-Std.-Karten 30 s), `SYS_LONG_EVERY` 60 (alle 5 min); `refreshSystem(kinds)`, `loadNow()` und `paintNow()` ersetzen Zahl, Grösse und Netzwerkwerte an Ort und Stelle (`data-st-now`, `valHtml`, `netValsHtml`); ändert sich der Sensor einer Karte, holt sie die Kurve neu. Nur Reiter "System" holt (vorher auch "Einstellungen", alle 60 s). Simulator: `status_system_now`, `window.__now`, `lists:false`.
- Tests: `statusrefresh-e2e` mit der Uhr von Playwright (`page.clock.install()` vor `goto`, `fastForward(5000)` je Takt; läuft auch im iframe des Nachbaus); Mutation `SYS_DAY_EVERY` 12 wird erkannt. Die Suite wartet vor dem Markieren der Kurven, bis `data` und `cfg` geladen sind (deren Antwort zeichnet das Fenster einmal neu; sonst sporadisch rot). `card-e2e` war sporadisch rot wegen `/favicon.ico` (404 des Testservers, einmal je Browser): `sim/card-sim.html` hat jetzt `<link rel="icon" href="data:,">`. Python: `test_system_net.py` (`status_system_now`, `lists`).

## Stand (README neu gegliedert, ohne Versionswechsel)

- README.md/README.de.md: Installation (HACS-Knopf und drei Schritte) ganz oben, danach Bild und kurze Funktionsliste; je Abschnitt ein Bild und wenige Punkte, der Rest in `<details>`-Blöcken (Kopf als reines HTML, damit HACS ihn zeigt). Keine Bildertabellen mehr. Veraltete Bilder gelöscht (nur noch die verwendeten 20 pro Sprache), alle neu aufgenommen. Der Aufbau muss in beiden Sprachen gleich bleiben (`tests/test_translations.py`).
- Englische Bilder ohne deutsche Wörter: der Simulator übersetzt mit `?demo=en` alle Antworten (Wörterbuch `MAP` in `ha-sim.html`, nur für `readme-shots.mjs`, nicht für die Suiten). Neue erfundene deutsche Namen in `readme-shots.mjs` oder im Simulator müssen dort ins Wörterbuch, sonst stehen sie auf den englischen Bildern.
- Grafik "Ebenen" hat die Zeile "Instabil ab".

## Sicherheitsprüfung gegen eingeschleustes HTML (2.99.2)

- `cd tests/panel && PANEL_JOBS=6 node xss-run.mjs` (optional `PANEL_XSS_OUT=/tmp/x.txt` für den Kontext jeder Fundstelle): Simulator mit vergifteten Texten (`PANEL_XSS=1` setzt `window.__XSS_MODE` in `sim/ha-sim.html`; die Antworten von `callWS` bekommen an Anzeige-Schlüsseln `"'><img src=x onerror=top.__xssHit(this)>` angehängt). Die Prüfungen der Suiten schlagen dabei erwartungsgemäss fehl, gezählt werden nur Treffer (`/__xss` am Server). Nach jeder Änderung an Texten, die als HTML gebaut werden, laufen lassen; Erwartung: "Keine Treffer".
- Im normalen Lauf (auch in der CI) prüft `suites/xsstour-e2e.mjs` dasselbe als Rundgang (2.268.0): öffnet jedes Fenster mit `?xss=1`, tippt jeden Reiter, Filter und Aufklapper an und verlangt null Treffer sowie
  vergiftete Texte im Fenster. Der Rundgang hängt an keinem Text, während die übrigen Suiten vergiftet oft früh abbrechen und darum Lücken übersehen (Gegenprobe mit einer absichtlichen Lücke in der Trefferliste der
  Batterietypen). **Neue Fenster dort in `STOPS` eintragen**, Fenster ohne Texte aus dem Backend mit "(ohne Namen)" im Titel. `PANEL_XSS_LIMIT` (Sekunden je Suite, Standard 240) begrenzt `xss-run.mjs`.
- Regel: `escape()`/`esc()` ersetzt `& < > " '`; Hilfsfunktionen, die Text liefern (z. B. `sentenceOf`, `condText`, `whenText`), immer erst beim Einsetzen escapen.

## Stand (Testlauf: parallel)

- `tests/panel/run.mjs` startet die Suiten parallel (`PANEL_JOBS`, Standard: Kerne minus eins, höchstens 4; `PANEL_JOBS=1` wie früher nacheinander): voller Lauf rund 13 statt 35 Minuten. Der Server ist reiner Dateiserver, jeder Browser hält seinen Zustand. Fehlgeschlagene Suiten laufen am Ende einzeln noch einmal (`PANEL_RETRY=0` schaltet ab); bestehen sie, werden sie als "instabil" ausgewiesen, sonst gilt der Fehler. Unter Last (8 Jobs, `PANEL_RETRY=0`) waren sporadisch rot: `settingspin`, `brand`, `brandretry`, `dlgheight`, `heartbeat`, `version`, `segjump`, `signalvia`, `ai`, `levels`. Ursachen: unvollständige Stubs, sofortige `img.complete`-Prüfung, feste Wartezeiten, Messung mitten in der Animation, Tippen auf ein zwischenzeitlich neu gezeichnetes Element. Behoben je Suite (echte Funktion umhüllen, auf den Zustand warten statt festes Warten) und zentral in `tests/panel/lib.mjs`: `click`/`tap`/`scrollIntoViewIfNeeded` wiederholen bei "not attached" (Element über denselben `evaluateHandle`-Aufruf neu holen), "not stable" und "intercepts pointer events". `graphics-e2e` wartet bis zu 3 s, bis die Reiter-Kapsel steht. `tests/conftest.py`: `isolated_push_icons` legt das Symbol-Verzeichnis je Test in `tmp_path` (vorher teilten sich parallele pytest-Prozesse `.storage/device_panel_icons`, `test_push_icon` schlug sporadisch fehl). `test_new_devices::test_nothing_when_off_and_only_after_switching_on` war einmal in der CI rot (2 statt 1 Meldung), lokal in 70 Läufen nie; die Ursache ist nicht bewiesen, die Isolation oben ist die einzige gefundene Lücke. Beobachten.

## Stand (README neu, ohne Versionswechsel)

- README.md/README.de.md neu geschrieben (Überblick der Funktionen, drei Grafiken zum Meldungsprinzip, rund 44 Bilder je Sprache). Grafiken: `docs/graphics/render.mjs`
  (HTML mit Chromium zu PNG, Texte DE/EN im Skript, Ebenen Allgemein/Integration/Gerät, Ablauf vom Ausfall bis zur Meldung, Ziele je Reiter). Printscreens:
  `tests/panel/readme-shots.mjs` (Fensterbilder als Ausschnitt des Dialogs `shotDlg`, Umgebungsvariablen `SHOTS_OUT/LANGS/MOBILE/ONLY`), danach die genutzten
  Dateien auf 256 Farben bringen (PIL `quantize`) und nach `docs/screenshots/` legen. Aussagen der README nur aus Code/Konzept belegt: "Erst melden nach" gilt nur
  allgemein, Ausgefallen nach, Meldungen, Batterie, Empfang, Laden gelten auf drei Ebenen, Neue Geräte und Updates auf zwei (Integration bzw. App).

## Zweisprachigkeit DE/EN (verbindlich)

Alles, was der Nutzer sieht, gibt es auf Deutsch und Englisch. Kein Text
ist fest im Code.

| Bereich | Ort | Regel |
| --- | --- | --- |
| Panel | `panel/strings.js` | `STRINGS.de` und `STRINGS.en` mit identischen Schlüsseln; Sprache aus `hass.locale.language` (`de`/`de-*` → Deutsch, sonst Englisch) |
| HA-Oberfläche (Config-Flow, Optionen, Entitäten, Dienste, Reparaturen) | `strings.json`, `translations/en.json`, `translations/de.json` | `strings.json` identisch mit `en.json`; `de.json` mit denselben Schlüsseln |
| Serverseitige Texte (Push, Reparaturen mit Platzhaltern, Optionslisten) | Python | `hass.config.language`, `de`/`de-*` → Deutsch, sonst Englisch |
| README | `README.md` (EN), `README.de.md` (DE) | gleicher Aufbau, gegenseitig verlinkt, immer beide im selben Commit |
| CHANGELOG | `CHANGELOG.md` (EN), `CHANGELOG.de.md` (DE) | gleicher Aufbau (Keep a Changelog), gegenseitig verlinkt, immer beide im selben Commit |
| Release Notes | Text für den Nutzer | Englisch, aus `CHANGELOG.md` |
| Code-Kommentare | Python, JS | Deutsch |
| Kommunikation mit dem Nutzer | Chat | Deutsch, Schweizer Rechtschreibung (kein Eszett), Anführungszeichen "" |

Absicherung durch Tests (`tests/test_translations.py`): gleiche Schlüssel DE/EN
in `translations/` und `strings.js`, `strings.json` = `en.json`, kein Eszett,
Sprachwahl `pickLang` (`de`/`de-*` → Deutsch, sonst Englisch), gleicher
Aufbau von README und CHANGELOG in beiden Sprachen (Überschriften,
Listenpunkte, Versionen, Link-Fussnoten).
Panel-Tests prüfen die Ansichten in beiden Sprachen: Der HA-Nachbau nimmt die
Sprache aus `?lang=de|en`, die Suiten laufen je Sprache auf Desktop und Handy
und vergleichen die Texte ausgeschrieben (`tests/panel/suites/table-e2e.mjs`,
`popup-e2e.mjs`, `settings-e2e.mjs`; `version-e2e.mjs` nur Deutsch wie in
unifi_dynamic). Der Nachbau rechnet Liste, Popup und Verlauf aus einem
erfundenen Verlauf je Gerät (`HIST` in `sim/ha-sim.html`) und simuliert HACS
(Update-Entität, Schalter "Pre-release", Repository-Befehle).
Neue Suiten genauso aufbauen. Neue Texte immer in beiden Sprachen im selben
Commit.

Begriffe einheitlich halten (Beispiele):

| Deutsch | Englisch |
| --- | --- |
| ausgefallen | offline |
| Verfügbarkeit | availability |
| Unterbruch | outage |
| Softwarestand | software version |
| Einstellungen | Settings |
| Vorabversionen | pre-releases |
| Speichern / Abbrechen | Save / Cancel |

## Arbeitsweise mit dem Nutzer (Kurzfassung)

- Vor UI-Änderungen Mockups (erfundene Daten, Desktop und Handy, Varianten
  mit Empfehlung); der Nutzer entscheidet visuell.
- Bei Verhaltensänderungen nachfragen, mit Auswirkung und Empfehlung.
- Nur auf `main` pushen, andere Branches löschen. Pushen ist jederzeit
  erlaubt; der Nutzer legt Tag und Release mit Ziel `main` an. Übersprungene
  Versionen: Release Notes fassen alles seit dem letzten Release zusammen
  (`CLAUDE.md`, "Git und Releases").
- Jede funktionale Änderung: Version, `PANEL_VERSION`, CHANGELOG DE/EN,
  README DE/EN, Prüfungen, Tests; nach dem Push die Release-Angaben mit
  genauer Version ausgeben (Nutzer legt Tag und Release an).
- Veröffentlichte Tags nie ändern.
- Keine Tokens/Keys im Panel; andere Integrationen nur per Knopfdruck ändern.
