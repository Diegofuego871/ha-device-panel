# Übergabe: Stand und nächste Schritte

Einstieg für jede neue Claude-Code-Session. Zuerst diese Datei lesen, dann
`CLAUDE.md`, `docs/CONCEPT.md`, `docs/LEARNINGS.md`, `docs/DESIGN.md`.

## Stand (2.268.0, zweiter Teil des Reviews)

- Nutzer: aus dem Bericht alles umsetzen ausser SEC-B2-01 und SEC-B1-02 (verworfen, nicht wieder vorschlagen), alles in einem Paket. Gerätewechsel mit offenen Änderungen: Rückfrage statt still verwerfen.
- Backend: `renames.py` (umbenannte Entitäten), `quiet.py`/`backup_alert.py`/`magic.py` warten auf Start und Push-Ziele, `routines.py` (`_stopped`, `planned`, `adopt`), `charge.py` `_live_token_gone` (weggewischte Live-Aktivität am fehlenden Token; core#183255 ist weiterhin offen, die Lösung wirkt mit und ohne).
- Geteilte Liste: `devices.async_shared_list` (5 s, WS `list_devices` mit `shared: true`); das Panel sendet `shared` nur im Takt, nach `_fetch(true)` nicht. Das geteilte Ergebnis nie verändern.
- Ablagen: `availability_alive` (Lebenszeichen, reicht nie über das gespeicherte Protokoll hinaus: `_unsaved`), `signal_recent` (24 Std., alle 15 Min.) neben `signal` (lang, alle 6 Std.); beim Laden zusammengeführt. Steht in `signal` noch `blocks`, ist es die alte Form und gilt allein. `thin_via` ab `VIA_MAX` Wechseln.
- Panel: `_escape` gibt dem obersten Fenster sein `cancel`, `mergeIds`/`mergeFields` für Benutzerdaten, `_openWork`, `setTable`/`morphRow` (nur geänderte Zeilen), `card.js` lädt Texte und Stile erst mit einer Karte. Suiten `dataloss-e2e`, `perf-e2e`; Tests `test_lost_messages`, `test_routine_runs`, `test_performance`.
- Offen: die übrigen Befunde (überwiegend "Niedrig") liegen im Bericht beim Nutzer.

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

## Stand (2.249.0, Karte "Netzwerk" in Status › System)

- Nutzerwunsch (Mockups `docs/mockups/network-v1`, Variante A, Einheit Mbit/s, eine Karte mit zwei Linien): Netzwerkverkehr rein und raus als vierte Karte der Status-App. Quelle: die Zähler `network_in_<iface>` und `network_out_<iface>` von System Monitor (MiB, `total_increasing`, in HA schon an, mit Langzeitstatistik; im HA-Quellcode geprüft); die Raten-Sensoren `throughput_*` sind standardmässig aus und werden nicht gebraucht.
- Backend `system_stats.py`: `net_interfaces`, `net_choice` (eigene Wahl, sonst der meiste Verkehr ohne `lo`/docker/veth/`br_`/hassio/virbr), `net_disabled`, `net_list`, `counter_intervals` (Rückgang und Lücke über `NET_MAX_GAP_S` zählen nicht), `rate_points` (Bits geteilt durch gemessene Sekunden je Abschnitt), `_net_statistics` (Statistik-Typ `change`, ab 30 Tagen), `async_net`; `async_system` kennt `net` in `ranges`/`kinds` (`ALL_KINDS`) und liefert `interfaces`; `status_system_enable` nimmt `net`. Option `status_net_interface` (`options_api._iface_option`, Muster `^[a-z0-9_]{1,40}$`, leer = automatisch); die Sicherung nahm sie ohne Änderung auf (Bereich über das Präfix). Falle beim Entwickeln: der Verlauf liefert den Stand zu Beginn mit dem Zeitpunkt des Beginns (nicht dem der Messung); ohne `_measured` wäre der erste Abstand der Verkehr vieler Stunden auf wenige Sekunden gerechnet (aktueller Wert 1130 Mbit/s im ersten Test).
- Panel `status-ui.js`: `netHtml`, `netPlotHtml`, `rate`, `bytes`, `pickInterfaces`; vierte Zeile "Netzwerk" in "Quelle der Werte" (`SYS_OPTION.net`); Hinweise: System Monitor fehlt (`stSysNetNoInteg` + Knopf), Zähler aus (`stSysOff` + Knopf), Schnittstelle fehlt (`stSysNetMissing`), nichts gefunden (`stSysNetNone`). Stile `.nw-*` in `styles.js`. Simulator: `net` in `status_system`, `interfaces`, Option `status_net_interface`.
- Tests: `tests/test_system_net.py` (7), `tests/panel/suites/statusnet-e2e.mjs`; angepasst `statussystem-e2e`, `statustabs-e2e`, `statusloader-e2e` (vier Karten), `test_system_stats.py`, `test_update_check.py`.
- Neu eingerichtete Testumgebung nach Zurücksetzen von `/tmp`: `uv venv --python 3.13 /tmp/hav && uv pip install --python /tmp/hav/bin/python pytest-homeassistant-custom-component==0.13.316 pyflakes`, `cd tests/panel && npm ci`; `CHROMIUM_PATH=/opt/pw-browsers/chromium-1243/chrome-linux64/chrome`. Pytest nicht mit `-p no:logging` starten (Fixture `caplog` fehlt dann).

## Stand (2.248.2, Mitglieder-Auswahl ohne Kennung)

- Nutzerwunsch: im Formular der Empfängergruppe zeigt die Auswahl der Mitglieder nur den Namen (`memberLabel`), die Kennung steht im Tooltip. Lehre: Tag-Stand (`list_tags`) unmittelbar vor dem Push **auswerten**, nicht nur abfragen: v2.248.1 existierte schon, der Push mit gleicher Nummer war falsch und wurde mit 2.248.2 korrigiert (der Tag wurde nie verschoben). Ausserdem: den Monitor auf die Schlusszeile des Panel-Laufs warten lassen ("Alle ... Suiten bestanden" oder "Suite(n) fehlgeschlagen"), nicht auf das erste "SOME FAILED" (das erscheint je Suite).

## Stand (2.248.1, Filterleiste der Empfängergruppen gleitet)

- Auswahl der Push-Ziele (Wunsch des Nutzers): überall ohne "notify." und in Blöcken (Gruppen: eigene zuerst, dann von Home Assistant; Dienste; Entitäten). Gemeinsam in `panel/targets.js` (`targetRows`, `optionsHtml`; über `deps` an `StatusUi` und `WizardUi` gegeben, weil die Module mit `?v=` geladen werden und keine eigenen Importe haben); Backend: `options_api.notify_targets` kennzeichnet Gruppen mit `"group": "own"|"ha"` (`recipient_groups.group_services`). Magic Push hat eine eigene Liste (`targetListHtml`, Blöcke schon vorher). Die Liste der Ziele in den offenen Einstellungen wird nach dem Anlegen oder Entfernen einer Gruppe neu geholt (`_refreshSettingsTargets`). `manifest.json`: `notify` in `after_dependencies`.
- Fehler (Nutzer, iPhone): die Kapsel der Filterleiste sprang. Ursache: `host._initSeg(dlg)` bei jedem Zeichnen; `initSeg` (seg.js) setzt `this._segLast` zurück und legt neue Beobachter an, die gemerkte Lage aller Kapseln ging verloren. Regel: `_initSeg` nur einmal für die Wurzel (im Aufbau des Panels), neue Leisten bekommen nur die Klassen `.sub-tabs`/`.sub-tab` und einen Schlüssel (`data-dlg`). Test in `recipients-e2e` (Klasse `go` an `.seg-pill`).

## Stand (2.248.0, Empfängergruppen)

- Nutzerwunsch (2026-11-29): wie Alarmageddon (1.100.0) eigene Benachrichtigungsgruppen. Entscheide des Nutzers: Kapitel ganz oben im Reiter "Allgemein" von "Überwachung und Meldungen" (nicht eigener Abschnitt), Bearbeiten in einem Schritt, im Assistenten (Schritt "Meldungen", ganz oben) dasselbe Fenster. Name "Empfängergruppen" (von Alarmageddon übernommen). Mockups: `docs/mockups/recipient-groups-v1`.
- Backend: `recipient_groups.py` (Gruppen als Dienst `notify.<name>`, Sicherheitsregeln siehe Kopf der Datei; `RecipientGroups`, `valid_groups`, `ha_groups`), `recipient_groups_ws.py` (`recipient_groups`, `_add`, `_update`, `_remove`; feste Fehlercodes `name_required`, `name_taken`, `too_many`, `invalid_member`, `group_member`, `unknown_member`, `not_found`), Ablage `device_panel.recipient_groups`, Sicherung im Bereich "monitor" (`recipient_groups`, `_recipient_groups_part`). Start in `async_setup_entry`, Abmelden beim Entladen (nur eigene Dienste).
- Panel: `recipients.js` (`RecipientGroupsUi`: Kapitel `chapterHtml`, Liste, Formular), eingebunden in `device-panel.js` (`_rg`, Dialoge `rg-dlg`, `rg-form-dlg`, Kapitel vor "Ziel der Meldungen", `data-set="rg-add|rg-open"`), `wizard.js` (Zeile `.wz-rg`, `refreshTargets()`), Strings `rg*`, `wzGroups*`, Stile `.rg-*`. Simulator: `window.__rg`, `__rgCalls`; Suite `recipients-e2e.mjs`, Python `tests/test_recipient_groups.py`.
- Offen: Der Code der Schwester-Integration lag beim Bau noch nicht in main (nur die Mockups); der Serverteil ist nach deren Nachricht gebaut. Gleiche Gruppennamen in beiden Integrationen: die erste gewinnt (`name_taken`). Änderungen später in beiden Repos nachführen.

## Stand (2.247.3, Herz oben links)

- Nutzermeldung (iPad quer): das Herz (2.245.0, absolut oben rechts) lag hinter dem Titel "Verfügbarkeit", weil die Textspalte der Kachel bei 260 px Kachelbreite nur ~100 px misst. Jetzt oben links über dem Ring (`.hc-heart` in `styles.js`), auf dem Handy (≤ 600 px, Titel über dem Ring) oben rechts mit `.hc-heart ~ .rtxt .k { padding-right }`. Ein Ansatz mit dem Herz in der Kopfzeile (Flex, Umbruch) und einer Reserve per `padding-right` reichten nicht (Wort + Herz passen nicht in 100 px). `healthheart-e2e` misst gegen alle Textzeilen (Range), Ring, Zahl, Zeilen bei Kachelbreiten 260–400 (`.hero` Spalten per Stil gesetzt).

## Stand (2.247.2, Prüfung der Zeitumstellung)

- Nutzerfrage (2026-11-28): Zeitumstellung bei Routinen und Magic Push. Ergebnis: Laufzeitdaten (`due`, `revert_due`, `since`, Erinnerungen) sind absolute Sekunden, die Timer laufen in UTC, Nachholen (`late`) und Zurückschalten nach Dauer sind damit unabhängig von der Umstellung. Wanduhr nur in `occurrence_after`/`_local` (Routinen, seit 2.204.1 mit Zeitstempelvergleich) und `next_send`/`time_met` (Magic Push): nicht existierende Zeit rutscht eine Stunde weiter, die doppelte Stunde läuft nie zweimal. Behoben: `next_runs` (Countdown-Vorschau) addierte zur Wanduhr, jetzt absolut. Tests in `test_routines_dst.py`.
- Bekannt, bewusst nicht geändert: Magic-Push-Zeitfenster mit Grenze in der doppelten Stunde (Herbst) werden im zweiten Durchgang nach Wanduhr als offen gewertet, die Grenzen-Timer (`_arm_clock`, `next_send`) überspringen aber den zweiten Durchgang; ohne Gerätereignis bleibt der Zustand bis zur nächsten Grenze. Höchstens eine Stunde im Jahr. `in_window` der Routinen ist ebenfalls Wanduhr (Bedingungsfenster).

## Stand (2.247.1, Unter-Schalter in den Einstellungen)

- Nutzerwunsch (2026-11-24): der zweite Schalter je Reiter als Unter-Schalter. `subRow(key, parent, label, short)` in `_settingsSections` (`device-panel.js`): Klasse `.opt.sub` (eingerückt, Führungslinie, `styles.js`), `.locked` und deaktiviert, solange der Haupt-Schalter (`show_tab_routines`/`show_tab_magic`) aus ist; dessen Änderung zeichnet die Einstellungen neu. Suite `tabsetting-e2e` prüft es.

## Stand (2.247.0, zweiter Schalter "nur bei Geräten, die vorkommen")

- Nutzerwunsch (2026-11-24): je Reiter ("Routinen", "Magic Push") ein zweiter Schalter `tab_routines_only_used` / `tab_magic_only_used` (Standard an) unter dem Reiter-Schalter; `show_tab_magic` wieder Standard an; die Umstellung aus 2.246.0 (`_migrate_tab_magic`, `tab_magic_decided`) entfernt, nichts wird migriert. Nur global (wie die Reiter-Schalter, vom Nutzer bestätigt).
- Backend: `list_devices` liefert `magic_devices` (`MagicPush.device_ids`), `tab_routines_only_used`, `tab_magic_only_used`; Sicherung (`_ROUTINE_KEYS`, `_MAGIC_KEYS`). Panel: `_magicDevices`, `_tabRoutinesOnlyUsed`, `_tabMagicOnlyUsed` in `device-panel.js`, zwei Zeilen in `_settingsSections`. Simulator: `magic_devices` wie `routine_devices` (alle Geräte, ausser `window.__strictRoutineTab`). Magic Push legt man auch zentral an (`startNewFromAll`), darum ist der ausgeblendete Reiter keine Sackgasse.

## Stand (2.246.0, Reiter "Magic Push" standardmässig aus; ab 2.247.0 überholt)

- Nutzerwunsch (2026-11-24): `show_tab_magic` Standard aus (`BOOL_OPTIONS`). Bestehende Installationen einmalig (`_migrate_tab_magic` in `__init__.py`, Merkzettel `tab_magic_decided` in den Optionen): mindestens eine Meldung im Speicher von Magic Push und Wert nicht "aus" → an, sonst aus. Test `tests/test_tab_magic.py`. Der Simulator bleibt bei "an" (die Suiten brauchen den Reiter). Panel unverändert (PANEL_VERSION 560).
- Frage des Nutzers: "Verpasste nachholen" für Magic Push? Nein: Magic Push prüft beim Start (`_resync`) den aktuellen Zustand und holt damit immer nach; offen ist nur, ob eine feste Sendezeit oder ein Zeitfenster während des Ausfalls nachgeholt wird (nicht geprüft).

## Stand (2.245.0, Herz für HealthCheck in der Kachel "Verfügbarkeit")

- Nutzerwunsch (2026-11-24): Herz mit Puls oben rechts in der Kachel "Verfügbarkeit", nur mit HealthCheck-Dienst; grün = alle in Ordnung, rot + pulsierend sonst. Tipp: ein Dienst und alles gut, oder genau einer ausgefallen → dessen Protokoll; sonst die Liste.
- Backend: `HealthCheck.states()` (alle Dienste mit `failing`), `list_devices` → `health_services`. Panel: `_healthHeartHtml`, `_openHealthHeart`, Klick `[data-hc-heart]`, CSS `.hc-heart` (Pulsieren aus bei `data-anim=off` und reduzierter Bewegung). Suite `healthheart-e2e.mjs`; Lage-Prüfung misst die Textbreite von `.k` per Range (der Block reicht sonst bis zum Kachelrand).

## Stand (2.244.0, Geräte-Reiter schaltbar, Abschnitt "Magic Push")

- Nutzerwunsch (2026-11-24): Reiter "Routinen" und "Magic Push" im Geräte-Fenster global schaltbar; "Routinen" nur bei Geräten mit Routinen (Routinen richtet man zentral ein); neuer Abschnitt "Magic Push" in den Einstellungen mit dem Schalter und einem Standard-Empfänger (erbt das globale Ziel, überschreibbar). Nur global (bewusst keine vier Ebenen, vom Nutzer bestätigt).
- Backend: Optionen `show_tab_routines`, `show_tab_magic`, `notify_service_magic` (`NOTIFY_TOPICS["magic"]`, `notify_target(opts, "magic")`), Sicherung (`_MAGIC_KEYS`, Bereich "magic" trägt jetzt Optionen), `list_devices` liefert `routine_devices` (`RoutineManager.device_ids`, auch pausierte), `show_tab_*`; `magic_get` liefert `new_target`.
- Panel: Schalter und Abschnitt in `device-panel.js` (`_settingsSections`, `fields.magic`), Reiter-Logik (`_routineDevices`, `_showTabMagic`), Sprung in einen ausgeblendeten Reiter landet auf "ov"; `magic-push.js` `newDraft().target = data.new_target`. Eine in der UI gespeicherte Routine trägt das Gerät sofort in `_routineDevices` ein.
- Simulator: zeigt Routinen bei allen Geräten, ausser `window.__strictRoutineTab = true`; Suite `tabsetting-e2e.mjs`.

## Stand (2.242.0, Fensterbreite und Symbole in Reitern)

- Nutzerwunsch (2026-11-24): Fenster über dem Geräte-Popup (stat-dlg, dazu pulse-dlg) auf dem Desktop gleich breit wie dieses (880 px, `styles.js` Zeile um 551); Symbole (Emoji per `::before`, wie `.dev-tabs`) vor den Reitern von "Überwachung und Meldungen", der Geräte-Einstellungen und der Integrationen (`.mon-tab[data-key]`, `.lvl-tabs .sub-tab[data-stab|data-key]`); auf dem Handy über dem Text. prompt-dlg, notes-dlg und area-sheet bleiben schmal.

## Stand (2.241.0, HealthCheck in der Übersicht)

- Nutzerwunsch (2026-11-23, Mockup `docs/mockups/hc-overview-v2`, Variante B mit C): ein gescheiterter Dienst erscheint als rote Zeile unter dem Ausfall-Puls, im Fenster "Unterbrüche in 24 Std." steht unter den Geräten der Abschnitt "Dienste"; läuft alles, kommt nichts dazu (kein Platz auf dem Handy). Die Summe der Geräte zählt keine Dienste.
- Backend: `HealthLog.fails(hid)` (gescheiterte Lebenszeichen der letzten 24 Std., ohne Testknöpfe), `HealthCheck.overview()` (Dienste jetzt gescheitert oder mit Fehlern in 24 Std.), `list_devices` liefert `health` (nur Administratoren, der WS ist admin-only). Tests `test_healthcheck_log.py`.
- Panel: `device-panel.js` `_health`, `_healthWarnHtml`, `_healthRowsHtml`, Tipp `data-pulse-svc` öffnet `_hl.open(id)`; Stile `.pwarn`, `.av.svc`; Suite `pulsehc-e2e.mjs`. Die Ausfall-Puls-Kachel bleibt auf Geräte beschränkt.
- 2.240.1 (Logos auf Weiss in der Updates-App) ist nicht veröffentlicht und in 2.241.0 enthalten.

## Stand (2.240.0, HealthCheck: Ampel in der Zusammenfassung)

- Nutzerwunsch (2026-11-22, nach dem Vorbild Alarmageddon): Zusammenfassung der Dienste in den Einstellungen mit Kachel, grünem Punkt und positivem Satz "Alles in Ordnung"; bei Fehler roter Punkt und die Meldung gleich dort. Das ersetzt die frühere Vorgabe "Kapitel ohne Symbol und Kachel" (der Strich unten und die zwei Knöpfe bleiben).
- Panel: `healthcheck.js` `summaryHtml` (`.hc-sum-head`, `.hc-tile`, `.hc-sum-st` mit `.hc-sdot`, Ton `ok`/`bad`/`none`); Texte `hcAllOk`, `hcFailedOne(name, grund)`, `hcFailed(n, namen)`; Test in `hc-e2e.mjs`.

## Stand (2.239.0, Routinen: Buttons)

- Nutzerwunsch (2026-11-22): Routinen sollen einen Button einmalig drücken können, ohne Rücksetzaktion; Einordnung bei ihrem Gerät (nicht in einer Sammelstelle), nur Buttons (keine Skripte), planbar wie jede Routine.
- Backend: `SERVICES["button"|"input_button"] = {"press": …}`, Aktion `press` in `ACTIONS`, `RESULT` "pressed", `_run_key` für den Protokolltext; Texte `routine_text_pressed`/`routine_res_pressed` (`push.py`), `routine_run_press(_manual)` (`activity.py`). Kein Zurückschalten, weil `can_back("press")` falsch ist (wie bei der Szene); Tests in `test_routines.py` (`test_button_*`, nicht lokal gelaufen: HA-Umgebung fehlte in der Session).
- Panel: `rtAct_press`, `rtVerb_press`, `rtButtonNoBack`, Emoji 👆 in `routineEmoji` (nicht in `DOMAIN_EMOJI`, sonst erschienen Buttons im Reiter "Schalter" des Popups), Zustandswort leer; Suite `routinebutton-e2e.mjs`.

## Stand (2.238.0, HealthCheck: Link zum Dashboard)

- Nutzerwunsch (2026-11-22, nach dem Vorbild in Alarmageddon): je Dienst ein freiwilliger Link zum externen Dashboard; erkannte Dienste bekommen die Startseite vorgeschlagen (`KNOWN[].dash` in `healthcheck.js`, `suggestDash`), sonst leer; im Reiter "Dienst" des Protokolls als Link mit Kopierknopf.
- Backend: Feld `dashboard` im Dienst (`healthcheck.valid_items`: nur http/https, sonst leer), WS `healthcheck_save` mit `dashboard` (leer erlaubt, ungültig: `invalid_dashboard`), Sicherung über `valid_healthcheck_items`; Tests `test_healthcheck.py`.
- Panel: Kapitel "Dashboard" im Formular (zwischen Fehlerfällen und Abstand), Vorschlag/"Übernehmen" wie beim Fehler-Zusatz (`dashTouched`); Zeile in `healthlog.js` `_serviceHtml` (Link nur bei gültiger URL).
- Ausserdem in 2.237.5 (nicht veröffentlicht, in 2.238.0 enthalten): Protokoll oben wie Alarmageddon, 7 Tage als Stundenraster (Mockup `docs/mockups/hl-week-v1`, Vorschlag A).

## Stand (2.237.0, HealthCheck: ein Fehler-Zusatz, Kästchen für die Fälle)

- Nutzerwunsch (2026-11-21): nur ein URL-Zusatz für einen generischen Fehler, darunter Kästchen für die Fälle: Gerät ausgefallen, Backup fehlgeschlagen, hohe Auslastung (CPU, RAM, Festplatte), Systemstillstand; ausgegraut, wenn die Meldung aus ist oder kein Grenzwert besteht. Ersetzt das Fall-Zeilen-Modell von 2.236.0 (2.236.1 ohne Tag, nun "Nicht veröffentlicht; enthalten in 2.237.0").
- Modell: Dienst `{id,name,url,interval,fail_suffix,cases:[Arten]}`, `HEALTHCHECK_CASES = (offline, backup, cpu, ram, disk, stall)`; `case_available` (offline: `notify_outage`; backup: `status_backup_alert`; stall: `status_notify`; cpu/ram/disk: `status_*_alert` und Sensorwert), `case_active` (`outage.offline`, `BackupAlert.failing`, `StatusWatch.stalled`, `StatusWatch.overloaded(kind)`); `active_case` nur mit Zusatz, erster angekreuzter verfügbarer zutreffender Fall. Migration `_migrate` (erster Zusatz alter Zeilen wird `fail_suffix`, "battery" entfällt). Listenantwort enthält `available`. Testknöpfe `ok`/`error`.
- Annahmen: "Systemstillstand" = gestoppter Teil des Panels (`StatusWatch._alerted`); angekreuzt, aber ausgegraut wirkt nicht; Batterie entfällt.
- Tests: `test_healthcheck*.py`, Suiten `hc-e2e`, `hclog-e2e`.

## Stand (2.236.0, HealthCheck-Dienste)

- Wunsch des Nutzers (2026-11-21): die externen HealthCheck-Dienste von Alarmageddon (Lebenszeichen an Healthchecks.io, Cronitor, Better Stack, Uptime Kuma) "1:1" im Stil des Device Panels; statt "Fehler" und "Alarm" gibt es **Fälle**. Entscheide des Nutzers: kein Standard-Fehler; Arten `offline` (`outage.offline` nicht leer), `battery` (`battery.low` nicht leer), `backup` (`BackupAlert.failing`, neu); mehrere zutreffende Fälle: die oberste Zeile gilt (ein Aufruf je Takt); alles in einer Version.
- Backend: `healthcheck.py` (Dienste in `device_panel.healthcheck`, Takt `HEALTHCHECK_TICK`, `active_case`, `case_url`, Mindestabstand nur beim Ende eines Falls, Aufruf als Hintergrundaufgabe mit Zeitgrenze, nie die URL im Log), `healthcheck_log.py` (Port des Protokolls von Alarmageddon; `sent` = "ok" oder die Art des Falls, Auslöser `case`), `healthcheck_ws.py` (nur Administratoren: `healthcheck_list/_save/_delete/_ping/_history`), Sicherung im Bereich "monitor" (`backup._healthchecks_part`, mit URL, Vorschau ohne URL). `test_backup.test_every_store_is_classified`: `healthcheck` gesichert, `healthcheck_log` Laufzeit.
- Panel: `healthcheck.js` (Kapitel in `_monOverviewHtml` zwischen Ruhezeit und Systemmeldungen, Liste, Formular mit Fällen, Erkennung `KNOWN`), `healthlog.js` (Protokollfenster; die Grafiken sind ein Port von Alarmageddon `healthlog.js`), Strings `hc*`/`hl*`, Stile `.hc-*`/`.hl-*`, Symbol `MDI.heartPulse`. Reiterleisten tragen `data-set` an den Knöpfen (sonst teilen sich Leisten die Lage der Kapsel).
- Bewusst nicht gebaut (nicht gewünscht): Meldung "Dienst antwortet nicht" (`healthcheck_fails`), Statusentität und Statuskarte, Anzeige in der Status-App. Naheliegende nächste Schritte.
- Abweichung vom Vorbild: die Liste ist auf dem Desktop keine Tabelle mit Spaltenköpfen, sondern Karten mit Sortierung per Auswahl (eine Darstellung für Desktop und Handy).
- Annahmen/Risiko: die URL steht ganz im Panel und in der Sicherung (Entscheid des Nutzers bei Alarmageddon, hier auf ausdrücklichen Wunsch "1:1" übernommen); das widerspricht der Regel "Sicherheitsrelevantes nie im Panel anzeigen" und dem README-Satz "no credentials in the file" für diesen Teil: im README und in den Texten steht es. Nicht an einem echten Dienst geprüft; Tests mit erfundenen Adressen.

## Stand (2.235.1, automatisches Update installiert Vorabversionen)

- Nutzer: "Updates automatisch installieren" tat nichts, die neue Version wurde nur angezeigt. Ursache: `update_check.async_refresh_issue` startete `async_auto_install` nur, wenn das stabile Release (`releases/latest`) neuer war als die installierte Version; wer mit Vorabversionen testet, hat ein neueres Panel als das stabile Release. Neu: bei `auto_update` und `prerelease` zählt auch `async_latest_prerelease`; die Meldung unter "Reparaturen" bleibt stabil-only. Tests `test_auto_update_installs_a_prerelease_when_offered` (schlug vorher fehl) und `..._ignores_a_prerelease_without_the_wish`.
- Offen/Annahme: das Marketplace-Gerät muss die Vorabversion selbst anbieten (Schalter "Pre-release"); sonst steht im Debug-Protokoll "Der Marketplace kennt noch keine neuere Version". Nicht an einer echten Installation geprüft; falls es trotzdem nicht installiert, Protokoll (Kategorie Updates) ansehen.

## Stand (2.235.0, Verbindungsart USB, Thread-Adresse unbekannter Router)

- Neue Verbindungsart `usb` (`const.CONNECTION_TYPES` vor `unknown`, `devices.CONN_USB`, `_DOMAIN_CONN`: `homeassistant_connect_zbt2`, `homeassistant_sky_connect`; Panel `CONN.usb` mit eigenem Symbol, `CHIP_DEFAULT`, Text `connUsb`, Übersetzungen der Auswahl; Simulator-Listen; Suiten `chips`, `conn`, `chiporder` an die neue Liste angepasst). Weitere Domains (andere Sticks) bei Bedarf in `_DOMAIN_CONN` ergänzen.
- Nutzer: der Router "…4EDF" bei Thread-Geräten blieb unbekannt; er vermutete die HA-Thread-Antenne (ZBT-2). Die wird als Border Router über die Zeroconf-Liste der Thread-Integration aufgelöst (bei anderen Geräten steht "homeassistant OpenThread Border Router"), "…4EDF" ist also ein anderer Router. Neu: Zeilen der Nachbartabelle tragen `addr` (volle EUI-64), Geräteliste `via_addr` und `thread_neighbor.addr` nur bei unbekanntem Namen; die Kachel zeigt sie darunter (`thAddr`).
- Offen: welches Gerät "…4EDF" ist; Vergleich mit der Thread-Seite von HA (erweiterte Adresse) oder dem Diagnose-Download des Geräts (Attribute 0/53/63, 0/51/0). Weitere mögliche Zuordnung über `rloc16` (Tag 2 der Nachbartabelle, `0/53/64` der Geräte) ist nicht gebaut.

## Stand (2.234.0, Liste: Nachbar bei Thread-Routern, Spalte "Verbunden über")

- Spalte `via` (`colVia`) heisst jetzt "Verbunden über"/"Connected via" (vorher "Hub / Bridge"); Wert, Sortierung, Suche und die Zeile unter der Verbindungsart ("Nachbar X"/"neighbour X", `thNeighborOf`) fallen für Thread-Router auf `d.thread_neighbor.name` zurück. Karten am Handy zeigen wie bisher kein "über …". `thread-e2e` (122). Der Typ "Hub / Bridge" (`typeHub`) bleibt.

## Stand (2.233.0, Thread-Router: Kachel "Stärkster Nachbar")

- Nutzer: Bei Thread-Routern fehlte "Verbunden über" (absichtlich: ein Router hat keinen Elternteil). Neu `devices.thread_neighbor` (stärkster Nachbar, der ein Router ist, nicht angehängt; `{name, id}`), Geräteliste `thread_neighbor` (nur Quelle `thread`, nur Modus `neighbors`); Panel: Hilfsfunktion `linkTile` in `_connSectionHtml` (gleiche Kachel für "Verbunden über" und "Stärkster Nachbar", Link wenn das Panel das Gerät zeigt), Text `thStrongest`. Tests: `test_signal_thread`, `thread-e2e` (116).
- 2.232.1 hatte noch keinen Tag und wird übersprungen (CHANGELOG: "Nicht veröffentlicht; enthalten in 2.233.0", keine Fussnote).

## Stand (2.232.1, Bluetooth-Link auch bei Shelly)

- Am echten System (Nutzer, 2.232.0) war der Empfänger "Storen Schlafzimmer" (Shelly) ohne Link: die Quelle eines Shelly-Scanners ist seine Bluetooth-Adresse (`bluetooth_mac_from_primary_mac`), nicht seine MAC. `_ble_scanner_device` liest jetzt zuerst den Eintrag der Bluetooth-Integration (`async_entries("bluetooth")`, `unique_id` = Quelle, `data["source_device_id"]`, von `async_register_hass_scanner` angelegt), danach wie bisher die Verbindungen. Test `test_remote_receiver_found_through_the_entry_of_the_bluetooth_integration`.
- Offen: Der Link braucht, dass das Panel das Gerät zeigt (nicht ausgeblendet, nicht ausgeschlossen).

## Stand (2.232.0, Bluetooth: Name und Link des Empfängers)

- `devices._ble_scanner_device(hass, source)`: Quelle des Empfängers -> (Name, Kennung) des HA-Geräts über `async_get_device` mit den Verbindungen `mac` (ESPHome-Proxy: Quelle = MAC), `bluetooth` (Adapter des Servers, Quelle = Adresse, gross und wie gemeldet); sonst der Name des Empfängers. Angewendet in `_ble_seen` und im Rückfall von `_ble_best`, damit Kachel, Weg (`note_via`), Liste und Wechsel denselben Namen tragen (ein umbenannter Empfänger ändert nur den Namen, siehe `via_names`). `ble_receiver_device_id`; Geräteliste `via_id` auch für Quelle `ble`. Panel unverändert (die Kachel aus 2.231.0 ist generisch).
- Tests: `tests/test_ble_receiver_device.py` (2), `thread-e2e` (108, mit Bluetooth-Link). Shelly-Empfänger: Zuordnung über Verbindung ungeprüft (wahrscheinlich Name wie bisher).
- 2.231.0 hatte noch keinen Tag und wird übersprungen (CHANGELOG: "Nicht veröffentlicht; enthalten in 2.232.0", keine Fussnote).

## Stand (2.231.0, "Verbunden über" verlinkt den Router)

- Backend: `_thread_device_names` liefert je Adresse (Name, Geräte-Kennung), `_thread_names` Border Router mit Kennung None; `thread_info`-Zeilen haben `device_id`; `thread_parent_id`; Geräteliste: `via_id` (nur Quelle `thread`).
- Panel: Kachel "Verbunden über" in `_connSectionHtml` ist ein `<button class="tile tile-link" data-dlg="open-via" data-id>` mit `.cbtn`, wenn `d.via_id` ein Gerät in `this._devices` ist; Handler `open-via` über `_requestCloseDevice` + `_openDevice`; CSS `button.tile.tile-link`. Zeilen im Fenster "Empfang" sind (noch) keine Links (Nutzer hat nur die Kachel gewünscht).
- Tests: `thread-e2e` (100, mit Tipp auf den Link), `test_signal_thread` (11).

## Stand (2.230.1, Namen von Thread-Routern)

- Am echten Gerät (Nutzer, 2.230.0) kamen Rolle, "Verbunden über" und der Wert an, der Router hiess aber "Router …E46F". Neu `devices._thread_addresses`: neben `0/53/63` auch die Hardware-Adresse der Thread-Schnittstelle in `0/51/0` (Eintrag mit Art Tag 7 = 4, Adresse Tag 4, Base64, 8 Bytes, Big-Endian wie die Adresse der Nachbartabelle). Test `test_router_name_from_the_hardware_address_of_its_thread_interface`.
- Ungeprüft: dass die Hardware-Adresse der Schnittstelle die Adresse der Nachbartabelle ist (bei OpenThread mit zufälliger Adresse könnten sie abweichen). Fehlt der Name weiter, die Adressen des Routers und der Nachbartabelle (Diagnose-Download des Matter-Geräts) vergleichen.

## Stand (2.230.0, Thread: Rolle, Verbunden über, Nachbarn)

- Backend `devices.py`: `thread_info(hass, device)` (Rolle aus `0/53/1`: 2 sleepy, 3 end, 4 reed, 5 router, 6 leader; Bridge aus `node.is_bridge_device`; Zeilen aus der Nachbartabelle mit Art (`child`, `rxOnWhenIdle`, `fullThreadDevice`), RSSI (mittlerer vor letztem), LQI 0 bis 3, Alter, `used` = stärkster; Modus `parent` bei Endgeräten, sonst `neighbors`), `thread_listeners`, `thread_parent` (Schlüssel = Adresse hex, Name), `_thread_role_of` (Feld `thread_role` in der Geräteliste, "bridge" gewinnt). Namen: `_thread_names` = Border Router aus dem Zeroconf-Zwischenspeicher (`thread.discovery.async_read_zeroconf_cache`, im Hintergrund alle 5 Min., Adresse `xa` = Adresse des Nachbarn: ungeprüft) und Matter-Geräte mit eigener Adresse `0/53/63` (alle 60 s neu); unbekannt = "Router …A1B2"/"Thread …A1B2". `DATA_THREAD_NAMES`. `signal_source`: Quelle `thread`, `via` = Elternteil (Endgerät). `manifest.after_dependencies` enthält `matter` (Hassfest).
- `signal_history.py`: `sample()` zeichnet den Elternteil wie den Bluetooth-Empfänger auf (`note_via`), `async_signal_history` liefert `listeners` (Thread-Zeilen) und `thread_mode` ("parent"/"neighbors"/None); WS `signal_listeners` liefert die Thread-Zeilen ebenfalls.
- Panel: `THREAD_ROLE_VIEW` (Text und Symbol je Rolle, Symbole `thRouter`, `thEnd`, `thSleep`, `thBridge` in `icons.js`, Leader = `crown`); Zeile `.thr-role` unter "Thread" in `_connSelHtml` (nur Ansicht, auch bei von Hand gesetzter Verbindungsart); die Kachel "Thread-Rolle" und ihre Hinweise sind entfernt, die Rolle der Diagnose (`matter/node_diagnostics`) ist nur noch der Rückfall ohne `d.thread_role`. `_receiversHtml(..., threadMode)`: Titel "Verbunden über" / "Nachbarn", Untertitel mit Art, "hängt an diesem Gerät", RSSI und LQI (`thNow`), bei "neighbors" ohne Anteil.
- Tests: `tests/test_signal_thread.py` (10), Suite `thread-e2e` (88, Simulator mit `?thread=1`: Türschloss = schlafendes Endgerät, Thermostat = Router), `matter-e2e` angepasst. Mockup `docs/mockups/thread-v1`.
- **Nicht an einem echten Matter-Server geprüft** (wie 2.229.0): Frische der Nachbartabelle, ob `xa` der Border Router mit der Nachbaradresse übereinstimmt, ob Geräte `0/53/63` melden.

## Stand (2.229.0, Empfang von Thread-Geräten)

- `devices._thread_signal` liest die Nachbartabelle `0/53/7` des Matter-Knotens (`matter.helpers.node_from_ha_device_id`, `node.node_data.attributes`): je Eintrag Tag 6 (averageRssi) vor Tag 7 (lastRssi), 1 bis 120 dBm negativ gilt, der stärkste Nachbar zählt; Knoten nicht erreichbar = Wert None (Art bleibt, Reiter bleibt); keine Tabelle (Matter über WLAN) oder Schnittstelle kaputt = None, der Sensor des Geräts gilt. `signal_source` setzt dann Quelle `"thread"`; `signal_history.LOGGED` enthält sie, die Aufzeichnung läuft wie bei Bluetooth. Kein Panel-Code, keine neue Einstellung (die Schwelle -80 dBm und die vier Ebenen gelten wie für jeden dBm-Empfang).
- Vorbild: Alarmageddon 1.42.0 (`reception._thread`), dort ebenfalls nur mit Attrappen. **Nicht an einem echten Matter-Server geprüft:** bei der ersten echten Anlage klären, ob die Tabelle ankommt und wie frisch sie ist (der Matter-Server abonniert Attribute, die Nachbartabelle ändert sich aber laufend; Alter ungeprüft). `tests/test_signal_thread.py` (5 Tests, Matter-Hilfsmodul als Attrappe in `sys.modules`).
- Matter-Struktur in der Bibliothek geprüft (python-matter-server 8.1.2): `get_attribute_value(endpoint, cluster, attribute)` und `node_data.attributes["0/53/7"]`, Strukturen als Wörterbuch mit Tags.

## Stand (2.228.0, Tour: Artikel zum Einrichtungsassistenten)

- Nur die Tour hat ein zehntes Thema `wiz` ("Einrichtungsassistent", an dritter Stelle): `docs/tour/wizard.js` (Texte DE/EN, Skizze `.lrn-wz`, CSS in `docs/tour/index.html`). Im Panel nicht, dort haben die Nutzer den Assistenten gerade durchgespielt. Hook in `learn.js`: `deps.extraTopics` (id, icon, color, at, sketch), `this.topics` statt `TOPICS` in der Klasse; die Tour überschreibt `lrnSub` ("Zehn Themen") und ergänzt `lrnTopics.wiz` in ihrem `host._t`. Hash `#wiz`. Bei mehr als neun Themen setzt `learn.js` `--lrn-cols:4` an der Reiterleiste (Handy: Reihen zu vier, CSS `repeat(var(--lrn-cols, 3), …)`).
- Text des Artikels: Schritte wie im Assistenten (README "Setup wizard"), nichts versprochen, was der Assistent nicht tut. `tour-e2e`: 116 Prüfungen.
- 2.227.1 hatte keinen Tag und wird übersprungen (CHANGELOG: "Nicht veröffentlicht; enthalten in 2.228.0", keine Fussnote).

## Stand (2.227.1, Link der Tour-Seite)

- Link oben rechts: "Zurück zu GitHub" / "Back to GitHub", gleicher Tab (kein `target=_blank`). Nur `docs/tour/index.html`, keine Panel-Datei, PANEL_VERSION unverändert.

## Stand (2.227.0, interaktive Tour für GitHub Pages)

- `docs/tour/index.html` zeigt die Lernseite als eigene Seite: lädt `strings.js`, `styles.js`, `icons.js`, `seg.js` und `learn.js` direkt aus `custom_components/device_panel/panel/` (relative Pfade, kein Build; GitHub Pages liefert das ganze Repository, Quelle: Branch `main`, Ordner `/`). Die Seite baut einen Shadow-Root mit `PANEL_CSS`, einer eigenen Leiste (Sprache, Hell/Dunkel, Link zu GitHub; Reiterleisten mit Kapsel über `initSeg`) und dem `<dialog class="learn-dlg lrn-embed" open>`. Hell/Dunkel über das Attribut `light` am Gastgeber und die HA-Variablen im Seiten-CSS. Sprache und Farbschema aus dem Browser, `?lang=de|en` und `?theme=light|dark` überschreiben. Adresse `#<Thema-ID>` (out, bat, sys, bkp, view, push, rt, cards, lau).
- Ausgelagert (Verhalten gleich): `icons.js` (`escape`, `MDI`, `mdiPath`, `mdi`), `seg.js` (`initSeg`, vorher `_initSeg` in `device-panel.js`, Aufruf `initSeg.call(halter, wurzel)`). `LearnUi` bekommt `deps.embed`: Fenster nicht modal (Attribut `open`), kein Kreuz, kein "Fertig", keine Fusszeile in der Übersicht, "Zurück zur Übersicht" statt "Fertig" im letzten Thema; `TOPICS` wird exportiert. CSS `.lrn-embed` am Ende von `styles.js`.
- `tests/panel/server.mjs` liefert das Repository wie Pages unter `/ha-device-panel/`; Suite `tour-e2e` (100 Prüfungen).
- **README:** beide READMEs bieten die Tour zusätzlich an (Zeile unter dem Titel, Punkt unter "Mehr erfahren"); der bestehende Text blieb. Link: `https://diegofuego871.github.io/ha-device-panel/docs/tour/`, tot, bis der Nutzer GitHub Pages einschaltet (Settings › Pages, Branch main, Ordner /).
- 2.226.0 hatte keinen Tag und wird übersprungen (CHANGELOG: "Nicht veröffentlicht; enthalten in 2.227.0", keine Fussnote).

## Stand (2.226.0, Lernseite: Ansicht und Liste)

- `learn.js` `TOPICS` hat neun Einträge, neu **view** (Symbol `tune`, Farbe #5C6BC0; nicht `viewSettings`: das ist ein SVG mit fester Mask-ID und würde in den Reitern kollidieren) nach bkp. Skizze `.lrn-vw` (Suche, Chips) und `.lrn-vwd` (Dialog mit Ziehgriff und Auge, eine Spalte ausgeblendet). Inhalt aus README ("Deine eigene Ansicht", "Suchen, filtern, sortieren") und den Panel-Texten geprüft (`viewBtn`, `viewLineTitle`, `viewTabSort`, `viewGroupsOrList`, `viewFields`, `viewMarks`, `discardTitle`). Ändern sich die Namen im Dialog "Ansicht", den Artikel in `lrnTopics` nachführen.
- Reiter: Symbole der Reiter sind überall ausgeblendet (`.lrn-tabs .sub-tab svg`), bei neun wären die Namen am Desktop beschnitten. Die Leiste (`.lrn-tabsbar`) liegt jetzt im Scrollbereich: am Desktop `position: sticky` (der Hero rechts steht mit `top: 64px` darunter), am Handy (bis 760 px) scrollt sie weg, drei Spalten, 36 px hohe Reiter. Test: `learn-e2e` (234 Prüfungen) mit neun Themen, Reihenfolge, Ansicht-Artikel und Leiste Desktop/Handy.
- 2.225.1 hatte keinen Tag und wird übersprungen (CHANGELOG: "Nicht veröffentlicht; enthalten in 2.226.0", keine Fussnote).

## Stand (2.225.1, Lernseite: Batterie mit Laden)

- `lrnTopics.bat` (DE und EN) hat zwei Abschnitte mehr: "Laden erkennen" (Kachel "Lädt", Chip, Erkennung der Kurve oder der eigenen Ladeanzeige, nur aufladbare Geräte, 20 Ladungen) und "Watt, Meldung und Live-Aktivität" (Akku-Kapazität in Wh für die Wattschätzung, Lademeldung "Voll ab", Live-Aktivität beim Laden, beides standardmässig aus). Quelle: README "Laden" und "Live-Aktivität", `optChargeLiveInfo` (Companion-App nötig). Ändern sich Standard oder Namen, den Artikel nachführen. Test: `learn-e2e` (Schlüsselwörter, 222 Prüfungen).

## Stand (2.225.0, Lernseite: System und Backup)

- `learn.js` `TOPICS` hat acht Einträge: out, bat, **sys** (Symbol `desktop`, Farbe wie die Status-App #2E8B57) und **bkp** (Symbol `save`, #455A64), dann push, rt, cards, lau. Skizzen `.lrn-sys` (drei Balken, die Festplatte an der Grenze), `.lrn-svc` mit `.lrn-sv` (Zeilen der Dienste; nicht `.sv`, das ist eine Panel-Klasse und kollidierte) und `.lrn-file` mit Vorschau; Meldungen ohne Schaltflächen (Auslastung, Backup-Fehler und -Erfolg tragen keine).
- Inhalt aus README, CHANGELOG (2.185.0, 2.186.0, 2.68.0, 2.187.0) und `push.py` geprüft: Grenze 99 %, Mindestdauer 3 Minuten, eine Prüfung je Minute, Reihenfolge der Sensoren (System Monitor, dann Supervisor-Werte von Home Assistant Core, Hauptfestplatte "/" vorn), längste Backup-Dauer "Automatisch" (längstes der letzten 5 plus 20 Minuten, 10 Minuten bis 24 Stunden, solange weniger als zwei Backups bekannt sind der feste Wert, Voreinstellung 3 Stunden), "Sofort"/"Einmal täglich" (Voreinstellung 09:00), die Texte der Meldungen (`status_load_*`, `backup_failed_*`, `backup_ok_*`). Ändert sich eines davon, den Artikel in `lrnTopics` (DE und EN) nachführen.
- Reiter: acht Reiter am Desktop in einer Zeile (Regel `dialog.learn-dlg .sub-tabs.lrn-tabs`, sonst gäbe die allgemeine Panel-Regel ab acht Reitern vier Spalten), bis 760 px und am Handy vier Spalten in zwei Zeilen.
- Test: `learn-e2e` mit acht Themen (Reihenfolge, Skizzen, Inhalte der neuen Artikel, Reiterleiste Desktop/Handy ohne Beschneidung), 218 Prüfungen.

## Stand (2.224.1, Routinen-Artikel: Timer)

- `strings.js` `lrnTopics.rt`: Abschnitt "Auch als Timer" (drei Wege am Beispiel Ladegerät: "In …", "Zurückschalten" › "Nach Dauer", Auslöser mit "mindestens so lange erfüllt"; Dauern `DELAY_MIN`/`BACK_MIN` 10 s bis `*_MAX` 7 Tage in `routines.py`, `hold_s` bis `magic.FOR_MAX` 7 Tage), Kachel-Text `short` nennt den Timer. Die Namen der Auswahlen stammen aus dem Panel (`rtKindIn`, `rtBackKindDuration`); ändern sie sich, den Artikel nachführen. Test: `learn-e2e` (Abschnitt mit drei Schritten und den Panel-Namen). README (Routinen): Zeile "Als Timer".
- Ergänzt (Nutzerwunsch, noch vor dem Tag): Abschnitt "Als Schalter und Knopf in Home Assistant" im Routinen-Artikel (Option `ha_switch`, Text `rtHaSwitch`/`rtHaSwitchNote`; Schalter ein/aus und Knopf "jetzt ausführen", auch bei Pause). `PANEL_VERSION` 508.
- Offizielles Release: 2.224.1 ist das erste offizielle seit 2.215.1; die Notes fassen alles ab 2.216.0 zusammen (2.223.0 übersprungen).

## Stand (2.224.0, Lernseite: Ausfälle und Batterie)

- `learn.js` `TOPICS` hat sechs Einträge: `out` (Ausgefallene Geräte, mit Abschnitt "Geräte pausieren") und `bat` (Batterie-Warnungen) stehen vorn (Nutzerwunsch: sie sind essentiell), dann push, rt, cards, lau. Farben: Ausfälle rot, Batterie orange (wie die Warnstufen), die übrigen wie die Launcher-Symbole. Skizzen `.lrn-dev` (ausgefallenes und pausiertes Gerät) und `.lrn-bat` (Stand, Schwelle als Strich, Prognose); die Batterie-Meldung trägt keine Push-Aktionen, die Skizze zeigt sie darum ohne Schaltflächen (`push()` lässt die Trennlinie bei leerer Liste weg).
- Inhalt aus README und Code geprüft, nicht geraten: Standardwerte (2 Min. "Ausgefallen nach" und "Erst melden nach", Sammelmeldung ab drei Geräten, Schwelle 15 % von 1 bis 50 %, `BATTERY_REARM` 5, Sammel-Uhrzeit 08:00), Schaltflächen der Ausfall-Meldung (`push.device_actions`: Öffnen, 24 Std. stumm, Pausieren bis online), Pause ("Bis wieder online", "Bis Datum" mit 1 Monat, 3 Monate, 1. April, eigenes Datum). Ändert sich eines davon, den Artikel in `lrnTopics` (DE und EN) nachführen.
- Reiter am Handy: `dialog.learn-dlg .sub-tabs.lrn-tabs` zwingt drei Spalten (die allgemeine Regel ab fünf Reitern gäbe 4 + 2); am Desktop eine Zeile. Die Leiste ist am Handy zweizeilig, der Text beginnt dadurch etwas tiefer.
- Version: 2.223.0 hatte keinen Tag und wird übersprungen (CHANGELOG: "Nicht veröffentlicht; enthalten in 2.224.0", keine Fussnote). Suite `learn-e2e.mjs` jetzt mit sechs Themen, Reihenfolge, Zeilen der Reiter, Pause- und Batterie-Skizzen.

## Stand (2.223.0, Lernseite "Mehr erfahren")

- `panel/learn.js` (`LearnUi`, Fenster `dialog.learn-dlg`, Vorbild `charges.js`): vier Themen (`TOPICS`: push, rt, cards, lau; Symbol und Farbe wie die Launcher-Symbole), Übersicht mit Kacheln (Skizze in em, `sketch(id, full)`), Artikel mit Reiterleiste (`.sub-tabs.lrn-tabs`, die Kapsel setzt `_initSeg` von selbst), Fussleiste "Zurück"/"Weiter"/"Fertig". Kacheln sind `role="button"` (Skizzen aus Blockelementen, kein `<button>`), Eingabe und Leertaste öffnen. Fett im Text mit `**…**` (erst `escape`, dann ersetzt, `rich()`).
- Texte: `strings.js` `lrn*`, `lrnTopics` (je Thema `name`, `tab`, `title`, `short`, `cap`, `blocks`: `{h, p[]}`, `{h, steps[[Anfang, Text]]}`, `{tip}`) und `lrnSk` (erfundene Beispieldaten der Skizzen, je Sprache); `ttlLearn`, `lrnSetNote`, `lrnSetBtn` für das Kapitel.
- Zwei Einstiege: `wizard.js` `finish()` ruft `host._learn.open("wizard")` (Kopf "Einrichtung abgeschlossen", rundes Zeichen mit Haken, Trennzeile "Möchtest du mehr erfahren?"; ersetzt die Meldung `wzDoneSnack`, der Schlüssel bleibt); Einstellungen › Panel › Allgemein, ganz unten, Kapitel `_learnChapterHtml()` (Knopf `data-set="learn-open"`, öffnet über den Einstellungen, sie bleiben offen, auch mit ungespeicherten Änderungen).
- Kein Zustand, keine Einstellung, nichts im Backend: der Assistent gilt mit `finish()` als beendet (Nutzerwunsch: auch wenn die Themen nie angesehen werden); darum nichts in der Sicherung. Nicht ins Backup, weil es nichts zu sichern gibt.
- Mockups `docs/mockups/learn-v1` bis `learn-v4` (v4 klickbar: Kopf-Varianten, Einstiege). Gewählt: A2 mit rundem Haken, ohne den Satz "freiwillig" (wirkte unprofessionell). Abweichung vom Mockup: die Themenfarben sind die der Launcher-Symbole (Magic Push violett, Routinen türkis, Karten blau, Launcher pink), nicht die Farben des Mockups.
- Tests: Suite `learn-e2e.mjs` (beide Einstiege, vier Artikel, Reiter, Navigation, Schliessen, Überlauf, Layout Desktop/Handy, DE/EN), `wizard-e2e.mjs` (Lernseite nach "Fertigstellen", Zustand bleibt "done"), angepasst `backup-e2e.mjs` (siebtes Kapitel).
- Offen/Beobachten: nur im Simulator geprüft, nicht in einem echten Home Assistant. Neue Funktionen, die ein Thema betreffen, müssen den Artikel in `lrnTopics` (DE und EN) nachführen; sonst veraltet die Seite still.

## Stand (2.222.0, Variable {action} im Titel der Push-Aktion)

- `MagicPush.action_label` liefert den Wert (Texte `action_label_*` in `push.py`), `_actions` und `preview_actions` setzen `{"action": …}` in den Kontext; im Panel ist der Titel einer neuen Push-Aktion `{action}` vorbelegt, der Chip steht in der Karte zuerst (`chipsHtml(group, target)`), Art, Zeit und Ziel lösen die Vorschau neu aus. Tests: `test_magic_actions.py`, `magicpa-e2e.mjs`.

## Stand (2.221.0, "Rückgängig" aus Magic Push entfernt, "Sofort zurückschalten" bei Routinen)

- Magic Push hat die Art `undo` nicht mehr (Nutzer: zu kompliziert). Dafür Routinen-Feld `push_back` (nur mit `push` und `back_kind != none`, sonst in `clean()` aus): die Meldung über das Schalten trägt die Push-Aktion `ROUTINE_BACK_ACTION_PREFIX` + Routine, solange `_pending`; `RoutineManager._on_push_action` → `_async_push_back` → `async_revert_now` (Fehlschlag: eigene Meldung `routine_back_fail_*`, Erfolg: die Meldung der Routine über das Zurückschalten genügt). Panel: Schalter in Schritt 3 der Routine (`push-back`), Vorschau mit Schaltfläche. Tests: `tests/test_routine_push_back.py`, `routine-e2e.mjs`.

## Stand (2.220.0, Push-Aktion "Rückgängig", inzwischen entfernt)

- Art `undo` mit `undo` = `opposite` (`RoutineManager.async_undo`: alle Ziele ins Gegenteil, nur Ein/Aus, wartendes Zurückschalten entfällt) oder `back` (`async_revert_now`: `_async_revert` jetzt, nur mit `back_kind` und wartendem Zurückschalten). Prüfung in `magic.clean_rule` (kein Import von `routines`: Kreis) und im Panel (`undoProblem`, `routines` mit `back_kind` und `acts`). Folge-Meldung wie bei der Routine, Texte `magic_action_undo_*`, Gründe `routine_reason_no_opposite|no_back|nothing_pending`. Fünf Reiter auf dem Handy: drei und zwei (`.mg-pa-kinds`). Tests: `tests/test_magic_actions.py`, Suite `magicpa-e2e.mjs`.

## Stand (2.218.0, Push-Aktionen in Magic Push)

- Name überall: "Push-Aktionen" (EN "push actions"), nicht "Knöpfe". Regelfeld `push_actions` (bis 3: `title`, `kind` routine/remind/open/done, `routine_id`, `after` 15m/1h/morning, `open` panel/ha) in `magic.py` (`ACTION_SCHEMA`, `clean_rule`, `_actions`, `_on_action`, `_async_do_action`, Erinnern mit `_reminders` im Store, `runtime["acked"]` für Erledigt). Kennung `MAGIC_ACTION_PREFIX` + Regel + Nr; die Art kommt aus der Regel, nie aus dem Ereignis. Folge-Meldung (`push.reason_text`, Texte `magic_action_*`), Vorschau `preview_actions` (WS `magic_preview` liefert `actions`).
- Sicherung: `clean_rule(..., routine_ids=)` / `async_save_rule(..., routine_ids=)`: Routinen aus derselben Datei gelten als vorhanden. Tests: `tests/test_magic_actions.py`, `tests/test_backup.py`. Panel: `magic-push.js` (`pushActionsHtml`, `loadRoutines`, Zone `pa`), Suite `magicpa-e2e.mjs`, Mockup `docs/mockups/magic-actions-v1`.

## Stand (2.217.0, Pausieren aus der Karte)

- `services.py`: Administrator-Dienst `device_panel.pause_monitoring` (`async_register_admin_service`; Prüfung durch HA, nicht durch die Karte), registriert in `async_setup_entry`, entfernt beim Entladen; rechnet danach den Koordinator der Sensoren neu. `services.yaml`, Texte in `strings.json`/Übersetzungen (services, exceptions, selector `pause_mode`). `summary._availability`: `offline_list` trägt die `id`.
- `card.js`: Knopf `[data-pause]` je Zeile (nur Administratoren), Fenster `dialog.pause-dlg` im Shadow-DOM wie im Panel (Texte `dpz*` aus `strings.js`), Fehler des Dienstes im Fenster. Achtung: Regeln `.olist button` des Panels treffen den Knopf (Rand, Breite, ab drittem ausgeblendet auf dem Handy): `CARD_CSS` überschreibt sie. Tests: `tests/test_services.py`, `card-e2e.mjs` (Sichtbarkeit auf dem Handy, Dienst, Fehler, kein Knopf ohne Administrator).

## Stand (2.216.0, Dashboard-Karten)

- `panel/card.js`: drei Elemente (`device-panel-availability-card`, `device-panel-offline-card`, `device-panel-card`) mit gemeinsamer Basisklasse; nutzt `PANEL_CSS` und `STRINGS` des Panels (Cache-Buster `?v=` aus `import.meta.url`), eigene kleine Fassung von Ring und Puls-Kurve. Liest nur den Sensor "Verfügbarkeit" (`summary._availability`, `sensor.AvailabilitySensor`, Attribute `pulse`/`offline_list` nicht im Recorder). Registrierung `_register_cards` in `__init__.py` (`frontend.add_extra_js_url`, einmal je Lauf, in try/except). Pfeil und Tippen nur für Administratoren; kein Tiefenlink mit Filter (das Panel kennt nur `device`, `app`, `tab`).
- Quelle der Vorgabe: ha-alarmageddon `docs/INFO-DASHBOARD-KARTEN-DEVICE-PANEL.md`. Offen: Darstellung im dunklen Thema eines echten Home Assistant prüfen; das Stylesheet kennt kein `:host([dark])` für die Kacheln.
- Tests: `tests/test_dashboard_card.py`, `tests/test_summary.py`, Nachbau `tests/panel/sim/card-sim.html`, Suite `card-e2e.mjs`. Ohne Mockup gebaut: die Karten übernehmen die Kacheln des Panels 1:1.

## Stand (2.215.1, pausierte Geräte in der Kachel "Gerade ausgefallen")

- `_heroHtml(all, offline, noStatus, paused)`: `paused` zählt aus dem Bereichs-Umfang (nicht aus `monitored`, das pausierte ausschliesst); Knopf `.kpause` mit `data-hint="paused"` (der vorhandene Chip-Handler schaltet den Filter), in beiden Fassungen der Kachel über der Warnzeile. Test: `devicepause-e2e`.

## Stand (2.215.0, Filter-Chip "Pausiert")

- Chip-Schlüssel `paused` überall wie `nostatus`: `const.CHIP_KEYS` (hinter "nostatus"), `strings.json`/`translations` (Auswahl "Ausgeblendete Filter-Chips"), Panel `CHIP_OTHER`, `CHIP_DEFAULT`, Migration in `chipOrder`, `HINTS` (`test: monitor_pause_setting`, erscheint nur bei einem pausierten Gerät), `chipOther`/`chipPaused` in strings.js, `.chip.hint.pz`. Simulator: Listen `known` bei hide_chips/chip_order. Tests: `devicepause-e2e`, angepasst `hidechips-e2e`, `chiporder-e2e` (Pfeiltasten 10, Ablegen unter "Lädt" auf dem Handy).

## Stand (2.214.1, "Pausieren" im Kopf eines ausgefallenen Geräts)

- `device-panel.js`: Knopf `.dpz-head` (`data-dlg="dev-pause-quick"`) in `.dlg-sub` des Geräte-Popups, nur bei `online === false`, nicht deaktiviert/nicht überwacht/nicht pausiert, nur Administratoren. `_openDevicePause(id, quick)`: bei quick speichert "Pausieren" sofort (`_devSave`), wenn es die einzige offene Änderung ist. Test: `devicepause-e2e`.

## Stand (2.214.0, Überwachung eines Geräts pausieren, Issue 4)

- Einstellung `monitor_pause` in `device_settings` (nur am Gerät): `{"mode": "date", "until": Sekunden}` oder `{"mode": "online", "seen_off": bool}`; `devices.py` `monitor_pause()`, `valid_monitor_pause()`, `device_seen_off()`, `device_offline_after(..., ignore_pause)` liefert bei einer Pause None (wie "Überwachen aus": alle Verbraucher von `monitored_devices`/`status_devices`/`unmonitored` folgen). Detailfeld `monitor_pause_setting` (Format wie die Einstellung).
- `monitor_pause.py`: `MonitorPauseWatch` (Takt 60 s) beendet die Pause am Datum oder bei "online" (erst `seen_off`, dann mindestens `ONLINE_CONFIRM` 120 s erreichbar, ohne Schwelle gemessen); `resumed_at` → `availability.evaluate` setzt einen noch laufenden Ausfall auf das Ende der Pause (sonst stünde der Winter als Ausfall in der Statistik). `async_set_pause` schreibt ins Protokoll (Kategorie system, Codes `monitor_*`).
- WS `set_device_settings` nimmt `monitor_pause` (None, `{mode: date, until}` in der Zukunft, `{mode: online}`); Backup (`_DEVICE_SETTING_KEYS`, nur gültige laufende Pause), Reset von "offline" nimmt sie mit. Nicht in der Übersicht "eigene Werte" zum Zurücksetzen (zeitlich begrenzt).
- Push: Aktion `DEVICE_PANEL_PAUSE_<id>` (`PAUSE_ACTION_PREFIX`, `push.device_actions`, `outage._on_action`).
- Panel: Chip `.dpz-chip` in der Herkunftszeile von "Überwachen" (`_devicePauseChip`), Fenster `dialog.dpz-dlg` (`_openDevicePause`, `_renderDevicePause`, `_bindDevicePause`), Entwurf über `_devEdit` (`monitor_pause`), Pille in `_statusHtml`. Tests: `tests/test_monitor_pause.py`, Suite `devicepause-e2e`; Simulator `monitorPause`. Mockup `docs/mockups/pause-v1`.
- Offen/Beobachten: "Bis wieder online" braucht Lebenszeichen-Entitäten (ohne Online-Status endet die Pause nie von selbst); Echtbetrieb mit einem Gardena-Gerät noch nicht geprüft.

## Stand (2.213.1, Fenster "Ladungen": nur die Liste scrollt)

- `styles.js`: `.charges-dlg .dlg-body` als Spalte, `.cg-card`/`.cg-tiles` fest, `.cg-list` mit `flex: 1 1 160px; min-height: 160px; overflow-y: auto`. Ist das Fenster zu niedrig, scrollt der Körper wie bisher. Test: `charges-e2e` (20 Zeilen, Kurve und Kacheln stehen, Liste scrollt).

## Stand (2.213.0, 20 Ladungen je Gerät)

- `charge.py`: `CHARGES_KEEP` 20 (vorher 5), `CHARGE_POINTS_KEEP` 120 und `thin_points()` (gleichmässig, erster und letzter Punkt bleiben) beim Speichern einer Ladung; Bestehendes bleibt. Der Speicher (`self._store`, Ganzes bei jeder Änderung, 1 s verzögert) wächst damit auf bis zu etwa 20 × 120 Punkte je ladefähigem Gerät. Tests: `test_thin_points_keeps_ends_and_shape`, Anpassung der Fünf-Ladungen-Prüfung; Suite `charges-e2e` (20 Zeilen).

## Stand (2.212.0, Neustart nötig nach Update einer Integration)

- `restart_pending.py`: `async_pending(hass)` vergleicht je geladener eigener Integration (`async_get_custom_components`, nur Domänen in `hass.config.components`) die laufende Version (`async_get_loaded_integration(...).version`, Fassung vom Start im Speicher) mit dem `manifest.json` auf der Platte (Executor). Unabhängig von HACS. `updates_list` liefert `restart_needed` (jetzt `async_response`). Panel `updapp.js` `restartHtml()` (`.ua-rst`, Knopf `data-ua="restart"`, gleiche Rückfrage); Neuladen über den Takt der App (`REFRESH_MS`). Tests: `tests/test_restart_pending.py`, Suite `updaterestart-e2e`.
- Grenze: Läuft die Zwischenspeicherung von Home Assistant anders (Fassung der Integration erst nach dem Update erstmals gelesen), meldet es nichts; das ist der sichere Fall (kein falscher Alarm). Nicht geprüft in echtem HA mit HACS; auf der Testinstanz an einem Update zu prüfen.

## Stand (2.211.0, Neustart-Knopf in der App "Updates")

- `updapp.js`: `data-ua="restart"` (Klasse `ua-pw`, nur Administratoren) links vom Knopf "Nach Updates suchen", gleiche Rückfrage wie der Launcher (`_askConfirm` mit `restartTitle` usw., dann `_restartHa`). Suite `updaterestart-e2e`.
- Offen (Frage des Nutzers): Die App erkennt nicht von selbst, dass eine eben aktualisierte Integration (HACS) einen Neustart braucht; nur Home Assistant Core und OS gelten als "restart" (`update_queue.RESTART_IDS`). Für Device Panel selbst gibt es die Reparatur `restart_required` (`update_check.py`) und die Zeile im Einstellungsfenster.

## Stand (2.210.0, ausgeschaltete Routine zeigt den nächsten Termin)

- `routines.py` `_off_local` (Feld `off_local` im Payload, nur ausgeschaltet, nicht Countdown/Auslöser/erledigt); Panel `routines.js` `offHtml(rt, word)` in den vier Zeilen (Kopf im Popup, Karte, `nextHtml`, Karte der Liste), Klasse `.rt-offword`. Test `test_disabled_routine_shows_when_it_would_run`, Suite `routineoff-e2e`; Simulator liefert `off_local`.

## Stand (2.209.1, "Ladungen aufzeichnen" im Reiter Laden)

- 2.209.0 ist als offizielles Release getaggt (Tag ohne "v": `2.209.0`, Commit 13f1ed5). Die Verschiebung der Auswahl `dev-charge-rec` von `parts.bat` nach `parts.chg` (Reiter Laden, Zähler eigener Werte beim Reiter "chg") kam danach und steht deshalb in 2.209.1. Test: `chargerec-e2e` (`data-stab="chg"`).

## Stand (2.209.0, Ladeanzeige überall, schneller, Farbe der Grafik)

- Gemeinsame Ladeanzeige im Host: `_loaderHtml(color, top)` (`.pl-ld`, Farbe über `--ld`) und `_loaderStart()` (ein rAF-Zeitgeber für alle; `SPEED` 2,1; endet nach kurzer Pause ohne Anzeige; mehrfach angestossen, weil Fenster verzögert zeichnen können); Umhüllung `.pl-ldwrap` (alte Grafik auf 28 % Deckkraft, ohne Weichzeichner: der war auf schwachen Handys schwer). Farbregel: "Farbe der Grafik" (`--dp-primary` für Linien der Batterie-, Empfang- und Status-Kurven, `--dp-success` für Verfügbarkeit und die Kurve der Ladungen). Eingebaut in: Status › System (`status-ui.js`, ersetzt die eigene Fassung), Statistik-Fenster (`_histLoadingHtml` mit Schatten `_histGhost`, Zwischenspeicher `_histCache` 60 s im Klick auf den Zeitraum), Protokoll (`renderBody` bei `s.loading`, `load()` zeichnet die Liste gleich gedimmt), Fenster "Ladungen" (`charges.js`). Regel in CLAUDE.md. Simulator: `window.__wsDelay = { "<Befehl>": ms }`. Tests: Suite `loaders-e2e` (Reiter sofort, Farbe, Bewegung, Zwischenspeicher), `statusloader-e2e`; `battery-e2e`/`sighist-e2e` leeren `_histCache` je Wechsel, `popup-e2e` erwartet das Zurückwechseln aus dem Zwischenspeicher. Bekannt, nur lokal rot: `popup-e2e` "Handy: beide Knöpfe" (de/mobile).

## Stand (2.208.0, Status › System: Wechsel des Zeitraums sofort, Ladeanzeige)

- `status-ui.js`: `pickRange` (Reiter sofort, `sysLoading[kind]`, Zwischenspeicher `sysCache` 60 s je Art und Zeitraum, geleert beim Speichern neuer Quellen), `loadSystem(kind)` holt mit `kinds:[kind]` nur diese Karte und verwirft überholte Antworten (`ranges[kind]` geändert); `metricHtml` zeigt bei `sysLoading` die alte Kurve gedimmt (`.st-sys-ldwrap`) mit Ladeanzeige `.st-ld` (drei Punkte, `startLoader`: rAF, Dreieck im Raum mit Perspektive, Mockup `docs/mockups/loader-v1` Variante A, Wahl des Nutzers; bei "weniger Bewegung" nur Pulsieren per CSS). `system_stats.async_system(kinds=)` liest nur die Genannten, mit `asyncio.gather`; WS `status_system` nimmt `kinds`. Simulator: `window.__systemDelay`, `kinds`. Tests `test_status_system_only_the_asked_kinds`, Suite `statusloader-e2e`. Offen: Messung, wie lange "24 Std."/"7 Tage" auf der echten Instanz dauern (der Server liest dort jeden Messwert aus dem Verlauf, ab 30 Tagen die Statistik).

## Stand (2.207.0, Ladungen aufzeichnen je Gerät, Download nach Auswahl)

- Geräteeinstellung `charge_rec` (None = automatisch, True = ein, False = aus; nur am Gerät, Entscheid des Nutzers): `devices.py` (laden/speichern/`async_set_device_settings`/`CHARGE_SETTING_KEYS` "rec" für Übersicht und Zurücksetzen, `charge_rec_setting` im Detail), WS `set_device_settings`, `backup.py` (Bool-Wert), `charge.py` `_may_record` (Wahl, sonst `rechargeable`; auch im Pfad `_on_indicator`). Panel: Auswahl `dev-charge-rec` im Reiter Batterie (immer sichtbar), Kachel "Ladungen" nur bei ein oder (automatisch und ladefähig), `diffChargeRec`. Simulator `chargeRec`. Tests `test_only_rechargeable_devices_record_charges`, `test_charge_rec_in_backup`, Suite `chargerec-e2e`. Die vier Ebenen der Regel (global/Integration/Label) wurden bewusst nicht gebaut: wie die Akku-Kapazität eine Eigenschaft des Geräts.
- Protokoll-Download: `ProtocolUi.query()` baut die Abfrage der Ansicht (auch für `load`), `download()` pagt sie ohne Grenze (`DOWNLOAD_PAGE` 500). Suite `protocoldownload-e2e` (Filter, Zeitraum, Suche). PANEL_VERSION 474.

## Stand (2.206.0, Ladungen nur ladefähig, ruhigeres Debug-Log)

- `charge.py`: `_record_charge` ruft `_may_record(dev)` (`known_rechargeable`): Rauschsensoren (Log des Nutzers: 44, 52, 53, 55 % im 6-Min-Takt) sind allein am Stand nicht von einer Ladung zu trennen (`is_charge` sagt bei jedem "Anstieg" ja). Debug-Zeile `charge_level` je Gerät höchstens alle `LEVEL_LOG_SECONDS` (600) und bei Wechsel lädt/lädt nicht (`_level_logged`). Tests `test_only_rechargeable_devices_record_charges`, `test_level_debug_line_is_throttled`. Protokoll: Download-Knopf zuletzt im Fuss (Suite `protocoldownload-e2e`). PANEL_VERSION 473. Der Download holt den ganzen Reiter ohne Zeitraum (Entscheid des Nutzers).

## Stand (2.205.0, Protokoll: Download von allem)

- `protocol.js` `download()`: holt den Reiter seitenweise (`DOWNLOAD_PAGE` 500, höchstens `DOWNLOAD_PAGES_MAX` 40 Seiten) per `protocol_get` mit `offset`, ohne `since`, `filter`, `q` (Entscheid des Nutzers: ganzer Reiter, Textdatei), Text über `tableText(rows)`, Datei über `host._downloadText` (neu, `_downloadBlob`). Knopf `data-pr="download"`, nur Symbol. Suite `protocoldownload-e2e`. Kein neues Backend. 2.204.1 hat den Tag; PANEL_VERSION 472.

## Stand (2.204.1, Korrekturen aus dem Code-Review)

- `update_queue.py`: Termine (`_timeout`, `_settled`) als `partial` auf `@callback`-Methoden. Eine lambda an `async_call_later` läuft als Executor-Job im Thread (siehe LEARNINGS); `hass.async_create_task` von dort wirft. Test `test_timeout_and_settle_start_the_next_update`.
- `charge.py`: `_thin()` statt `del pts[:-ETA_POINTS_MAX]` (der Beginn der Ladung bleibt), Spitze beim Wiederscharfmachen neu. Tests in `test_charge.py`.
- `availability.py`: `segments()` springt per `bisect` zum Zeitraum, `_tail()` begrenzt `bridged()` in `device_summary()`/`incidents()` auf das Ende der Historie (Ereignisse müssen sortiert bleiben: `evaluate` und `_async_close` schreiben nie vor das letzte). Gleichheit mit der alten Fassung: `tests/test_availability_fast.py`.
- `charge.py`: Neuaufbau bei Register-Änderungen über `Debouncer` (sofort, Rest nach `REBUILD_COOLDOWN`). `battery.py`: `asyncio.Lock` um `async_check` (doppelter Push). Tests `test_registry_bursts_rebuild_once`, `test_concurrent_checks_push_once`.
- Panel: `cachedFmt`/`fmtDate` (Intl-Formatierer je Sprache und Optionen zwischengespeichert, ungültige Zeit wie früher "Invalid Date"), `_fetch` lässt das Zeichnen aus, wenn die Antwort ohne `now` gleich ist (`_dataSig`, nie bei `changed`, Fehler oder Offline). Suite `pollskip-e2e`.
- `charge.py` Ladungen: `is_charge()` (Kurvenprüfung, Konstanten `CURVE_*`, Entscheid des Nutzers nach Simulation), Geräte mit Ladeanzeige über `_chg`/`_sessions`/`_on_indicator` (Beginn und Ende nach der Anzeige, Speicher-Schlüssel "sessions"). Tests `test_curve_check_noise_drift_and_short_top_up`, `test_is_charge_rules`, `test_charge_by_indicator`.
- `routines.py` `occurrence_after`/`first_due`: Vergleich per `timestamp()` (gleiche tzinfo vergleicht Wanduhrzeit, doppelte Stunde der Winterzeit). Test `tests/test_routines_dst.py`.
- `routines.py` `_prune_targets(routine, existing)`: Stand eines Ziels (Zurückschalten, Szene) folgt der Entität. Test `test_pending_revert_follows_its_entity`.
- `routines.py` `clean_tree`: nur Arten aus `_LEAF_KINDS_ALL` (keine Zeit-Bedingung, sonst beim Laden verworfen).
- `device-panel.js` `_lconnState`: wählt wie `liveness_entities` (erst ausschliessen, dann Stufe). Gemeinsame Falldatei `tests/panel/fixtures/liveness-cases.json`: `tests/test_liveness_cases.py` prüft den Server, Suite `liveness-cases-e2e` das Popup.
- `battery_history.changes()` mit gleitendem Minimum (deque), `magic_history.evaluate_tree` mit Zeitpunkten je Entität einmal: beide linear, gleiche Ergebnisse. Tests `tests/test_history_fast.py`.
- Review Weg A (2026-11-06) abgeschlossen: Backend gelesen; Panel gezielt (Entwurf ↔ Server bei Magic Push, Routinen, Assistent; Zeitzonen; Einstellungen speichern; Knöpfe ohne Handler). Querprüfungen ohne Befund: Platzhalter in activity/push-Texten, DE/EN gleich, Text-Schlüssel und WebSocket-Befehle des Panels vorhanden (`device_panel/get_log` unbenutzt). Zusammenfassungs-Entitäten bleiben wie sie sind (Entscheid des Nutzers: nicht ändern).
- Vollständiges Review (2026-11-07): `update_check.py`, `config_flow.py`, `ai_*.py`, `push_log.py`, `storage_util.py` gelesen; Panel: alle `callWS`-Stellen auf späte Antworten geprüft (Popup, Verlauf, KI, Protokoll sichern sich per ID oder `seq`). Behoben: `update_check._schedule` setzt den 24-Std.-Takt vor der ersten Prüfung (Test `test_reschedule_during_first_check_leaves_no_second_timer`), `charges.js` verwirft eine Antwort für ein anderes Gerät; PANEL_VERSION 471. Ohne Befund bzw. bewusst gelassen: Beobachter (`_heroObserver`, `_stickyObserver`, `_brandTimer`) starten nach erneutem Einhängen nicht neu, im iframe-Panel kommt das praktisch nicht vor.

## Stand (2.204.0, Ladungen: die letzten fünf Ladungen als Kurve)

- `charge.py`: `ChargeNotifier._charges` (Speicher-Schlüssel "charges", je Gerät höchstens `CHARGES_KEEP` = 5), `_record_charge` (an den vier Stellen, an denen eine Ladung endet: neuer Tiefstand, Entladung, voll, `check_stalls`; mindestens `CHARGE_MIN_POINTS`/`CHARGE_MIN_RISE`), `charges_info`, `charges_view` (Kurve, Watt über `POWER_WINDOW` geglättet, nur mit Akku-Grösse). `devices._charges_fields` liefert `charges_count`/`charges_last`; WS `device_panel/charges` (`__init__.py`, nur Administratoren).
- Panel: `charges.js` (`ChargesUi`, Fenster `dialog.charges-dlg`, Mockup `docs/mockups/charges-v1`, A, bewusst wenig Text), Kachel "Ladungen" in `_statTilesHtml`; die Fenster-CSS-Gruppen von `updapp-dlg` gelten auch für `charges-dlg`. Laufzeitdaten, daher nicht in der Sicherung. Suite `charges-e2e`, Tests in `test_charge.py`; Simulator `window.__charges`.

## Stand (2.203.2, Aktionsknöpfe im Kopf grau)

- `styles.js` `.dlg-act`: `color: var(--dp-text2)` (vorher Akzentfarbe), Hover Textfarbe; Test in `toolbarsep-e2e` (gleiche Farbe wie Kreuz und Herz).

## Stand (2.203.1, ladefähig auch per Live-Aktivität oder Lademeldung am Gerät)

- `charge.py` `known_rechargeable`: Lademeldung gilt (global + Gerät/Integration), oder am Gerät ausdrücklich "Ein", oder Live-Aktivität für das Gerät an; `rechargeable()` und `charging_of()` nutzen sie (vorher nur `enabled()` mit globalem Schalter). Test `test_rechargeable_by_device_charge_or_live`.

## Stand (2.203.0, Akku-Kapazität in Wh pro Gerät)

- Einstellung `charge_wh` nur am Gerät (kein Integrations-/Label-/Global-Wert, Wunsch des Nutzers): `devices.py` (`valid_charge_wh` 0,1 bis 5000, Speicher, `async_set_device_settings`, `CHARGE_SETTING_KEYS` "wh" für Übersicht der eigenen Werte und Zurücksetzen, Payload `charge_wh_setting`, `rechargeable`), `_charging` liefert `power_w` = Tempo × Wh × 60 / 100; WS `charge_wh`; Sicherung (`_DEVICE_SETTING_KEYS`, Prüfung).
- Panel: Feld in Einstellungen › Batterie (`parts.bat`, nur bei `d.rechargeable`), kleine Kachel im Abschnitt Gerät, `.chg-pow` in der Ladekachel; Test `chargewh-e2e`, `test_capacity_and_power`, `test_capacity_in_backup`.

## Stand (2.202.0, Kachel "Lädt" mit Restzeit)

- `charge.py`: `_state[dev]["pts"]` (Messpunkte der laufenden Ladung, höchstens `ETA_POINTS_MAX`, weg nach "voll"), `_eta()` mit `estimate_finish` (gleiche Schätzung wie die Live-Aktivität) in `charging()`/`charging_of()` als `eta`, `rate`; `devices._charging` gibt sie als ISO bzw. Punkte/Min. weiter.
- `device-panel.js` `_chargeTileHtml` (breit über `.st-tiles`, Mockup `docs/mockups/charging-tile-v1`, A), Batterie-Kachel "lädt · noch …"; Suite `chargetile-e2e`, Test `test_eta_in_charging_dict`; Simulator `__charging[id].eta_min/rate`.

## Stand (2.201.1, Protokoll: Name und Gerät in den Zeilen)

- `protocol.js` `rowWho`/`itemDevice`: unter der Aktion (Routinen) bzw. dem Titel (Magic Push) der Name, in der Liste über alle Geräte auch das Gerät (aus `s.items`: `device_id`, sonst Entität).

## Stand (2.201.0, App Updates als Vollbild)

- `updapp.js` `badge()`: bei Apps (`kind` addons) das Symbol aus `states[entity_id].attributes.entity_picture`, nur Pfad mit "/" am Anfang (nie fremde Adresse); Test in `updappall-e2e`.
- `dialog.updapp-dlg` (ohne Klasse `notes-dlg`) steht in allen Regeln von `status-dlg` (Grösse, Handy-Vollbild, Glas, hell, `[open]` flex, Kopf, Körper, Titel, Kreuz und `.dlg-acts` -6 px); Suite `updappfull-e2e` vergleicht Updates mit Status.

## Stand (2.200.1, Kopf des Geräte-Popups senkrecht)

- `styles.js` (Handy): `dialog.device .dlg-head .dlg-close/.dlg-fav/.dlg-head-log { margin-top: -6px }`, Strich `margin-top: 0`; `toolbarsep-e2e` prüft jetzt auch die Höhe (Mittelpunkte auf 0,6 px).

## Stand (2.200.0, Knopf "Nach Updates suchen" in der App Updates)

- Prognose-Block (`_batForecastHtml`, Mockup `docs/mockups/battery-forecast-v1`, Variante A mit dem Balken von C): `.bh-fc-range` (Balken + Marke, bei offener Spanne nur Text), `.bh-fc-tiles` (Sicherheit, Verbrauch), `.bh-fc-warn` mit Symbol, `.bh-fc-basis` leise am Ende; Test `forecast-e2e`.
- Unterseiten (`.stat-head`): Symbol 52 px (Standard von `.dlg-avatar`), Titel am Handy 21 px wie `dialog.device`; Suite `statheadsize-e2e` vergleicht beide Köpfe.
- Kopf des Geräte-Popups: `${logBtn}${heart}<span class="dlg-sep">${close}` in `_renderDevice`, Abstände in `styles.js` (`.dlg-head-log`, `dialog.device .dlg-head > .dlg-sep`); `toolbarsep-e2e` legt ihn am Handy über die Kopfzeile des Panels, `fav-e2e` prüft 33 px Herz–Kreuz.
- `routines.js` `isOpen`: im Reiter "fav" immer zu, auch bei einer einzelnen Routine (Test in `routineall-e2e`).
- `updapp.js` `check()`: `host._callService("homeassistant", "update_entity", {entity_id: alle update.*})` (wie die Einstellungen von HA; der Supervisor wird dabei neu gefragt, siehe hassio/coordinator `_async_refresh`), Knopf `.dlg-act[data-ua-check]` im Kopf (`.dlg-acts` + `.dlg-sep`), dreht, dann grün/rot und Hinweis 6 s. Marketplace wird dadurch nicht neu gefragt. Test in `updapp-e2e`.

## Stand (2.199.1, Rückfrage beim Löschen einer eigenen App)

- `styles.js` `.searchbox` gap 4 px + `.search` padding 0 2 px: Text 6 px hinter der Lupe (vorher 10 + 2 px).
- `apps.js` Fall `del`: `host._askConfirm` (Texte `appsDel*`), erst "Löschen" ruft `removeCustom`; "Rückgängig" danach bleibt. Test in `launcher-e2e`.

## Stand (2.199.0, Farbe eigener Apps, zehn Symbole)

- `apps.js`: eigene Apps tragen `accent` (Kennung einer Akzentfarbe, `isAccentId`; nie ein Farbwert; bei Favicon entfällt sie). `_ico` löst sie über `this.h.accents` (= `ACCENTS` aus `device-panel.js`, als Abhängigkeit übergeben) auf, mit `on`-Schriftfarbe. Formular: Zeile `.ap-colrow` (`.ap-cols`, `.ap-col`, "Standard" als Ring) über den Symbolen, folgt dem Reiter Symbol/Favicon. `APP_ICONS` 50 (zehn neue Pfade in `MDI` von `device-panel.js`, Material Design Icons 7.4.47). Suite `launchercolor-e2e`. Gehört zu `device_panel_apps`, also zur Sicherung "users".

## Stand (2.198.1, Rückfrage beim Schliessen des Wiederherstellens)

- `device-panel.js`: `_bkAskClose` (Kreuz `.dlg-close`, Tipp daneben, Escape per `cancel`-Ereignis) fragt in den Modi `preview` und `detail` über `_askConfirm` nach; "Abbrechen" unten und alle anderen Modi schliessen sofort. Texte `bkAbort*`. Tests in `backup-e2e`.
- Update-Meldungen (`updates.py`, `update_check.async_notify`) öffnen immer `/device-panel?app=updates` (vorher nur mit Geräte-Updates, sonst `/config/updates`).
- Dieses Release soll offiziell werden (keine Vorabversion), Notes fassen alles seit 2.190.0 zusammen.

## Stand (2.198.0, Launcher-Kopf am Handy)

- `styles.js`: `.ap-head .ap-pw { margin-right: 6px }` (nur Handy): Abstand Neustart/Bearbeiten 14 px wie in der Kopfzeile des Panels (`.toolbar .rtall-btn` 3 + 8 + 3). Suite `toolbarsep-e2e` legt beide Köpfe übereinander (Mittelpunkte auf 0,6 px).

## Stand (2.197.0, Sicherung: Panel-Einstellungen und Benutzer)

- `backup.py`: `_PANEL_SETTINGS` (`panel_prerelease`, `panel_auto_update`, Ablage `device_panel.panel`) im Teil "monitor" (`_panel_part`); neuer Teil `users` (nicht in `DEFAULT_SECTIONS`): `_users_export`/`_users_part` lesen und schreiben `async_user_store(hass, user_id)` für `_USER_KEYS` (view, apps, favorites, routine_stars), Zuordnung über Benutzer-ID, unbekannt = Übersprungen (`user_unknown`), beim Schreiben frisches `updated` (Panel-Lader: der neuere Stand gewinnt). Nicht dabei: HA-eigenes `core`, `device_panel_start`.
- `tests/test_backup.py::test_every_store_is_classified` zwingt jede neue Ablage `.storage/device_panel.*` in die Liste "gesichert" oder "Laufzeit". Neue Ablage mit Einstellungen: in die Sicherung aufnehmen.
- Offen bei Ausfall: Sicherung deckt nicht ab: Verläufe, Protokolle, Zähler, Zustände (Laufzeit).

## Stand (2.196.0, Kopfzeile des Launchers)

- `apps.js` (`_render`, Kopf ausserhalb des Bearbeiten-Modus): `.ap-pw.ap-act` (Neustart), `.ap-act[data-ap="edit"]` (Bleistift, Text nur als `title`/`aria-label`), `.dlg-sep`, `.ap-x.show` (Kreuz, jetzt auch am Desktop). CSS in `styles.js` unter `.ap-head .ap-act`; alles grau, 42 px (Handy 38 px), Strich mit `margin: 0 8px` (je 16 px bei Lücke 8). Mockup `docs/mockups/launcher-head-v1` (Variante A, alles grau auf Wunsch). Test in `launcher-e2e` (Reihenfolge, Strich mittig, gleich gross, grau).

## Stand (2.195.0, Warnung bei Zeitfenster ohne Gerätebedingung)

- `magic-push.js`: `canNext` sperrt "Weiter"/"Speichern" für diesen Fall nicht mehr; `goto` (vorwärts) und `save` rufen bei `timeNeedsDevice()` `warnTime()` auf: zurück zu Schritt 1, das Fenster aufgeklappt, `w.warnTime` zeigt `.mg-timewarn` (verschwindet von selbst). Greift auch bei früher gespeicherten Regeln (vor 2.194.0 ohne Prüfung speicherbar; der Server lehnt sie beim Speichern ab). Test: `magictime-e2e`.

## Stand (2.194.0, Marketplace statt HACS)

- Sichtbar heisst es nur noch "Marketplace" (Panel-Texte, Push, Protokoll, strings.json/translations, README). Technisch bleibt der Schlüssel `hacs` der Update-Art (steht in gespeicherten Optionen, `UPDATE_KINDS`), ebenso `hacs.json` und die Namen interner Funktionen. `const.MARKET_PLATFORMS = ("hacs", "marketplace")` (Plattform der Update-Entitäten bis und ab Home Assistant 2026.11) gilt in `updates.update_kind`, `devices._update_install`, `update_check._hacs_update_entity` und im Panel (`MARKET_PLATFORMS`).
- Launcher: Seite `market` (`/marketplace/browse`, Laden-Symbol `#7C4DFF`, nur Administratoren). Der Pfad stammt aus der Adresszeile von Home Assistant 2026.11 (`/marketplace/browse?search=…&group=status`); `/hacs` öffnete den Marketplace nur über ein altes Lesezeichen.

## Stand (2.193.0, Zeit-Bedingung in Magic Push)

- Blatt der Bedingungen `{entity_id: "", kind: "time", from, to, days}` (`to` leer = bis Mitternacht, `days` 0 = Montag, leer = jeden Tag; `_clean_time`). `time_met(leaf, ts)` rechnet in der Ortszeit (Fenster über Mitternacht gehört zum Starttag); `leaf_met/leaf_hold(leaf, state, ts)`. Eine Zeit-Bedingung bleibt immer im Baum `conditions`; die alten Felder gehören der ersten Bedingung mit Entität (`primary_of`), bei nur Zeit ist `entity_id == ""` und `kind == "time"`.
- Auswertung: `_state_of`/`_lost` (Regel ohne Entität wird nie "nicht erreichbar"); Zeitgeber `_clocks` an den Grenzen (`time_edges`, `_arm_clock`, `_on_clock`, nach jedem `_retrack`). Rückblick: `magic_history._edge_stamps`, Zeit-Regeln ohne Entität rechnen allein mit der Uhr.
- Panel (`magic-push.js`): Karte `pick-time`, `newTimeLeaf`, `timeEditorHtml` (`tmode`, `tfrom`, `tto`, `tday`), `timeText`, `primaryLeaf`; Textschlüssel `mgTime*`, `mgPickTime*`, `mgDefaultMsg_time`; push.py `magic_time*`/`magic_days`. Tests: `test_magic_time`, Suite `magictime`; Simulator prüft Zeit-Blätter.

## Stand (2.192.0, Markierungen für eigene Einstellungen aus der Liste nehmen)

- Ansicht-Feld `marks` (Standard `false`, `sanitizeView` nur bei `=== true`); `_overrideHtml` liefert ohne `marks` nichts. Schalter `data-vmarks` im Block `groups` von `_viewControlsHtml` (Desktop und Handy), "Standard wiederherstellen" setzt es zurück. Pro Benutzer und Gerät gespeichert wie die übrige Ansicht (Benutzerdaten, nicht in der Sicherung).
- Simulator: ohne gespeicherten Stand liefert er eine Ansicht mit `marks: true` (die Suiten zu Markierungen), `?marks=off` gibt den echten Standard. Suite `viewmarks`.

## Stand (2.191.0, Pille "Vorabversion")

- `update_check.async_installed_prerelease(hass, installed, force)`: True bei a/b/rc oder wenn die Nummer in `pre_tags` der Releases-Liste steht (Haken "Pre-release"), False bei einem offiziellen Release in `tags`, sonst None (unbekannt). `async_latest_prerelease` liefert dafür `tags` und `pre_tags`; Zwischenspeicher 6 Stunden. `_ws_version` antwortet mit `installed_prerelease`.
- Panel: `.ver-pre` (violett wie `--dp-beta`) in `_versionRowHtml`, nur bei "Aktuell" und `installed_prerelease === true`. Tests: `test_update_check`, Suite `versionpre`.

## Stand (2.190.1, Sammelausfall-Linie auf dem Handy)

- `.pchart .imark` ist bis 600 px Breite ausgeblendet (`display: none`, die Marke bleibt im DOM); Test in `table-e2e`.

## Stand (2.190.0, Magic Push zu einer Uhrzeit)

- Regelfeld `send_at` ("HH:MM" oder ""; `_clock_text`-Prüfung in `RULE_SCHEMA`). `magic.next_send(clock, after)` rechnet in der Ortszeit; `_due(rule, ready)` und `_repeat_delay(rule, last, now)` ersetzen in `_arm`, `_evaluate` (Art "ändert sich": `_pending[...]["due"]`) und `_fire` die Zeitrechnung: bis zur Uhrzeit zurückhalten, nur senden, wenn die Bedingung noch gilt (sonst fällt die Meldung weg), mit `send_at` ist eine Wiederholung immer täglich (`clean_rule` setzt `repeat_s = 86400`). "Wieder normal" kommt sofort. `send_at` gehört zu `async_save_rule`-Schlüsseln, die die Laufzeit zurücksetzen; die Sicherung nimmt es über die Regel mit.
- Panel (`magic-push.js`): Schritt 3 "Wann senden?" (`data-mg="sendmode"`, Zeitfeld `sendtime`), mit Uhrzeit nur "Nur einmal / Täglich"; `sentence()` ergänzt "um HH:MM Uhr" und "täglich". Entwurf: `send_at` plus `sendAt` (Wahl).
- Vorschau: `pvIcon()` zeigt das Logo der Integration des Geräts (`host._brandSrc`), sonst das HA-Logo; `.pv-brand` in `styles.js`.
- Tests: `test_magic` (next_send, Prüfung, Zurückhalten und täglich, Abbruch vor der Uhrzeit), Suite `magic-e2e`; Simulator prüft `send_at`.

## Stand (2.189.0, Symbole in der App "Updates")

- Der Pfeil einer Zeile (`data-ua="info"`) öffnet für Geräte, die das Panel zeigt, `_openUpdate` (Release Notes), sonst den Dialog von Home Assistant (`_openMoreInfo`); vorher tat er bei einem Gerät, das das Panel nicht zeigt (HACS-Dienst-Gerät), nichts.
- `UpdApp.badge(u)` setzt vor jede Zeile (Liste und Fortschritt) das Logo der Integration über `host._ibadge` (Geräte: Plattform, HACS: `hacs`, Apps: `hassio`, Core/Betriebssystem/Supervisor: `homeassistant`); ohne Logo die Anfangsbuchstaben von `info(u).integ`. Logos vom Brand-Dienst der eigenen Instanz, nichts geht ins Internet (daher kein `entity_picture` der Update-Entität: es zeigt oft auf das Internet oder braucht Anmeldung). Bild `updates.png` neu.

## Stand (2.188.1, Popup auf dem Handy)

- Die Warnmarken (`.why-tags.dlg-why`, Wert in `<span class="wv">`, ohne Punkt) stehen unter dem Popup-Kopf über die ganze Breite, klein und in einer Zeile (nicht mehr in der schmalen Spalte neben dem Namen); Kacheln mit Pfeil (`.st-tile:has(> .chev) .st-sub`) lassen Platz für den Pfeil. Sammelausfall im Ausfall-Puls: `.imark` ist nur noch die gestrichelte senkrechte Linie in neutraler Farbe, ohne Punkt. Test: Suite `warnwhy`. README-Bilder `popup.png` und `popup-mobile.png` neu (`readme-shots.mjs`: für das Handybild ein Fenster mit 1070 px Höhe, damit keine Abschnitte hinter der festen Leiste verschwinden).

## Stand (2.188.0, App "Updates" für alle Updates)

- Die App "Geräte-Updates" heisst "Updates" und zeigt jede offene Update-Entität, die Home Assistant kennt und installieren lässt (`update_queue.available`): Geräte, Apps (hassio), HACS, Core, Betriebssystem, Supervisor. Felder je Eintrag: `kind` (`update_kind`: core/addons/hacs/devices), `restart` (nur `update.home_assistant_core_update` und `..._operating_system_update`), `device_id` darf fehlen. Warteschlange: Neustart-Updates warten, bis alles andere durch ist, laufen allein und nur eines je Start (`enqueue`, `_pump_once`; die Warteschlange liegt im Arbeitsspeicher und endet mit dem Neustart). Start über `device_update.async_install_entity(hass, entity_id, hold_key, ...)`; Zurückhaltung der Ausfall-Meldungen: Gerät bei Geräte-Updates, `HOLD_ALL` ("*") bei App-Updates (`held_until` kennt beides), sonst keine.
- Panel: `updapp.js` (Chips `kind:<art>` vor den Integrationen, Neustart-Updates nie vorgewählt, `data-ua-sel` mit Neustart nimmt das andere heraus, Hinweise in der Rückfrage, Zeile ohne Gerät öffnet `_openMoreInfo`); die Zahl am Launcher kommt aus `list_devices` (`updates`, `host._updCount`).
- Die Update-Meldung gilt standardmässig für alle vier Arten (`DEFAULT_UPDATES_KINDS`).
- Tests: `test_update_queue` (alle Arten, Reihenfolge, Zurückhaltung), `test_updates`, Suiten `updappall` und `updapp`; Bilder `docs/screenshots/*/updates.png` neu (`readme-shots.mjs`, Schritt "updates").

## Stand (2.187.0, längste Dauer automatisch; gleiche Version wie die Erklärungen im Assistenten)

- Option `status_backup_auto` (bool, Standard an, Bereich "monitor" der Sicherung) neben `status_backup_minutes` (fester Wert, Standard 180). `BackupAlert.minutes()`: Automatisch = `auto_minutes` (längster der letzten `RUNS_KEPT` = 5 gelungenen Läufe plus 20 Minuten, 10 bis 1440; mindestens `RUNS_MIN` = 2 Läufe, sonst `fallback_minutes`: der feste Wert, nie unter dem längsten bekannten Lauf plus 20 Minuten). Läufe zählen, nicht Tage (wöchentliche Backups). `_record` merkt jeden gelungenen Lauf (Ereignis oder Sensor) in der Datei `device_panel.backup_alert` (`runs`); beim ersten Start holt `_seed` frühere Läufe aus dem Recorder (`runs_from_history`: Zeiträume "create_backup", in denen "letzter Versuch" und "letzter Erfolg" nachgeführt wurden, nur automatische; Handbackups bleiben draussen). `info()` geht in `status_get` (`backup`) für die Anzeige. Im automatischen Modus hat die "doch noch fertig"-Meldung keinen Vorschlag (`backup_late_auto_text`), nur bei "Fest".
- Panel: Reiterleiste "Automatisch / Fest" (`data-st-bkauto`) unter "Längste Dauer"; eine ungültige feste Zahl wird beim Wechsel auf Automatisch verworfen.
- Tests: `test_backup_alert` (auto_minutes, runs_from_history, letzte fünf, feste Dauer, Neustart), Suite `backupalert`.

## Stand (2.187.0, Erklärungen im Assistenten, Teil derselben Version)

- Mockup `docs/mockups/wizard-info-v1` (Variante B gewählt). In den Schritten "Meldungen" und "Labels" steht hinter jedem Namen ein ⓘ (`infoBtn`, Klasse `info-btn wz-i`, `data-wz-info`); der Tipp öffnet über `_askConfirm` (neu: `keys.html`, `keys.cls`) das Fenster `dd-info` mit Titel `wzI_<id>_t`, Text `wzI_<id>`, auf Wunsch Kasten `_el`/`_e` und eine kleine Grafik (`infoFigure`: `delay` und `flaky` als Zeitstrahl, `bat` als Batterieleiste mit Schwelle). Neue Einträge: in `INFO_IDS` (und `INFO_EXAMPLE`/`INFO_FIGURE`) und in beiden Sprachen in `strings.js`.
- Test: Suite `wizardinfo` (alle Knöpfe und Texte beider Schritte, Grafik nur bei drei Zahlen, Entwurf unverändert, Esc).

## Stand (2.186.0, Backup-Wächter und längste Dauer)

- `backup_alert.py` hat zwei Wege: das Ereignis der Backup-Verwaltung (sofort, mit Grund) und den Wächter über die öffentlichen Sensoren (Plattform "backup", Kennungen `backup_manager_state`, `last_attempted_automatic_backup`, `last_successful_automatic_backup`, gefunden über die Entitätsverwaltung). Wechselt der Zustand auf `create_backup`, startet `_run` mit Zeitlimit `status_backup_minutes` (Standard 180, 10 bis 1440; der Upload gehört zum Lauf); nach dem Lauf entscheidet `_on_judge` nach 30 s (automatisch = "letzter Versuch" ab Start minus 120 s, Erfolg = "letzter Erfolg" ab Start minus 120 s). Das Urteil "ohne Erfolg" gilt nur für automatische Läufe (nur sie setzen "letzter Versuch" und "letzter Erfolg"); Zeitlimit und Ereignis gelten für alle. Ereignis und Wächter melden einen Lauf einmal (`_run["reported"]`). Meldungsarten `_pending["kind"]`: `failed`, `hang`, `ok` (nach einer gesendeten Fehlermeldung `_open` gelingt ein Backup), `late` (dasselbe Backup nach "hang" doch fertig, mit `suggest_minutes` und Klick auf `?app=status&tab=settings`); gleicher Tag der Meldung, die zweite ersetzt die erste auf dem Telefon. Wartet eine Fehlermeldung noch auf ihre Uhrzeit und das Backup gelingt, entfällt sie.
- Panel: Feld "Längste Dauer" unter dem Schalter in den Einstellungen der Status-App (`data-st-bkmin`, Bereich aus `limits`); nicht im Assistenten (schlank).
- Tests: `test_backup_alert` (Wächter mit nachgebauten Sensoren), Suite `backupalert`.
- Offen: das Verhalten bei einem echten fehlgeschlagenen Backup ist nicht an einem laufenden Home Assistant erprobt.

## Stand (2.185.0, Meldung bei Backup-Fehler)

- Auslöser: Wunsch des Nutzers (Backup in der Nacht schlägt fehl, niemand merkt es). Optionen `status_backup_alert` (bool, Standard an) und `status_backup_time` ("" = sofort, sonst "HH:MM" = einmal täglich zur nächsten dieser Uhrzeit, Standard im Panel 09:00; mehrere Fehler bis dahin = eine Meldung), nur global (keine vier Ebenen: eine Einstellung der Installation, kein Gerätewert); in `BOOL_OPTIONS` und `PANEL_SCHEMA`, die Sicherung nimmt sie mit dem Bereich "monitor".
- Backend: `backup_alert.py` (`BackupAlert`, `DATA_BACKUP_ALERT`) hört über `async_get_manager(hass).async_subscribe_events` auf die Ereignisse der Backup-Integration von HA (Duck-Typing: `manager_state == "create_backup"` und `state == "failed"`, keine Importe der HA-Klassen); startet die Backup-Integration später, wartet es auf `EVENT_COMPONENT_LOADED`. Sofort oder bis zur nächsten Uhrzeit (`release_at`); eine wartende Meldung liegt in `.storage/device_panel.backup_alert` und überlebt einen Neustart. Push als Art "status" über `push.async_push`, Ziel `notify_target(opts, "status")` (kein eigenes Ziel), Tag `device_panel_backup_failed`, Klick `/config/backup`. Nicht erkannt: ein Backup, das nie lief.
- Panel: Abschnitt "Meldung bei Backup-Fehler" in den Einstellungen der Status-App (`backupHtml` in `status-ui.js`, Reiterleiste `data-st-bk`, Zeitfeld `data-st-bktime`); im Assistenten ganz oben im Schritt "Backup, Ruhezeit und System" (`backupHtml` in `wizard.js`, `d.backup`, `data-wz-bkon`/`data-wz-bk`/`data-wz-bktime`; Zusammenfassung, Werte, Zwischenstand).
- Einstellungen des Panels (Überwachung und Meldungen): unter der Ruhezeit ein eigenes Kapitel "Systemmeldungen" (`grpSystem`, `.mon-grp`) mit Satz und Knopf `data-set="status-open"` (`.dlg-btn` mit Pfeil `.cbtn`; öffnet die Status-App im Reiter "Einstellungen").
- Tests: `tests/test_backup_alert.py`, `test_update_check` (Standardwerte); Suite `backupalert` (Einstellungen und Assistent), angepasst `statustabs`, `statusload`. Der Simulator kennt beide Optionen.

## Stand (2.184.0, "Verbindungssensor zählt" auf vier Ebenen)

- Auslöser: Issue #3 (Shelly "Cloud", "Android Auto", Roborock-Wasserkasten entscheiden als Verbindungssensor allein über den Ausfall). Mockups `docs/mockups/liveness-conn-v1` (global A, Gerät A, Entitäten-Reiter gesperrt).
- Backend: Option `liveness_connectivity` (bool, Standard an, `BOOL_OPTIONS`) und `liveness_connectivity_integrations` (`bool_map`, Domain oder `label:<ID>`), Wirksam Gerät > Label (ein Aus gewinnt, `off_wins`) > Integration > global (`options_api.liveness_conn_for`), Geräteeinstellung `liveness_conn` (bool, `devices.py`, WS `set_device_settings`/`reset_device_settings`, Übersicht, Sicherung). Wirkung: `devices.liveness_exclude(hass, device_id, entries, opts, device)` liefert die von Hand markierten Entitäten (`liveness_marked`) plus, bei "aus", die Verbindungssensoren (`connectivity_entities`); bleibt dadurch nichts übrig, gilt der Ausschluss nicht (`liveness_entities`), der Sensor zählt dann trotzdem. Alle Aufrufer (Verfügbarkeit, Liste, Assistent) reichen `entries`/`opts`/`device` durch. `list_devices`: `liveness_conn`, `liveness_conn_setting`, `liveness_conn_default`, `has_connectivity`; `async_device_detail`: je Entität `connectivity`, `liveness_locked`, `liveness_tier` (0 Verbindungssensor, 1 ohne Kategorie und nicht versteckt, 2 ohne Kategorie, 3 übrige) und `liveness_conn` {on, own, source, has, applies}.
- Panel: globale Zeile im Reiter "Ausfall" (Erkennung), Auswahl `data-lconn-mode` im Detail von Integration und Label, Popup-Zeile `dev-lconn` (Wie … / An / Aus mit Herkunft), Reiter "Entitäten": `_lconnState` rechnet mit dem Entwurf und denselben Stufen wie der Server (2.184.1: wird der einzige Verbindungssensor von Hand ausgeschlossen, zählen sofort die übrigen; `ignored` sperrt nur, wenn alle übrigen von Hand ausgeschlossen sind), gesperrte Marke (`.pill.live.locked`, `live-locked` öffnet `_lconnLockInfo` mit der Ebene, `_lconnGoto` springt in Einstellungen › Ausfall), Hinweis `.note-lconn`; Übersicht `ovrLconn*`, Assistent (`lconn`, `LABEL_MAPS`). `_askConfirm(keys, onYes, onSave)` kennt jetzt einen dritten Knopf "save" (`.dd-btns.three`).
- Tests: `tests/test_liveness_conn.py`, `test_consistency` (KINDS), `test_overrides`, `test_update_check`; Suite `livenessconn` (inkl. Assistent für "Instabil ab" und "Verbindungssensor zählt"), `consistency`, `prodevice` (neun Listen). Der Simulator braucht für Prüfungen `window.__detailExtra` mit `connectivity: true`.
- Offen: `popup-e2e` ("Handy: beide Knöpfe auf einer Zeile") schlägt in der neu aufgesetzten Umgebung fehl, auch ohne diese Änderung.

## Stand (README neu gegliedert, ohne Versionswechsel)

- README.md/README.de.md: Installation (HACS-Knopf und drei Schritte) ganz oben, danach Bild und kurze Funktionsliste; je Abschnitt ein Bild und wenige Punkte, der Rest in `<details>`-Blöcken (Kopf als reines HTML, damit HACS ihn zeigt). Keine Bildertabellen mehr. Veraltete Bilder gelöscht (nur noch die verwendeten 20 pro Sprache), alle neu aufgenommen. Der Aufbau muss in beiden Sprachen gleich bleiben (`tests/test_translations.py`).
- Englische Bilder ohne deutsche Wörter: der Simulator übersetzt mit `?demo=en` alle Antworten (Wörterbuch `MAP` in `ha-sim.html`, nur für `readme-shots.mjs`, nicht für die Suiten). Neue erfundene deutsche Namen in `readme-shots.mjs` oder im Simulator müssen dort ins Wörterbuch, sonst stehen sie auf den englischen Bildern.
- Grafik "Ebenen" hat die Zeile "Instabil ab".

## Stand (2.182.0, "Instabil ab" auf vier Ebenen)

- 2.182.0: Auslöser war die Frage des Nutzers, ob "Instabil ab" (`flaky_outages`) auf Geräteebene existiert (nein, nur global). Jetzt alle vier Ebenen: Option `flaky_outages_integrations` (`options_api.flaky_map`, 2 bis 50, Schlüssel Domain oder `label:<ID>`), Wirksam Gerät > Label > Integration > global (`options_api.flaky_for`, Kombination `scope.highest`: bei mehreren Labels der höchste Wert), Geräteeinstellung `flaky` (`devices.py`: `valid_flaky_setting`, `_flaky_default`, `async_set_device_settings`/`async_reset_device_settings`/`async_device_overrides`, `list_devices`: `flaky_outages`, `flaky_setting`, `flaky_default`, `flaky`), WS `set_device_settings`/`reset_device_settings` mit `flaky`, Sicherung (`backup.py`: `_DEVICE_SETTING_KEYS`, Option im Bereich "monitor"). Panel: Popup-Zeile `dev-flaky`/`dev-flaky-count`, Integrations-/Label-Detail `data-flaky-mode` (`FLAKY_PRESETS`), Liste `diffFlaky`, Übersicht `ovrFlaky*`, Assistent Label-Seite (`wizard.js`: `flaky`, `LABEL_MAPS`). Tests: Suite `flaky`, `test_labels` (vier Ebenen, Prüfung), `test_backup` (Rundlauf), `test_consistency` KINDS, `test_overrides`.
- Regel (CLAUDE.md "Ebenen einer Einstellung"): Eine Einstellung mit mehr als globaler Ebene bekommt immer alle vier Ebenen zugleich, samt Herkunft, Zurücksetzen, Übersicht, Sicherung, Assistent (Label-Seite), Simulator und Tests. Vorbild: `notify_delay`.

## Stand (2.136.0, Zwischenstand des Assistenten)

- 2.136.0: Option `wizard_draft` (`{step, d}`, `options_api.wizard_draft`, höchstens 200 000 Zeichen, nicht in der Sicherung): `wizard.js` speichert in `go()` und `close()` (`persist`), liest in `load()` (`restore`, prüft gegen heutige Geräte, Integrationen, Ziele) und macht beim Schritt weiter; "Fertigstellen" und "Nicht mehr zeigen" löschen ihn; `resetDraft` ("Entwurf verwerfen" auf der Willkommensseite). Keine Rückfrage beim Schliessen mehr (`wzDiscard*` entfernt). 2.135.1 ohne Tag, mit "Nicht veröffentlicht" im CHANGELOG. Test: `test_wizard.py::test_draft_...`, Suite `wizard`.

## Stand (2.135.0, Einrichtungsassistent)

- 2.135.0 (Mockups `docs/mockups/wizard-v1`, Geräteliste A): `panel/wizard.js` (`WizardUi`, Entwurf `s.d`, gespeichert wird nur mit "Fertigstellen" in einem `set_options`), `wizard.py` (WS `wizard_data`, `wizard_test`), Zustand `wizard_state` (`new`, `later`, `open`, `done`, `off`) und `wizard_done_at` in den Optionen (`options_api.py`, nicht in der Sicherung, `backup._WIZARD_KEYS`). Frische Installation: `NEW_INSTALL_OPTIONS` setzt `new`; ohne Wert gilt `done` (bestehende Installationen). Das Fenster öffnet sich bei `new` einmal von selbst (`maybeAuto` im `_fetch`); Kachel `wizard` (`temp`, `locked`, nur Admin) und oranger Punkt (`apps.js`, `dotLevels`) bei `new`, `later`, `open`. Neustart: Einstellungen › Panel › Allgemein (`_wizardChapterHtml`, `data-set="wizard-start"`). Ruhezeit-Schritt nur mit Push-Ziel (5 oder 6 Schritte). Die Ruhezeit des Assistenten schreibt sieben gleiche Tage; sind die Wochentage verschieden, bleibt sie unverändert. Tests: `tests/test_wizard.py`, Suite `wizard`; Simulator `?wizard=new|later|open|done|off`.

## Stand (2.134.1, Chips auch bei nur einem Eintrag)

- 2.134.1: `s.keepChips` (gesetzt in `open`, wenn von einer Karte mit `itemId` geöffnet): die Chips stehen auch bei nur einem Eintrag da. Test: Suite `protocol` ("auch bei nur einer Routine am Gerät").

## Stand (2.134.0, Filter-Chips im Protokoll einer Routine oder Meldung)

- 2.134.0 (Mockups `docs/mockups/protocol-filter-v1`, A/A): `protocol.js` kennt keinen festen `itemId` mehr; eine Meldung oder Routine von der Karte ist die Vorauswahl `s.item` im Bereich ihres Geräts (`open`), `load` sendet `device_id` plus `item_ids`; `s.items` kommt immer aus der Antwort (`items` = ganzer Bereich, mit `device_id`). Am Gerät Chips "Alle ..." plus je Eintrag (ab zwei Einträgen); ohne Gerät ein Chip `.pr-pick-chip` (`data-pr="pick"`) mit Liste `.pr-pick` darunter (Texte `prPickMagic`, `prPickRoutine`). Backend `protocol_ws.py`: `item_ids`. Nicht gebaut: Mehrfachwahl und Zahl der Läufe je Eintrag in der Liste. Tests: `test_protocol.py`, Suiten `protocol`, `devicelog`.
- Ältere "Offen"-Punkte zur Filter-Auswahl (Chip für die gewählte Meldung) sind damit erledigt.

## Stand (2.133.0, Umbenennen am Handy im eigenen Fenster)

- 2.133.0: `_renameStart` setzt `_rename.sheet` bei schmaler Ansicht (`_narrowQuery`); `_renderRenameSheet`/`_bindRename`/`_closeRenameSheet` in `device-panel.js`, `dialog.rename-dlg` (Felder `.rn-input`, Knöpfe `data-rn="save|cancel|reset"`), `_nameHtml` zeigt dann den normalen Namen. Desktop unverändert (`.dn-form`). Test: Suite `rename` (am Handy eigenes Fenster, Feld mind. 48 px hoch und in der oberen Hälfte).

## Stand (2.132.0, Grund für fehlende Geräte in den Einstellungen)

- 2.132.0: `devices.async_catalog` liefert je Integration `hidden_by_type` ({Typ: Zahl}) und `hidden_by_device` (nur Geräte gezeigter Integrationen); `device-panel.js` hängt es an `sub` der Liste "Integrationen" (Texte `hiddenByType`, `hiddenByDevice`). Anlass: Apple TV (Typ "Medien" ausgeblendet) fehlte in der Liste, die Einstellungen sagten "3 Geräte". Tests: `test_availability.py::test_catalog_says_why_devices_are_hidden`, Suite `typeinteg`. Nicht gebaut: derselbe Hinweis in der Typen-Liste.

## Stand (2.131.0, Text-Link "Protokoll des Geräts" entfernt)

- 2.131.0: in den Geräte-Reitern Routinen (`routines.js`) und Magic Push (`magic-push.js`) entfällt `.pr-devlink`, in den Übersichten der Link im Fuss `.mg-dfoot` (Text `prDeviceLink` entfernt); das Protokoll des Geräts öffnet der Knopf im Kopf. Offen, Vorschlag an den Nutzer: Chip der gewählten Meldung/Routine im Protokoll sichtbar machen (Auswahl-Chips auch bei geöffnetem Einzelprotokoll, "Alle" hebt den Filter auf); Mockup zuerst.

## Stand (2.130.0, Symbol "reset" gespiegelt)

- 2.130.0: `MDI.reset` in `device-panel.js` ist `mdi:reload` waagrecht gespiegelt (Pfeile im Uhrzeigersinn); `.ap-spin` in `styles.js` dreht ohne `reverse`. Test: Suite `launcheract` (Pfad beginnt mit "M12,4C9.9", Richtung "normal"). Die README-Bilder zeigen noch die alte Richtung.

## Stand (2.129.0, sechs Zeiträume in der Status-App, "Alle" im Reiter System; davor 2.128.0 Zeitraum je Kurve, 2.127.0 Pfeile, 2.126.0 Diagramm in "Alles")

- 2.129.0: `system_stats.RANGES` und `status-ui.js` `SYS_RANGES` = 24h/7d/30d/90d/180d/365d (Schlüssel wie `BAT_RANGES` im Panel; Texte `stSysRange_*`/`stSysAgo_*`); bis 7 Tage Verlauf, ab 30 Tagen Statistik, Hinweis `stSysNoStats` erst ab 30 Tagen. `protocol.js`: im Reiter "System" beginnt `s.range` auf "all" (`rangeBack` stellt beim Verlassen den vorherigen Zeitraum her); `magicRow` zeigt `.pr-arrow` bei Zeilen mit Text. Tests: `test_system_stats.py`, Suiten `statussystem`, `system`, `protocol`.
- Zeitraum je Kurve (2.128.0): `status-ui.js` `this.ranges = {cpu, ram, disk}`, jede Karte hat die Reiterleiste (`data-st-range` + `data-st-kind`; Kapsel-Schlüssel `st-range-<kind>` in `device-panel.js`); `system_stats.async_system(..., ranges=)` wählt je Kurve den Zeitraum (ohne Angabe: Festplatte nach `range`, CPU/RAM 24h), WS `status_system` nimmt `ranges`.
- Pfeil an antippbaren Zeilen (2.127.0): `protocol.js` `allRow` (Klasse `has-chev`, `.al-chev`; aufklappbar chevronDown, offen gedreht; Routine und Gerät chevronRight) und `sysRow` (nur mit Gerät); CSS am Ende der Protokoll-Regeln in `styles.js`. Test: Suite `devicelog` ("Pfeil nur an antippbaren Zeilen").

- Diagramm in der Liste "Alles" (2.126.0): `devicelog.query` liefert `step`/`buckets` aus den gezeigten Einträgen (`protocol._buckets` mit `is_bad`; Störung = Ausfall, Warnung/Fehler, fehlgeschlagene Meldung/Lauf); `protocol.js` `allHtml` zeichnet `chart(d)` (Balken, Tipp setzt den Zeitraum). Tests: `test_pushlog.py::test_devicelog_chart_follows_the_chip_and_marks_faults`, Suite `devicelog`.

- Protokoll und Log in einem Fenster (2.125.0, Mockups `docs/mockups/protocol-merge-v1`, A/A): `protocol.js` hat vier Reiter (`TABS` all/magic/routine/system; "System" nur ohne `deviceId`). Reiter "System": `protocol_get` kind "system" -> `devicelog.system_query` (Einträge des Panel-Logs ohne Gerät und alle Debug-Einträge; Zahlen je Stufe und Kategorie wie die Chips; `filter` = Stufe, neues `cat`); Chips Stufe (`data-pr-filters`) und Kategorie (`data-pr-items`), Debug-Zeile (`data-pr-debug-row`, Schalter ruft `device_panel/set_log`), Leeren (`clear_log`, mit `_askConfirm`), Nachfrage alle 4 s (`startPoll`/`pollOnce`, nicht bei `_dlgBusy`). Das alte Fenster `_renderLogFrame`/`_bindLog`/`get_log`-Polling im Panel ist entfernt (`get_log`/`set_log`/`clear_log` bleiben im Backend); `_openLog(kind="all")` öffnet das Protokoll; App-Kennung `log` bleibt, Texte `app_log` = "Protokoll"/"History". Einstellungen › Speicher: Knopf `data-set="open-syslog"` öffnet den Reiter "System". Tests: Suite `system` (ersetzt `log`), `busy`, `launcher`, `searchclear` angepasst; `test_pushlog.py::test_system_query_levels_cats_and_debug`.
- Davor: 2.124.0 (Meldungsprotokoll `push_log.py`, getaggt), 2.123.0 (Shelly-Fehler, ohne Tag), 2.122.0 (Sensoren, getaggt).

- Meldungsprotokoll (2.124.0): `push_log.py` (`PushLog`, Datei `device_panel.push_log`, Optionen `push_keep_days` 7-365 Std. 365 und `push_max_mb` 1-200 Std. 10; Eintrag {at, devs, p{title, body, target, topic, res}}; Grenzen stündlich und bei `apply_limits`; einmalige Übernahme aus dem Panel-Log in `_from_activity`). `push._journal` schreibt die Zeile ins Panel-Log (ohne Inhalt) und, mit Geräten, in `hass.data[DATA_PUSHLOG]`; `devicelog._push_entries` liefert daraus die Zeilen (Kategorie "push", eine je Gerät); `_event_entries` überspringt "push". Ruhezeit: `quiet._deliver` reicht die Geräte (Zusammenfassung: alle Geräte, Thema "quiet"; einzeln: Geräte und `log_topic`). Panel: Kapitel "Gesendete Meldungen" im Reiter Speicher (`storageChapter`, `pushText`, Rückfrage `cutPush` in `_protocolCuts`, Balken zählt zu "Protokolle"); Tests `test_pushlog.py`, Suite `protocollimits`.
- Davor (2.123.0, Fehler 2.122.0): Dienst-Gerät wird am ersten Teil der Kennung erkannt (Shelly hat dreiteilige Kennungen). 2.123.0 ist ohne Tag, im CHANGELOG "Nicht veröffentlicht; enthalten in 2.124.0".

- Gesendete Meldungen im Geräteprotokoll (2.123.0): `push.async_push(..., devices=[...])` schreibt über `_journal` einen Eintrag der Kategorie "push" mit `push` {title, body (600), target, topic, res sent/held/failed/missing}, `code` und bei Sammelmeldungen `device_ids` (`activity.record(..., extra=...)`; `_restore_extras` behält sie über Neustarts). Aufrufer mit Geräten: outage (einzeln und Gruppe), battery, charge (2), newdevice (2); quiet.hold merkt `devices` und protokolliert "held". `devicelog._link_pushes` hängt an Einträge mit Code `*_sent` die Meldung desselben Geräts und Themas (PUSH_CATS) bis 15 Min. danach (Feld `push`); Panel: `protocol.js` `allRow`/`pushHtml` (aufklappbar wie Magic Push), Texte `prPushTo`, `prPushRes_*`. Tests: `tests/test_pushlog.py`, Suite `devicelog`.
- 2.122.0 ist getaggt (Commit 22d2a9b); 2.123.0 baut darauf auf.

- Eigene Entitäten (2.122.0): `summary.py` (Koordinator `SummaryCoordinator`, alle 30 s, `async_summary` rechnet aus `async_list_devices`; Warnung wie `devWarn` im Panel; Fehlerzähler = Einträge der Stufe "error" im Panel-Log der letzten 24 Std. seit dem Quittieren, `ack_at` in `device_panel.summary`), Plattformen `sensor.py` (11), `binary_sensor.py` (2: Ausfall, Problem), `button.py` (Fehler quittieren); Übersetzungen unter `entity` in strings.json = translations/en.json und de.json. Dienst-Gerät `(DOMAIN, "panel")` fehlt bewusst in `candidate_devices`. Einbindung in `__init__.py` (PLATFORMS, `DATA_SUMMARY`); Test `tests/test_summary.py`. Der Test `test_hanging_call_delays…` erwartet keine feste Reihenfolge zweier gleichzeitig fälliger Routinen mehr.
- Noch offen, in dieser Reihenfolge (Entscheid des Nutzers, 2026-10-24): **2.123.0 Protokoll vereinen**: Log (`log-dlg`, `activity.py`) und Geräteprotokoll (`protocol.js`, `devicelog.py`) in ein Fenster; Einstiege Gerät (vorgefiltert), Übersicht (alles), Einstellungen "Log" (mit System und Stufen); Debug-Einträge hinter einen Schalter; eigene Aufbewahrung für Fehler. Vorher Mockup.

- `SignalLog.watch(devices)` (`signal_history.py`) schreibt `signal_weak`/`signal_ok` ins Panel-Log (Kategorie `signal`, mit `device_id`): alle `WATCH_INTERVAL` = 5 Min. über `async_list_devices` (gleiche Rechnung wie die Liste und die KI: `devices.signal_limit`/`signal_weak`, vorher in `ai_assessment.py`), Wechsel erst nach `WATCH_CONFIRM` = 2 Prüfungen, erster Stand ohne Ereignis, ausgefallene Geräte behalten ihren Stand. Zustand nur im Arbeitsspeicher (nach einem Neustart beginnt jedes Gerät wieder ohne Ereignis). `devicelog.EVENT_CATS` und `FILTERS.all` im Panel kennen `signal`.
- Test: `test_signal_history.py::test_watch_writes_weak_and_ok_events_after_two_checks`; Suiten `devicelog`, `log` angepasst.
- Geräte-Popup (2.121.0): das Protokoll-Symbol (`dlg-act dlg-head-log`, `data-proto="all"`) steht im Kopf links vom Herz; die Schnellzeile `.dlg-quick` hat nur die zwei Links "Gerät in HA öffnen"/"Integration in HA öffnen" (Konzept: unten Links aus dem Panel, oben Fenster im Panel). Protokoll-Fenster und Verlaufsfenster (`stat-dlg`) haben am Handy ein Kreuz bzw. Vollbild.
- README-Printscreens neu (ohne Versionswechsel, in 2.120.0): `tests/panel/readme-shots.mjs` hat neue Schritte `devicelog` (Reiter Alles und Magic Push des Protokoll-Fensters, erfundene Einträge für das Gerät "d" über `window.__devlog`/`__protocol`) und `settings-storage` (erfundene Belegung über `window.__usage`). Ablauf: `SHOTS_OUT=/tmp/shots node readme-shots.mjs`, danach nur die in README.md/README.de.md genannten Dateien auf 256 Farben bringen (PIL `quantize`) und nach `docs/screenshots/{de,en}/` kopieren (Skript siehe Verlauf dieser Sitzung: Muster `docs/screenshots/(de|en)/<name>.png` aus beiden READMEs lesen). Der Schritt `columns` läuft am Handy über `[data-view-open]` (die Zeile "Sortierung & Ansicht"); `columns-mobile.png` steht neben `columns.png` in der README.

## Stand (2.119.0, Verläufe bis 12 Monate)

- Wunsch des Nutzers: alle Verläufe 12 Monate, Zeiträume wie bei der Batterie (24 Std., 7, 30 Tage, 3, 6, 12 Monate), Standard 1 Jahr. `availability.RANGES` und `signal_history.RANGES` kennen jetzt `90d`, `180d`, `365d`; das Panel nutzt für Verfügbarkeit, Empfang und Batterie dieselbe Liste (`BAT_RANGES`, `_statRanges`). Aufbewahrung `availability_keep_days`/`signal_keep_days` 7 bis 365 (Standard 365), MB-Grenzen Standard 20 und 50.
- Empfang (`signal_history.py`): Stunden bleiben `KEEP_HOURS` = 31 Tage (oder die kürzere Aufbewahrung); ältere ganze UTC-Tage werden in `prune` zu Tageswerten `_days` ([Start, Median der Mediane, schlechtester, bester], je Gerät, im Speicher unter `"days"`). `history()` liefert für 3, 6, 12 Monate Tageswerte (Bucket 86400; jüngste Tage aus den Stunden), sonst wie bisher. `_trim` (MB) kürzt Stunden und Tage über alle Geräte; die Grösse wird nur stündlich geprüft. Verfügbarkeit: die Ereignisliste bleibt wie sie ist (wenige Einträge), `history()` rechnet 365 Tage.
- Nicht nachfüllbar: was vor dem Update schon gelöscht war (älter als 31 Tage), ist weg (Recorder behält standardmässig 10 Tage; das Nachfüllen der Verfügbarkeit läuft nur einmal je Instanz).
- Tests: `test_storage_limits.py` (Tageswerte, 12 Monate), `test_signal_history.py` (31 Tage → Tageswert, nach einem Jahr weg), Suiten `popup`, `sighist`, `battery`, `protocollimits` angepasst.

## Stand (2.118.0, Geräteprotokoll)

- Entscheid des Nutzers (Mockups `docs/mockups/storage-devlog-v1`): Knopf in der Schnellzeile (A), Liste nach Tagen mit Chips (A), das alte Protokoll geht im neuen auf (Ja). Das Protokoll-Fenster (`panel/protocol.js`, `ProtocolUi`) hat jetzt immer drei Reiter `TABS` = Alles, Magic Push, Routinen; "Alles" (`kind: "all"`) ist die Liste je Tag (`allHtml`, `allRow`, `allText`), die beiden anderen behalten Kennzahlen, Diagramm, Tabelle, Trace. `alt` enthält die Zusammenhänge der beiden anderen Reiter (mit Gerät oder ohne = alle Geräte).
- Backend `devicelog.py` (`query`), erreichbar über `device_panel/protocol_get` mit `kind: "all"`: Panel-Log-Einträge mit `device_id` (Kategorien `EVENT_CATS`, ohne Debug, System, Apps, Magic Push und Routinen, die kommen aus den Protokollen), Wechsel online/ausgefallen aus der Verfügbarkeit (`_avail_entries`: Lücken zählen nicht, der erste Eintrag ist nur der Anfang, Dauer bei "online"), Protokolle von Magic Push und Routinen. Das Feld `source` (event, avail, magic, routine) unterscheidet die Quellen; `src` ist bei Routinen der Auslöser des Laufs (nicht überschreiben). Ohne `device_id`: alle Geräte, mit `dname`. `magic` und `routine` ohne Meldung und Gerät: alle.
- Zugänge: `data-proto="all"` in der Schnellzeile des Geräte-Popups (nur Administratoren), `_protoHeadBtn(kind)` im Kopf der Übersichten von Magic Push und Routinen (öffnet auf dem Reiter der Übersicht, ohne Gerät). Der Empfang kommt nicht vor (kein Ereignis; eine Idee für später: Übergang schwach/nicht schwach protokollieren).
- Tests: `test_protocol.py::test_device_log_merges_all_sources`, Suite `devicelog`, `protocol`/`protocollimits` angepasst (Reiter, Bereichsleiste mit `[data-pr-ranges]` abgrenzen, weil der Kind-Reiter "Alles" auch `data-v="all"` trägt).
- Als Nächstes (Wunsch des Nutzers): Verläufe bis 12 Monate (Verfügbarkeit, Empfang, Standard 1 Jahr, Filter 24 Std., 7, 30 Tage, 3, 6, 12 Monate wie bei der Batterie), Einstellung bis 365 Tage.

## Stand (2.117.0, Reiter "Speicher")

- Wunsch des Nutzers (Mockups `docs/mockups/storage-devlog-v1`, Entscheid: Speicher A, Knopf A, Protokoll A): dritter Reiter "Speicher" in Einstellungen › Panel (`pstorage`, Funktion `storageChapter` in `_renderSettings`). Dorthin gewandert ist das Kapitel "Protokolle und Log" (`protocol_max_*`, `log_max_*`); "Allgemein" hat nur noch Startseite und Sichern/Wiederherstellen.
- Neue Optionen `availability_keep_days`/`availability_max_mb` (31 Tage, 10 MB) und `signal_keep_days`/`signal_max_mb` (31 Tage, 20 MB), Bereiche Tage 7 bis 31 (das Panel zeigt höchstens 30 Tage), MB 1 bis 200. `AvailabilityLog._prune/_cut/_trim/apply_limits/usage` und `SignalLog.prune(force)/_trim/apply_limits/usage`: erst die Tage, dann die MB (ältestes Ereignis über alle Geräte fällt weg, der Zustand zu Beginn des Zeitraums bleibt); `SignalLog` prüft die Grösse nur stündlich (`_trimmed_at`), weil das JSON der ganzen Aufzeichnung zu bilden kostet. Eine geänderte Einstellung wirkt sofort (`__init__.py`: `apply_limits` beider Verläufe).
- Neuer WS-Befehl `device_panel/storage_usage` (`storage_ws.py`) ersetzt `protocol_usage` (Panel, Simulator, Test angepasst): Belegung von Verfügbarkeit, Empfang, Protokollen, Panel-Log (Grösse des JSON, so misst auch die Grenze) und der übrigen Dateien in `.storage` nach Dateigrösse in drei Gruppen (`states`, `ai`, `config`; unbekannte Dateien zählen zu `states`). Der Batterie-Verlauf kommt aus dem Rekorder von HA und hat hier keinen Speicher.
- Rückfrage vor dem Kürzen (`_protocolCuts`) kennt jetzt auch die Verläufe (Tage über dem ältesten Ereignis oder MB über der Grenze). Tests: `tests/test_storage_limits.py`, Suite `protocollimits` (Reiter, Gesamtbalken, Balken je Zeile, Rückfrage Verfügbarkeit, Bereich 7 bis 31).
- Noch offen, in dieser Reihenfolge (Entscheid des Nutzers, 2026-10-24): **2.118.0 Geräteprotokoll**: Knopf in der Schnellzeile des Geräte-Popups (Variante A, neben "Gerät in HA öffnen" und "Integration öffnen"), Protokoll als Liste nach Tagen mit Chips und Suche (Variante A, Mockup `3-protokoll.png`), alles zu einem Gerät in einem Protokoll (Panel-Log-Einträge mit `device_id`, Magic Push, Routinen, Ausfälle, Batterie, Laden, Empfang, Updates). Wichtig für den Nutzer: das Protokoll muss auch aus der Gesamtübersicht von Magic Push und Routinen (nicht über ein Gerät geöffnet) erreichbar sein. Das alte Protokoll in den Reitern Magic Push/Routine geht im neuen auf (Entscheid "2" des Nutzers war nicht eindeutig, bei der Umsetzung nachfragen).

## Stand (2.116.1, README-Bilder in HACS)

- Fehler: In HACS (innerhalb von Home Assistant) erschienen keine Bilder der README. HACS rendert die README auf der Adresse von Home Assistant, relative Pfade (`docs/screenshots/...`, `README.de.md`) laufen dort ins Leere (per HAR des Nutzers belegt: `hacs/repository/info` liefert den Markdown-Text unverändert). Seither sind alle Bilder und die Sprach-/CHANGELOG-/LICENSE-Links in beiden READMEs absolut (`raw.githubusercontent.com/.../main/docs/...`, `github.com/.../blob/main/...`). Neue Bilder und Links in der README immer absolut schreiben. `test_docs_bilingual` akzeptiert beide Formen.
- Offen vom Nutzer gewünscht (noch nicht begonnen): dritter Reiter "Speicher" in Einstellungen › Panel (Abschnitt "Protokolle und Log" dorthin, plus Kapitel für die Geräteverläufe mit Grenze und Anzeige des belegten Speichers); Knopf für das Geräteprotokoll in der Geräteansicht (Mockups mit Platzvorschlägen); einheitliches Geräteprotokoll (Ausfall, Batterie, Laden, Update, Magic Push, Routinen) mit Filter. Symbol im HACS-Katalog: Brands-Eintrag nötig, Schritte noch zu klären.

## Stand (2.116.0, mehr Symbole, Favicon nur beim externen Link)

- Device Panel ist offiziell im Standard-Katalog von HACS (Rückmeldung von frenck, PR gemerged): README Installation führt mit der Suche in HACS und dem Knopf `hacs_repository.svg` (my.home-assistant.io), das benutzerdefinierte Repository ist der Ersatzweg. Drehung der Pfeile (`.ap-spin`) läuft jetzt rückwärts (gegen den Uhrzeigersinn), passend zum Symbol "reset".

- Wunsch des Nutzers: die Wahl Symbol/Favicon (`[data-f-srctabs]`) gibt es nur bei der Art "Externer Link" (vorher bei Seite nur gesperrt). Mehr Symbole für eigene Apps: `APP_ICONS` 40 (u. a. Update); neue Pfade in der Symboltabelle `MDI` von `device-panel.js` (aus Material Design Icons, `Templarian/MaterialDesign-SVG`). Die Funktion mit der Checkbox hat der Nutzer erst zurückgezogen, dann doch gewollt: Haken "In den Einstellungen anzeigen" an der Aktion (`svc.settings`) zeigt sie als runden Knopf im Kopf der Einstellungen, links vom Schliessen-Knopf, mit Strich (`.dlg-sep`) getrennt (`data-ap-actions` in `_renderSettings`, nicht in den Einstellungen der Ansicht). Zustand und Fehler-Tooltip über `runState`/`runError`. Nur eine Aktion darf den Haken haben (Platz am Handy): `settingsOwner`, Prüfung im Formular (Haken zurück, Fehlermeldung, Untertitel "schon belegt"), beim Speichern und in `sanitizeApps` (nur die erste behält ihn).

## Stand (2.115.0, Aktion: Fortschritt und Log)

- Wunsch des Nutzers: beim Tipp Kreis mit Pfeilen bis der Befehl fertig ist, dann grüner Haken oder Rand, Ergebnis ins Log des Panels. `AppLauncher.runState[id]` ("running"/"ok"/"err", `_setRun`, 3 s), Symbol über `_icon` (Pfeile = `mdi("reset")` in `.ap-spin`), Klassen `run-*` an Kachel, Zeile, Symbol und Kopfzeilen-Knopf. Log: WS `device_panel/log_launcher_action` → `activity.record(…, "launcher", "launcher_run_ok|failed")`, Kategorie "Apps" (`logCat_launcher`) im Filter des Logs. Hinweis: Die Release Notes nennen kein HACS-Beispiel mehr (Wunsch des Nutzers); Beispiel jetzt `cover.open_cover`.

## Stand (2.114.0, Aktion: Dienst oder Befehl)

- Wunsch des Nutzers: die Aktion soll auch das können, was der Knopf "Nach Updates suchen" früher bei HACS tat (Befehl `hacs/repository/refresh` der Oberfläche), ohne dass der Code HACS kennt. `homeassistant.update_entity` auf der HACS-Entität lädt nur HACS' bereits geladenen Stand neu (geprüft in `hacs/update.py`: kein `async_update`); einen öffentlichen HACS-Dienst zum Nachladen gibt es nach meiner Prüfung nicht. Die Repository-ID trägt der Benutzer von Hand ein (Zahl in der Adresse der HACS-Seite; die Gleichheit mit der `id` aus `hacs/repositories/list` ist nicht an echtem HACS geprüft).

## Stand (2.113.0, Launcher: eigene App der Art "Aktion")

- Wunsch des Nutzers (statt eines Knopfs im Panel für HACS): eigene Apps können einen Dienst aufrufen. Entscheide: frei (`bereich.dienst` plus JSON-Daten, Rechte des Benutzers), Rückfrage je App einstellbar (Standard aus), keine Vorlage. Daten: `custom[].svc = {service, data, confirm}` (`checkAction`; `service` ist ein Dienst "bereich.dienst" oder ein WebSocket-Befehl "bereich/befehl" (`isCommand`: Schrägstrich), bei einem Befehl sind die Daten die Felder der Nachricht ohne `type`/`id`, ausgeführt über `host._hass.callWS`; `url` leer, `ext` false); Formular-Reiter `data-set="fkind"` (page/ext/act) ersetzt das Kontrollkästchen `data-f="ext"`; Ausführen `AppLauncher.run/_exec` über `host._callService` (WS call_service), Rückmeldung `snack` (Fenster offen) sonst `host._toast`; Rückfrage über `host._askConfirm` (neu: `keys.args`). Marke: Blitz (`mdi("bolt")`) wie die Link-Marke.
- `_refreshHacs` im Browser ruft keine HACS-Befehle (`hacs/repositories/list`, `hacs/repository/refresh`) mehr auf, nur noch `homeassistant.update_entity` (Wunsch des Nutzers: Code sauber, wer will, legt sich die Aktion selbst an). Suite `version` prüft: keine `hacs/…`-Befehle.
- Tag: 2.112.1 blieb ungetaggt und steckt in 2.113.0 (ein Release deckt die Anfrage der HACS-Prüfung ab).

## Stand (2.112.1, HACS-Interna entfernt)

- Rückmeldung der HACS-Prüfung (frenck, PR für die Aufnahme): `_async_hacs_refresh` (`hass.data["hacs"].repositories...update_repository`) ist privater Zustand von HACS und entfernt. `async_auto_install` nutzt nur `homeassistant.update_entity` auf der HACS-Update-Entität und `update.install`; neue Versionen erscheinen dadurch unter Umständen Stunden später (Absprache mit dem Prüfer: in Ordnung). Nach dem Release Prüfung neu anfordern.

## Stand (2.112.0, Empfangsfenster neu geordnet, Mockup signal-layout-v1 A)

- Entscheid des Nutzers: Variante A, "Letzte Wechsel" dauerhaft sichtbar (nicht eingeklappt). `_signalHistHtml`: Kacheln (`.sg-stats`: Jetzt mit `.lim` Schwelle/`weak`, Median/Schlechtester/Bester), Diagramm, Legende mit Info-Knopf (`data-stat="sig-info"`, Zustand `_sigInfo`; Hinweise in `.sg-info[hidden]`, immer im DOM: Quelle `.bh-src`, Median, `.sv-note`, Live-Hinweis). `_receiversHtml` ersetzt `_liveHtml`/`_viaHtml`: Balken + je Empfänger `.sv-row` (Marke `.sv-ok` "zählt", `.sv-far` "N dB schwächer" mit Tooltip aus `viaFar`, Stand jetzt aus `listeners`, Anteil/Ø), nur live gehörte Empfänger grau am Ende (`.sv-dot.none`), `.sv-chg`. Der Balken ist nicht mehr auf die Breite des Diagramms ausgerichtet (eigene Karte). Abgleich Live-Zeile und Weg über den Namen (beide ohne Adresse).
- Vorsicht Texte: `sigRowNone` gab es schon (andere Bedeutung, Einstellungen); neu `sigRecvIdle`. README-Printscreens zum Empfangsfenster (`docs/screenshots`) zeigen noch das alte Layout und sind nicht neu aufgenommen.

## Stand (2.111.0, Glättung von "Empfang schwach")

- Entscheid des Nutzers (nach Rückfrage): "schwach" und der Wert in Liste/Popup/KI am Median der letzten 5 Minuten statt am Einzelwert. `SignalLog.steady` (`_recent`: Rohwerte der letzten 300 s, nur im Speicher, ab 3 Messungen, Rest wie bisher; Lücke/Art-Wechsel/forget setzen zurück), `devices.signal_source(smooth=True)` (Standard) legt `value` = Median und `live` = Einzelwert; `signal_history.sample` liest `smooth=False` (sonst glättete die Aufzeichnung doppelt). Wirkt nur bei Geräten mit eigener Aufzeichnung (BLE, ZHA, nicht aufgezeichnete Sensoren). `signal_history` meldet `smoothed`, das Fenster zeigt den Hinweis `sigSmoothed`. Die Live-Zeile bleibt roh.
- Tag-Lage: v2.109.0 ist getaggt (Commit c5d99b8); 2.110.0 (Launcher ohne "Alle") blieb ungetaggt und gilt als übersprungen.

## Stand (2.110.0, Launcher ohne "Alle"/"Weniger")

- Wunsch des Nutzers: kein Umschalter, immer alle Apps, bei mehr scrollt das Fenster (`dialog.apps-dlg` hat `overflow:auto` und `max-height`). `ui.all`, Handler `all`, `.ap-more`, Texte `appsAll`/`appsLess` entfernt. 2.109.0 hatte noch keinen Tag und gilt als übersprungen (CHANGELOG: "Nicht veröffentlicht").

## Stand (2.109.0, Live-Zeile "Gerade gehört von" im Empfangsfenster)

- `devices._ble_seen` (alle Empfänger: Alter, RSSI, Quelle, Name; ungültige Werte raus, neu auch 0 dBm: ein Platzhalter hätte als "stärkster" gegolten), `_ble_pick` (Wahl wie bisher), `ble_listeners` (für das Panel: Name ohne Adresse, RSSI, Alter in s, `used`). WS `device_panel/signal_listeners` (alle 5 s vom offenen Fenster, `LIVE_MS`, `_liveTick`, Timer stoppt beim Schliessen) und `listeners` im Ergebnis von `signal_history`. Panel `_liveHtml`, Texte `sigLive*`, Suite `signallive`.
- Geprüft auf False Positives (Anfrage des Nutzers): "Empfang schwach" ist nur Anzeige (Chip, Warnzeile, KI-Fakt), es gibt keinen Push dafür; Ausfall-Meldungen hängen nicht am Empfang (`availability.py`/`outage.py` nutzen `signal_source` nicht). Die Anzeige beruht aber auf dem Einzelwert (`devSigLevel`): Schwankt er um die Schwelle (Standard -80 dBm), wechselt das Gerät zwischen schwach und nicht schwach. Offen, Entscheid des Nutzers: Glättung (Median der letzten Minuten aus `SignalLog`) für die Bewertung "schwach".

## Stand (2.108.0, Bluetooth: stärkster Empfänger)

- Anlass: der Nutzer vermutete Schwankungen, weil mehrere Proxys gleichzeitig hören. Geprüft in `habluetooth/manager.py`: `async_last_service_info` liefert die von HA bevorzugte Meldung (wechselt erst bei `ADV_RSSI_SWITCH_THRESHOLD` dB Vorsprung oder veralteter alter Meldung), nicht die stärkste. Neu `devices._ble_best`: letzte Meldung jedes Empfängers (`async_scanner_devices_by_address`), nur frische (60 s zur frischesten), stärkster RSSI, bisheriger Empfänger bleibt bis 2 dB Unterschied (`hass.data[DATA_BLE_BEST]`), Rückfall auf `async_last_service_info`. `_ble_signal` und `ble_receiver` nutzen es gemeinsam (Wert und Empfänger aus derselben Meldung). Zeitpunkte (`discovered_device_timestamps`) baut HA bei jedem Zugriff neu: 5 s Zwischenspeicher (`DATA_BLE_STAMPS`).
- Nicht an echter Hardware geprüft; Tests mit Ersatz-Integration (die echte `bluetooth` lässt sich in der Testumgebung wegen `aiousbwatcher` nicht laden).

## Stand (2.107.0, Apps und Dashboards im Launcher)

- Neue Launcher-Apps `apps` (`/config/apps/installed`) und `dash` (`/config/lovelace/dashboards`), Pfade nach dem Frontend von HA geprüft (`ha-panel-config.ts`: Routen "apps", "lovelace"; `ha-config-apps`: Standardseite "installed"), Symbol und Farbe in `HA_LOOK`. Standardmässig aus: `HIDDEN_BY_DEFAULT`, Daten `v` 3 (neu und einmal für bestehende Daten in `hidden`). Achtung: Die Bedingung der alten Migration (Einstellungen als Favorit) lautet jetzt `v < 2`, sonst käme sie bei v 3 jedes Mal wieder.

## Stand (2.106.1, Rückfrage vor "Leeren" im Log)

- "Leeren" im Log (`data-lg-reset`) fragt über `_askConfirm` ("Log leeren?", Texte `logClear*`); erst "Alle löschen" ruft `clear_log` auf.

## Stand (2.106.0, ein Protokollfenster mit zwei Reitern; Namen)

- Wunsch des Nutzers: im Protokollfenster oben Reiter "Magic Push" (links) und "Routinen"; das Fenster öffnet auf dem Reiter, von dem man kommt. Der andere Reiter zeigt alle Meldungen oder Routinen desselben Geräts (`ProtocolUi.alt`, Knöpfe tragen `data-device`), zurück stellt die einzelne Meldung wieder her. Reiter `.sub-tabs.mg-filter` mit `data-set="pr-kind"`; die Zeitraum-Leiste ist `[data-pr-ranges] .sub-tabs`.
- Namen: das Protokoll des Panels (Aktivitätsprotokoll) heisst auf Deutsch jetzt "Log" (Launcher, Fenster, Einstellungen, README); das Protokoll einer Meldung/Routine bleibt "Protokoll", auf Englisch "History". Der Fuss des Logs zeigt die Grösse in MB (`get_log` meldet `bytes`).

## Stand (2.105.1, Zurück unten, Kapitelreihenfolge; 2.105.0 Grösse der Protokolle einstellbar)

- Wunsch des Nutzers: eine Einstellung für die Grösse der Protokolle. Entschieden: zwei getrennte Gruppen, je MB und Zahl der Einträge. Meldungen/Routinen: 30 MB gesamt, 5000 Einträge je Meldung oder Routine; Panel-Protokoll: 10 MB, 4000 Einträge (vorher fest 500). Keine Zeitgrenze mehr (die 12 Monate aus 2.104.0 entfallen). Bei Überschreitung fällt der älteste Eintrag weg (bei den MB über alle Meldungen/Routinen der älteste, Variante A).
- Optionen `protocol_max_mb`, `protocol_max_entries`, `log_max_mb`, `log_max_entries` (`const.py`, `INT_RANGES`, `options_api.INT_OPTIONS`; nicht im Optionsdialog von HA wie die Status-Minuten). `Protocol.enforce()` (Zahl je Eintrag, dann Gesamtgrösse; `_bytes` je Meldung) und `activity.enforce()` (`log.bytes`); `__init__._async_options_updated` kürzt nach dem Speichern sofort. Grösse = Länge des gespeicherten JSON je Eintrag.
- Panel: Kapitel "Protokolle" in Panel › Allgemein, vor "Sichern und wiederherstellen" (das ganz am Schluss steht, Wunsch des Nutzers) (`protoChapter` in `_settingsBodyHtml`, Schlüssel in `SUB_TAB_KEYS.pstart`), Belegung über `device_panel/protocol_usage` (`_loadProtocolUsage`), Rückfrage vor dem Kürzen (`_protocolCuts`, `st.cutAsk`/`cutOk`, `data-set="cut-yes|cut-no"`). Protokollfenster: Zeitraum "Alle" (ohne `since`, der Server nimmt den ältesten Eintrag), Diagramm höchstens 399 Wochen.
- Tests: `test_protocol` (Grenzen, Kürzen), `test_activity` (`test_limits_by_setting`), `test_update_check`, Suite `protocollimits`.

## Stand (2.104.0, Protokoll je Meldung und Routine; nicht veröffentlicht, enthalten in 2.105.0)

- Wunsch des Nutzers, Mockups `docs/mockups/protocol-v1` (Variante A): Protokoll jeder Magic-Push-Meldung und jeder Routine als Tabelle mit Datum, Inhalt der Meldung, Diagramm und Datumsfilter, ausserdem "Protokoll des Geräts". Entscheide: 12 Monate, höchstens 4000 Einträge je Meldung oder Routine; bei Routinen zusätzlich ein kopierbarer Trace je Eintrag.
- Backend: `protocol.py` (Klasse `Protocol`, ein `Store` je Meldung/Routine `device_panel.protocol_<id>` plus Index `device_panel.protocol_index`, `async_delay_save` 30 s, `query()` mit Kennzahlen, Balken je Tag oder Woche ab 120 Tagen, Auswahl, Suche), `protocol_ws.py` (`device_panel/protocol_get`, nur Admin). Haken: `magic.py::_async_send` → `_protocol` (Inhalt, Wert, Empfänger, Ergebnis aus `push.async_push(outcome=…)`; Dauer bei "wieder normal"), `routines.py` (`_async_fire`, `_async_revert`, `async_run_now`, `_async_call(trace=…)`, `_log`, `_trace_step`). Löschen einer Meldung/Routine löscht das Protokoll (`async_forget`), `async_prune` beim Start, `async_remove_entry` löscht alles. Das Protokoll bleibt beim Entladen in `hass.data[DATA_PROTOCOL]` (sonst ginge beim Speichern der Einstellungen, das neu lädt, verzögert Geschriebenes verloren).
- Speicher (gemessen): Meldungseintrag ca. 250 Byte, Routinenlauf mit Trace ca. 650 Byte; Grenze 4000 Einträge ca. 1 MB bzw. 2,6 MB je Datei, Worst Case einer Meldung mit längsten Texten ca. 7 MB. Alle Dateien werden beim Start gelesen (kein Nachladen je Bedarf); jedes Schreiben schreibt die ganze Datei der betroffenen Meldung.
- Panel: `panel/protocol.js` (`ProtocolUi`, Fenster `dialog.proto-dlg` mit den Klassen `log-dlg proto-dlg`, Reiterleiste `.sub-tabs.mg-filter` für den Zeitraum, Suchfeld mit `data-fc`), Einstieg über jeden Knopf mit `data-proto="magic|routine"` (`data-id` = eine Meldung/Routine, `data-device` = Gerät, `data-name`), Klick-Hörer am Panel-Root in `device-panel.js`. Strings `pr*` in `strings.js`, CSS `.pr-*` am Ende von `styles.js`.
- Tests: `tests/test_protocol.py`, Suite `protocol` (172 Prüfungen), Simulator `device_panel/protocol_get` mit `window.__protocol`.
- **Backlog:** Gesamt-Protokoll über alle Meldungen oder Routinen aller Geräte in einem Fenster (Vorschlag 4b der Mockups, vom Nutzer vorerst abgelehnt, nur vormerken); Protokoll nachladen je Bedarf (statt alle Dateien beim Start), falls der Speicher je einmal ein Thema wird.

## Stand (2.103.0, Suche im Geräte-Popup; nicht veröffentlicht, enthalten in 2.104.0)

- Wunsch des Nutzers (Gerät mit 329 Entitäten): Suchfeld in den Reitern "Schalter" und "Entitäten" des Geräte-Popups, ab 8 Einträgen, Regel "Suchfelder" (`<label class="list-search">`, `_fieldClearHtml("data-fc", …)`). Text in `this._devQ` ({ent, sw}, beim Öffnen eines Geräts leer); beim Tippen wird nur die Zone `[data-dev-zone]` neu gezeichnet (`_devSearchInput`), danach `lastHtml.delete(dlg)`; `_renderDevice` baut nicht neu auf, solange `data-dlg="dev-search"` den Fokus hat. Treffer: Name, Entity-ID, gezeigter Zustand. Test: Suite `devsearch`.

## Stand (2.102.0, Magic Push aus der Übersicht, Knopf unten)

- Wunsch des Nutzers: wie bei den Routinen lässt sich in der Magic-Push-Übersicht eine neue Meldung anlegen, mit dem Schritt "Gerät" davor (`magic-push.js`: `makeWiz`, `startNewFromAll`, `chooseDevice`, `step0Html`, `wiz.pick`/`wiz.step = 0`; Zählung im Kopf +1 bei `pick`; Geräteliste aus `host._devices` ohne ausgeschaltete). Statt des Plus oben rechts steht in beiden Übersichten (Routinen, Magic Push) der Knopf `.mg-add` in `.dlg-addbar` unten, `position: sticky` mit negativem `bottom` gleich dem Innenabstand des Fensters (sonst bleibt er über dem Rand stehen). Tests: Suite `magicadd` (neu), `magicall`, `routineall`.

## Stand (2.101.1, Namen in Benachrichtigungen, Regler, SHA-Pins)

- Nachtrag zur Sicherheitsprüfung (Wunsch des Nutzers): `push.md_text` für Namen in den drei anhaltenden Benachrichtigungen; Regler-Werte (`routines._finite/_bounds/_step`, Panel `cleanSpec` in `entity()`); Actions in `.github/workflows` auf Commit-SHAs (Kommentar mit Version, `hacs/action` und `hassfest` am Stand von 2026-10-20 von `main` bzw. `master`). Die SHAs erneuert man von Hand (`git ls-remote --tags https://github.com/<repo>`), Dependabot ist nicht eingerichtet. Noch offen: Absenderprüfung bei "24 Std. stumm" (`outage.py:_on_action`).

## Stand (2.101.0, Härtung nach Sicherheitsprüfung)

- Anlass: ein einmaliger Lauf des Cloudflare-Skills "security-audit" (Profil quick, nur Quellcode, Skill danach wieder deinstalliert). Ergebnis: nichts bestätigt, drei offene Hinweise (stumm schalten per Handy-Aktion ohne Absenderprüfung `outage.py:_on_action`; Gerätenamen ohne Markdown-Escaping in `newdevice.py`/`battery.py`/`outage.py`; Klima-Attribute ungeprüft in `routines.js:optHtml`) und eine Liste Härtungen. In 2.101.0 umgesetzt (Wahl des Nutzers) nur: Favicon (`favicon.is_local_target`, `_allowed`, Weiterleitungen von Hand in `_read`), HACS-Entität nur am Release-Link (`update_check.is_repo_url`, Panel `REPO_URL_RE`), Grössenlimits (`http_limit.read_limited`; GitHub-JSON 2 MB, Texte 1 MB, Brands-Icon 512 KB / 2048 px mit PNG-Kopfprüfung), Vorschau beim Wiederherstellen mit `detail` (Entität · Aktion, `backup._item_what`), CI mit `permissions: contents: read` und festem `pytest-homeassistant-custom-component==0.13.316`.
- Noch offen (vom Nutzer nicht gewählt): Absenderprüfung beim Stumm-Knopf, Name-Auflösung (DNS) beim Favicon. Erledigt in 2.101.1: Markdown-Escaping und Regler-Werte (die beiden anderen Hinweise), Action-SHAs.
- Lokal testen: `uv venv --python 3.13 /tmp/hav` und `uv pip install --python /tmp/hav/bin/python pytest-homeassistant-custom-component pyflakes`.

## Stand (2.100.0, keine Eingriffe in HACS-Entitäten)

- Rückmeldung eines Prüfers (bei UniFi Dynamic, gleicher Code hier): eine Integration darf die Entitäten einer anderen nicht aktivieren, deaktivieren oder schalten. Entfernt: `_enableHacsPrerelease`, `_disableHacsPrerelease`, `_loadHacsSwitch` (Registry-Liste), Knopf `hacs-enable`, Texte `verPreHintEnable`/`verPreEnable*`, Feld `prerelease_hacs` (Backend `set_panel`, `update_check.PANEL_DEFAULTS`). `_hacsPreReleaseSwitch()` liest nur noch `hass.entities`/`hass.states` (deaktiviert = aus) und liefert die Geräte-ID für den Link `hacs-device`.
- Weiter erlaubt und genutzt: `update.install` und `homeassistant.update_entity` auf der HACS-Update-Entität von Device Panel selbst, `hacs/repository/refresh` für das eigene Repository.

## Sicherheitsprüfung gegen eingeschleustes HTML (2.99.2)

- `cd tests/panel && PANEL_JOBS=6 node xss-run.mjs` (optional `PANEL_XSS_OUT=/tmp/x.txt` für den Kontext jeder Fundstelle): Simulator mit vergifteten Texten (`PANEL_XSS=1` setzt `window.__XSS_MODE` in `sim/ha-sim.html`; die Antworten von `callWS` bekommen an Anzeige-Schlüsseln `"'><img src=x onerror=top.__xssHit(this)>` angehängt). Die Prüfungen der Suiten schlagen dabei erwartungsgemäss fehl, gezählt werden nur Treffer (`/__xss` am Server). Nach jeder Änderung an Texten, die als HTML gebaut werden, laufen lassen; Erwartung: "Keine Treffer".
- Regel: `escape()`/`esc()` ersetzt `& < > " '`; Hilfsfunktionen, die Text liefern (z. B. `sentenceOf`, `condText`, `whenText`), immer erst beim Einsetzen escapen.

## Stand (2.98.0, Einstellungen sichern und wiederherstellen)

- Wunsch des Nutzers: Export und Import aller Einstellungen, Kapitel unter "Startseite" in Panel › Allgemein (Mockups `docs/mockups/backup-v1/`, Wahl: Kapitel A, Vorschau A, mit Rückgängig). Entscheide: Routinen und Magic Push als eigene Auswahl (standardmässig aus), fehlendes Push-Ziel übernehmen mit Warnung, Vorschau mit Bestätigung, ohne Zugangsdaten und Tokens.
- Backend `backup.py`: `async_export(hass, sections)` und `async_import(hass, data, sections, dry_run, replace)`; Bereiche `monitor, display, devices, ai, routines, magic` (Optionen nach `section_keys`, "monitor" nimmt alle übrigen Schlüssel von `PANEL_SCHEMA`). Jeder Wert wird einzeln gegen `PANEL_SCHEMA` geprüft; die Schreibprüfung läuft über `options_api.apply_values(..., dry_run=...)` (neu); ein Wert, der die Querprüfung nicht besteht (zum Beispiel "Erst melden nach" kürzer als "Ausgefallen nach"), wird mit Grund übersprungen. Geräte: eigene Werte (`device_settings`), Typ und Verbindungsart von Hand, ausgeblendete Geräte; unbekannte Geräte-IDs werden übersprungen. Routinen und Magic Push laufen über ihre normalen Prüfungen (`clean`, `clean_rule`), `async_save_routine/async_save_rule(..., adopt_id=True)` behalten die ID (kein Duplikat beim zweiten Einspielen). `replace` (Rückgängig) setzt auch zurück und löscht, was die Sicherung nicht kennt.
- WebSocket (nur Administratoren): `device_panel/backup_export` (`sections`) und `device_panel/backup_import` (`data`, `sections`, `dry_run` Standard True, `replace`). Bericht: je Bereich `changed`, `unchanged`, `skipped` (Grund `unknown`, `invalid`, `device_unknown` oder Text der Prüfung), `notes` (Push-Ziel, Integration, Entität fehlen), `examples`.
- Panel: `_backupChapterHtml`, Fenster `dialog.backup-dlg` (Klasse `notes-dlg`), `_openBackup`, `_bkExport`, `_bkPreview`, `_bkApply`, `_bkUndo`. Die Datei wird per Blob geladen; in der Companion-App geht das nicht immer, darum "Kopieren" und "Text einfügen". Mit ungespeicherten Änderungen sind die Knöpfe gesperrt (die Wiederherstellung lädt die Einstellungen neu). Simulator: vereinfachter Nachbau (`device_panel/backup_*`), Suite `backup`, Tests `tests/test_backup.py`.

## Stand (2.97.0, angeheftete Kopfzeile der Einstellungs-Gruppen)

- Wunsch des Nutzers: eine aufgeklappte Gruppe der Einstellungen heftet ihre Kopfzeile unter dem Dialog-Kopf an, bis die nächste Gruppe sie wegschiebt. CSS: `.set-sec.open > .set-sec-head { position: sticky; top: var(--set-head-h) }`; `.set-sec` nutzt `overflow: clip` (statt nur `hidden`), sonst klebt nichts. `--set-head-h` (Höhe von `.dlg-head`) setzt `_renderSettings`. Beim Schliessen einer Gruppe, deren Anfang oben aus dem Bild ist, holt der Handler `section` sie mit `scrollIntoView` an den Rand. Der Scroll-Behälter ist der Dialog selbst. Test: Suite `stickysec`. Bei Browsern ohne `overflow: clip` (vor Chrome 90, Safari 16) klebt nichts, sonst keine Folgen.

## Stand (2.96.0, Übersicht je Reiter, "Allgemein")

- Wunsch des Nutzers: der Reiter "Übersicht" heisst "Allgemein" und zeigt die fünf Karten nicht mehr doppelt; jeder Meldungsreiter bekommt seine kleine Übersicht mit den Pillen. `_laneCard(tab, icon, cls, titleKey, inner, chips)` und `_laneChip` bauen die Karte (Kapitel, Zeitstrahl des Reiters mit Eingabefeldern, Pillen `data-set="chip"`); in Ausfall, Batterie, Laden, Neu und Updates (Zeitstrahl neu). `_monOverviewHtml` hat nur noch "Ziel der Meldungen" und "Ruhezeit". Entfallen: "Ändern", "Abweichend", `_monDiff`. Texte "Reiter Übersicht" heissen "Allgemein".
- Tests angepasst: overview (neu geschrieben für die Karten je Reiter), graphics, newdevices, notify, settings. Der Ring "Meldung aus" der Ausfall-Balken gibt es im Reiter nicht (nur in der alten Übersicht); der Zeitstrahl im Reiter hat keine "Kein Push"-Marke bei Ausfall und Neu.

## Stand (2.95.1, Ruhezeit; 2.95.0 war der erste Stand mit eigenem Reiter)

- Wunsch des Nutzers: eine globale Ruhezeit (nicht pro Benutzer), Abschnitt "Ruhezeit" ganz unten im Reiter "Übersicht" (nach "Ziel der Meldungen", kein eigener Reiter; `_monQuietHtml` wird von `_monOverviewHtml` aufgerufen), Zeiten je Wochentag, Meldungsarten wählbar (Standard: ohne Status-App, Magic Push und Routinen), danach Zusammenfassung oder einzeln. Kritische Magic-Push-Meldungen immer sofort. Mockups: `docs/mockups/quiet-v1/`.
- Backend `quiet.py`: `QuietManager` (`hass.data[DATA_QUIET]`, Store `device_panel.quiet`), `hold(...)` wird früh in `push.async_push` gefragt (Parameter `topic`, `quiet`); alle Aufrufer übergeben `topic=`. `window_end(days, now)` rechnet das Fenster je Wochentag (über Mitternacht, nahtlos anschliessende Fenster zählen als eines). `_deliver`: Zusammenfassung (`build_summary`) oder einzeln (letzte Meldung je Tag). `async_options_changed` gibt frei, was nicht mehr gilt. `push` importiert `quiet` nur verzögert (`_push()`), sonst Zirkelimport mit `options_api`.
- Optionen: `quiet_enabled`, `quiet_days` (7 Einträge `{on, from, to}`, Index 0 = Montag), `quiet_mode` (`summary`/`single`), `quiet_topics`. Nicht im Config-Flow.
- Panel: `_monQuietHtml`, `QUIET_TOPICS`, Handler `data-qday`/`data-qday-on`/`data-qtopic`, `data-set="quiet-all"`; Simulator `quiet_*` mit Validierung; Suite `quiet`. Tests: `tests/test_quiet.py` (HA-Testzeitzone ist US/Pacific, Sprache Englisch).
- Offen: Einstellungen sichern und wiederherstellen (Einstellungen › Panel), Mockups zuerst.

## Stand (2.94.0, Ausfälle pro Integration zusammenfassen)

- Wunsch des Nutzers: bei Ausfall einer Integration nicht alle Geräte einzeln melden, sondern gruppiert pro Integration (nicht an Router oder Hub gebunden). `outage.py`: `_collect_outages` (Sammelzeit `GROUP_WAIT_SECONDS = 60` je Integration, sobald von ihr mindestens `notify_group_min` Geräte offline sind; einzelne Geräte warten nie), `_async_push` gruppiert je Integration (ab `notify_group_min`, Standard 3, Option 2 bis 20, auch im HA-Optionsfluss), `_async_push_group` (Titel `outage_title_integ`/`online_title_integ`, höchstens 6 Namen, "und N weitere", Beginn; Tag `device_panel_incident_<domain>`, die Rückkehr ersetzt den Ausfall), `_collect_back` (Rückkehrer warten auf weitere, bis kein gemeldetes Gerät der Integration mehr fehlt oder eine Minute). Sammelzeiten nur im Speicher: ein Neustart in dieser Minute verliert gepufferte Rückkehrer (kein Ausfall-Eintrag, nur die Rückkehr-Meldung). Tests: `test_outage_group.py`, `groupmin`-Suite; `test_outage`/`test_push_icon` angepasst (`async_block_till_done(wait_background_tasks=True)` nach dem Timer).
- Offen (Reihenfolge laut Nutzer): Ruhezeiten (global, Zusammenfassung nach der Ruhezeit, wählbar; kritische Meldungen sofort), dann Einstellungen sichern/wiederherstellen (Einstellungen › Panel). Mockups zuerst.

## Stand (Testlauf: parallel)

- `tests/panel/run.mjs` startet die Suiten parallel (`PANEL_JOBS`, Standard: Kerne minus eins, höchstens 4; `PANEL_JOBS=1` wie früher nacheinander): voller Lauf rund 13 statt 35 Minuten. Der Server ist reiner Dateiserver, jeder Browser hält seinen Zustand. Fehlgeschlagene Suiten laufen am Ende einzeln noch einmal (`PANEL_RETRY=0` schaltet ab); bestehen sie, werden sie als "instabil" ausgewiesen, sonst gilt der Fehler. Unter Last (8 Jobs, `PANEL_RETRY=0`) waren sporadisch rot: `settingspin`, `brand`, `brandretry`, `dlgheight`, `heartbeat`, `version`, `segjump`, `signalvia`, `ai`, `levels`. Ursachen: unvollständige Stubs, sofortige `img.complete`-Prüfung, feste Wartezeiten, Messung mitten in der Animation, Tippen auf ein zwischenzeitlich neu gezeichnetes Element. Behoben je Suite (echte Funktion umhüllen, auf den Zustand warten statt festes Warten) und zentral in `tests/panel/lib.mjs`: `click`/`tap`/`scrollIntoViewIfNeeded` wiederholen bei "not attached" (Element über denselben `evaluateHandle`-Aufruf neu holen), "not stable" und "intercepts pointer events". `graphics-e2e` wartet bis zu 3 s, bis die Reiter-Kapsel steht. `tests/conftest.py`: `isolated_push_icons` legt das Symbol-Verzeichnis je Test in `tmp_path` (vorher teilten sich parallele pytest-Prozesse `.storage/device_panel_icons`, `test_push_icon` schlug sporadisch fehl). `test_new_devices::test_nothing_when_off_and_only_after_switching_on` war einmal in der CI rot (2 statt 1 Meldung), lokal in 70 Läufen nie; die Ursache ist nicht bewiesen, die Isolation oben ist die einzige gefundene Lücke. Beobachten.

## Stand (2.92.0, Symbole an Navigationsknöpfen, Herz-Easter-Egg, Schalter live)

- Alle Knöpfe "Zurück" (`arrowLeft`), "Weiter" (`arrowRight`, nach dem Text), "Schliessen"/"Abbrechen" (`close`) tragen ein Symbol (Geräte-Popup, Einstellungen, Status, Routinen, Magic Push, Launcher); Rückfragen "Ja/Nein" (Löschen, Verwerfen) blieben unverändert. Der Knopf in den Einstellungen wechselt per `innerHTML` (nicht mehr `textContent`), sonst ginge das Symbol verloren.
- Easter Egg: `_heartLogo(on)` tauscht das Innenleben und die viewBox des Logos (`.tb-main > svg`) gegen das blaue MDI-Herz (`ee-heart`, Animation `ee-beat` 1,85 s x 4, Schläge bei 20/53/86 %, im Takt der Linie `ee-reveal`); `EE_MS = 7400`. Danach kommt das Logo aus `_logoKeep` zurück.
- `_watchEntityStates()` (in `set hass`): Reiter "Schalter" und "Entitäten" zeichnen sich neu, wenn sich Zustand oder `last_updated` einer Entität des offenen Geräts ändern. Test: `switchlive`.

## Stand (2.91.0, "Erst melden nach" pro Integration und Gerät)

- Wunsch des Nutzers: "Erst melden nach" wie "Ausgefallen nach" auf allen drei Ebenen; nie kürzer als "Ausgefallen nach", mit Fehlermeldung statt stillem Verschieben. Wirksam: Gerät > Integration > global (`options_api.notify_delay_for`, Laufzeit `max(wert, ceil(offline/60))`). Neu: Option `notify_delay_integrations` (`notify_delay_map`, `notify_delay_conflicts` in `apply_values`), Geräteeinstellung `notify_delay` (`devices.py`: `async_notify_delay_error`, `device_notify_delay`, Zurücksetzen, Übersicht), WS `set_device_settings`/`reset_device_settings` mit `notify_delay`, `outage.py` (`_delay` je Gerät in `async_flush`/`_schedule`). Panel: Popup-Zeile `dev-delay`/`dev-delay-min`, Integrationsdetail `data-delay-mode`, `_settingsErrors().notify_delay_integrations`, Übersicht `ovrDelay*`. Die HA-Optionsfluss-Schemaliste (config_flow) wurde bewusst nicht erweitert. Tests: Suiten `notifydelay`, `notifydelay-integ`; Python-Tests (`test_availability`, `test_outage_notify`, `test_overrides`, `test_update_check`). Die HA-Tests laufen auch in der Session: `uv venv --python 3.13 <dir>` und `uv pip install --python <dir>/bin/python pytest-homeassistant-custom-component`, dann `<dir>/bin/python -m pytest -q` (655 Tests, rund 30 s). In 2.91.0 war das zunächst nicht erkannt worden; die CI fand 4 Fehler in den Tests (fehlendes `notify_delay` in Erwartungen, doppelte WS-ID), danach grün.

## Stand (2.90.0, KI-Einschätzung zuklappbar)

- Wunsch des Nutzers (Screenshot Popup): die KI-Einschätzung lässt sich zuklappen, pro Benutzer gespeichert. `_aiHtml`: Kopfzeile `button.ai-head` (`data-dlg="ai-fold"`, `aria-expanded`), zugeklappt (`.ai-box.fold`) nur die Kopfzeile. Stand `this._aiFold`, gespeichert im Datensatz der Favoriten (`_favData().aiFold`, `FAV_KEY`, `_toggleAiFold`, `_setFavs`): lokal sofort, bei HA verzögert, der neuere Stand gewinnt. Test in `ai-e2e`.

## Stand (2.89.0, Easter Egg Herzschlag)

- Wunsch des Nutzers: fünf schnelle Klicks aufs Logo oben links lassen im Puls-Diagramm einige Sekunden lang einen Herzschlag schlagen. `device-panel.js`: `_logoTap()` (Klick-Zähler `_eeTaps`, `EE_TAPS = 5`, je höchstens 1,5 s Abstand), Zustand nur als Endzeit `_eeUntil` (`EE_MS = 5400`), `_heartOn()`, `_heartbeatSvg(W, H)` (Pfad mit drei Schlägen, über dem Diagramm in `.pchart`, `non-scaling-stroke`; nur in der Kachel, nicht im Fenster "Puls"). Die Kachel wird laufend neu aufgebaut: das Overlay kommt mit negativer `animation-delay` (CSS-Variable `--ee-delay`) in der richtigen Phase wieder. Stile `.ee-ecg`, `.pchart.ee`, `.kt.ee` (Aufdecken per `clip-path`, Ausblenden, Pochen des Symbols; `prefers-reduced-motion` ohne Bewegung). Ohne Kachel nur ein Hinweis 💓. Nicht in der README (Überraschung), nur im CHANGELOG. Test: `heartbeat`.
- v2.88.0 ist veröffentlicht (Tag auf 0998e12).

## Stand (2.88.0, Einstellungen als Favorit)

- Wunsch des Nutzers (Screenshot Launcher im Bearbeiten-Modus): das Zahnrad steht nicht mehr fest in der Kopfzeile, nur noch wenn der Benutzer "Einstellungen" anheftet; am Handy zwei angeheftete Knöpfe (`PHONE_PINS = 2` in `apps.js`, vorher einer), die gestrichelte Linie im Launcher-Bearbeiten-Modus sitzt vor der dritten Zeile (`styles.js`, `appsPhoneMark`); Standard-Favoriten `["routine","settings"]`.
- `apps.js`: `BUILTIN` `settings` ist `locked` (nicht ausblendbar; ohne festes Zahnrad gäbe es sonst keinen Weg in die Einstellungen; ein altes `hidden: ["settings"]` wird ignoriert, `isHidden`). `sanitizeApps` setzt `v: 2`; bestehende Daten ohne `v` bekommen "settings" einmal als zweiten Favoriten (`fav.slice(0,1), "settings", …`), Daten mit `v: 2` bleiben unberührt. Der angeheftete Knopf der Einstellungen trägt die Klasse `gear-btn` (Stile, Tests; `.toolbar .apps-btn:last-child { margin-right: 0 }`).
- Punkte: `device-panel.js` `_gearDot` setzt nur noch `_gearRestart` und ruft `_apps.paintDots()`; `AppLauncher.dotLevels()` kennt `pins.settings` und `why` (Grund fürs Launcher-Beschriftung: status, settings, log); rot "Neustart steht aus" sitzt am angehefteten Knopf der Einstellungen, sonst am Launcher-Knopf; die Karte "Einstellungen" im Launcher trägt in beiden Fällen die Pille.
- Tests: neue Suite `settingspin`; angepasst `launcher`, `launcherview`, `routineall`, `searchwidth`.

## Stand (2.87.0, Ansicht mit "Speichern", Disketten-Symbol)

- Wunsch des Nutzers (Mockups `docs/mockups/view-v3`): die Ansicht an einem Ort, mit eigenem "Speichern" (nicht sofort) für beide Reiter ("Spalten"/"Sortierung" pro Benutzer, "Filter-Chips" für alle, nur Administratoren). Umsetzung: der Dialog der Einstellungen (`dialog.settings`) hat einen Modus `st.mode = "view"` (`_openSettings("view")`, `_openView()`), Reiter `st.vtab` (`data-set="vtab"`). `_viewBodyHtml()` baut Reiterleiste und Reiter; der Chips-Reiter ist `fields.chips` aus `_settingsBodyHtml()` (liefert im Modus "view" nur diesen Block). Ansicht-Entwurf: `_setView(patch, { draft: true })` überspringt `_saveView()`; `st.viewBase = { kind, snap }` ist der Stand beim Öffnen, `_viewChanged()` vergleicht (`"view"` zählt als Änderung in `_settingsChanges`), `_saveSettings` ruft `_saveView()` und setzt `viewBase.snap` neu, `_closeSettings` ruft `_revertView()` (Schliessen mit Entwurf fragt vorher über `_requestCloseSettings`). Nicht-Administratoren: nur Reiter "Spalten", `get_options` wird nicht geladen (`_reloadSettings` kommt ohne `st.data` aus). `_bindViewControls(dialog)` bindet Auge, Ziehen, Pfeiltasten, Sortierung, Gruppen/Liste, Standard; der Hörer `_swallowUntil` (Bereichsfilter) liegt weiter dort. Die alten Dialoge `cols-dlg` und `dialog.view` sind weg (`_toggleCols`, `_renderCols`, `_openViewSheet`, `_renderViewSheet` entfernt). `_setAreas`/`_setIntegs`/`_cycleSort` speichern weiter sofort (Filter in der Liste, kein Dialog).
- Einstellungen: Abschnitt "look" entfällt; Abschnitt `updates` heisst "Panel" (`secPanel`) mit Unterreitern `pstart` ("Allgemein", Startseite-Schalter, Hinweis `startOwnNote`) und `pupdates` ("Updates", nur die Einstellungen der Prüfung; die Versionszeile `.ver-slot` bleibt wie immer ganz oben über den Abschnitten, Wunsch des Nutzers); `st.sub.panel`, Vorgabe "pupdates". `SUB_TAB_KEYS.pstart/pupdates`.
- Disketten-Symbol (`MDI.save`) an allen Speichern-Knöpfen (Geräte-Popup, Einstellungen, Status, Routinen, Magic Push, Launcher). Symbol `viewSettings` am Knopf "Ansicht" (vorher "Spalten") und in der Handy-Zeile.
- Tests: neue Suite `viewsave`; angepasst: `view`, `focus`, `launcherview`, `startpage`, `chiporder`, `chips`, `hidechips`, `conn`, `listlast`, `listsearch`, `prodevice`, `sigtype`.
- Offen: die README-Bilder `docs/screenshots/*/settings-section-updates.png` und `columns.png` zeigen noch den alten Stand (Panel-Version, Dialog "Anpassen"); `settings-section-look.png` wird nicht mehr verwendet. Neu aufnehmen.

## Stand (2.86.0, KI-Einschätzung entfernen)

- Wunsch des Nutzers (Screenshot Popup): ein Knopf, der die KI-Einschätzung wegnimmt, sie nimmt viel Platz ein. Umsetzung: Knopf "Entfernen" in der Fusszeile der Karte (`data-dlg="ai-clear"`, `_aiClear`), Backend `ai_assessment.async_clear` und WebSocket-Befehl `device_panel/ai_clear` (nur Administratoren, `AiMemory.forget`, liefert True, wenn eine da war). Ohne Rückfrage (leicht neu erstellbar). Die Einschätzung fliesst damit auch nicht mehr in den Kontext der nächsten ein. Tests: `test_ai_context`, Suite `aiclear`; Simulator kennt `ai_clear`.

## Stand (2.85.0, Apps "Ansicht" und "Einstellungen" im Launcher)

- Wunsch des Nutzers (Screenshot Launcher, Gruppe "Device Panel"): die Ansichtseinstellungen (Symbol Auge mit Zahnrad, farbig) und die normalen Einstellungen als Apps; beide ausblendbar (nicht `locked`), weil es einen zweiten Weg gibt (Knöpfe in der Kopfzeile), standardmässig sichtbar. `apps.js` `BUILTIN` `view`/`settings`, `PANEL_COLOR`, Aktion `host._openView()` (Handy: Blatt, sonst Dialog "Spalten") und `host._openSettings()`. `MDI.viewSettings` ist ein zusammengesetztes Symbol (Auge mit durch eine Maske ausgeschnittenem Zahnrad); `mdiPath` nimmt Einträge, die mit "<" beginnen, als fertiges SVG-Innenleben.
- Pille "Neustart" (rot) an der Karte "Einstellungen", solange der rote Punkt am Zahnrad der Kopfzeile steht (`_gearDot` setzt `host._gearRestart` und ruft `_apps.paintDots()`; `apps.js` `_badge`); bewusst kein Punkt am Launcher-Knopf (Wunsch des Nutzers). Test in `updatecfg`. Der Punkt am Zahnrad bedeutet heute nur "Neustart nach Update steht aus"; die Störung eines Dienstes zeigt die Status-App (Pille "Störung", Punkt am Launcher-Knopf), nicht die Einstellungen.
- (Die Ansicht-Reiter folgten in 2.87.0.)

## Stand (2.84.0, Knopf "HA-Seite der Integration öffnen")

- Wunsch des Nutzers (Screenshot Popup): neben "HA-Geräteseite öffnen" ein Knopf im gleichen Stil, der die HA-Seite der Integration des Geräts öffnet. `device-panel.js`: Action `open-integration` (`/config/integrations/integration/<domain>`, Domain aus `d.integration.domain`, nur `[a-z0-9_]`), schliesst über `_requestCloseDevice` (fragt bei Entwurf nach). Ohne Integration kein Knopf. Beschriftung (auf Wunsch kurz, ein Schema, beide Knöpfe auf einer Zeile auch auf dem Handy): "Gerät in HA öffnen" / "Integration in HA öffnen" (EN "Open device in HA" / "Open integration in HA"), `.q-t` mit Auslassungspunkten erst unter etwa 350 px. Pfad der Seite nach dem HA-Frontend, nicht in einer echten HA-Instanz geprüft.
- (view-v3 ist in 2.87.0 umgesetzt, mit "Speichern".)

## Stand (2.83.0, Gerätetyp "Display")

- Wunsch des Nutzers (Screenshot Büro Display, Typ "Sonstiges"): die Typen kommen vom Panel (`const.DEVICE_TYPES`, Erkennung in `devices.device_type`), nicht von HA. Neu: "display" nach "media" (Backend, `TYPE_ORDER`/`TYPE_ICONS`/`typeDisplay` im Panel, `strings.json` + Übersetzungen, Simulator). Ohne automatische Erkennung (ESPHome-Displays haben `number`/`select`/`light`/`switch`, kein sicheres Merkmal); Wahl von Hand am Gerät oder pro Integration. Tests: `test_translations` (Panel gleich Backend), `test_type_integration`.
- Ebenfalls in 2.83.0 (Wunsch des Nutzers, Screenshot der Kachel "Gerade ausgefallen" mit "Keine Warnungen" darunter, Entscheid: Zeile ausblenden): `_heroHtml` zeigt `warnLine` in der Ausfall-Kachel nur noch mit Warnungen; bei allen Geräten online bleibt "Keine Warnungen". Grund: `devWarn` zählt nur Geräte, die online sind.

## Stand (2.82.0, Link zum Gerät kopieren)

- Wunsch des Nutzers (Screenshot Reiter Entitäten): ganz unten ein kopierbarer Link, der direkt zu dieser Geräteansicht führt, automatisch zusammengesetzt. Entscheide: nur im Reiter Entitäten, Adresse des Browsers; Frage, ob es in der App geht: zusätzlich "App-Link kopieren". Keine Mockups (Aufbau wie die Entitätenliste).
- `device-panel.js`: `_deviceLink(id, kind)` (web: `top.location.origin` + `/device-panel?device=<id>`, app: `homeassistant://navigate/...`), `_deviceLinksHtml(d)` am Ende des Reiters "ent", `_copyLink` (Action `copy-link`, `_copyText`, Häkchen). Klasse `dl-row`/`dl-list` (nicht `lnk`: die gibt es schon als Link-Knopf). Die URL wird bei jedem Zeichnen und beim Kopieren neu gebildet.
- Nicht geprüft: ob die Companion-App den App-Link öffnet (nur nach Dokumentation aufgebaut) und ob ein https-Link in der App oder im Browser aufgeht; Letzteres hängt vom Handy ab.
- Suite `devlink` (Abschnitt, Adressen, Zwischenablage, Tastatur, Deep-Link öffnet dasselbe Gerät).

## Stand (2.81.0, Knopf "Home Assistant neu starten" im Launcher)

- Wunsch des Nutzers (Screenshot des Launchers): oben ein Neustart-Knopf mit Bestätigung. Entscheide des Nutzers: Platz links neben "Bearbeiten", eigenes Rückfragefenster im Panel-Stil, nur Administratoren. Keine Mockups (Aufbau von Nutzer benannt, Knopf wie `.ap-x`).
- `apps.js`: `.ap-pw` in der Kopfzeile (nur `_admin()` und nicht im Bearbeiten-Modus), `data-ap="restart"` fragt über `host._askConfirm`; `device-panel.js`: `_askDiscard` ist jetzt ein Sonderfall von `_askConfirm(keys, onYes)` (dasselbe Fenster `discard-dlg`, Fokus auf der sicheren Antwort), `_restartHa()` ruft `homeassistant.restart` über `_callService`; Verbindungsabbruch ist kein Fehler (`isConnectionError`), Ablehnung durch HA erscheint als Snack. Das Recht prüft HA (`async_register_admin_service`), das Panel blendet den Knopf nur aus. Die Einstellungen haben weiter ihren eigenen Neustart-Knopf mit `window.confirm` (Versionszeile), unverändert.
- Suite `restart` (Rückfrage, Abbrechen, Escape, Bestätigen genau ein Aufruf, Fehler, Verbindungsabbruch, Bearbeiten-Modus, Nicht-Administrator).

## Stand (2.80.0, Routinen setzen Zahlen und Auswahlen, 45-s-Zeitlimit)

- Wunsch des Nutzers (Display mit `number.*_uhr_helligkeit`): Routinen sollen `number` und `select` setzen, beides auch im Reiter "Schalter"; hängende Befehle enden nach fest 45 s, ohne Einstellung. Entscheidungen des Nutzers, keine Mockups. Kein `button`.
- Backend (`routines.py`): SERVICES `number.set_value`/`select.select_option`, Aktion `set` (Optionen `value` bzw. `option`, geprüft in `clean_options`/`validate_options` gegen `option_specs`), Zurück nur `restore` (`can_back`, `restore_calls` für number/select), `CALL_TIMEOUT_S = 45` um jeden Dienstaufruf (`asyncio.timeout`; Grund `timeout`). HA führt den abgebrochenen Dienst weiter aus. Texte in `push.py` (`routine_text_set`, `routine_res_set`, `routine_reason_timeout`).
- Panel: `routines.js` (`initSet`, `setValid`, `setValueHtml`, Handler `setnum`/`setopt`), `routine-trigger.js` (Hinweis statt Zurück-Reiter), `DOMAIN_EMOJI` mit number/select (Reiter "Schalter" listet sie über dieses Verzeichnis). Suiten `routineset`, `switchesnum`; Simulator prüft `set`.
- Fehler aus Video des Nutzers (Status-App, Reiterkapsel springt hin und her): `_initSeg` startete bei einem Neuzeichnen innerhalb von 500 ms wieder am ursprünglichen Ausgang. Jetzt wird die Lage der fahrenden Kapsel Bild für Bild mitgeschrieben (`live`) und das Neuzeichnen setzt dort an. Suite `segjump` (alt: 5 Rückschritte, neu: 0).
- Risiko: Geräte mit sehr vielen number-Entitäten (ESPHome-Display) füllen den Reiter "Schalter" (Konfig-Kategorie steht am Ende).

## Stand (2.79.0, "Alle Routinen pausieren" im Fenster "Routinen")

- Wunsch des Nutzers (Screenshot des Fensters, Satz abgebrochen: "Ganz oben am besten:"): die Einstellung "Alle Routinen pausieren" auch in der Routinen-Übersicht spiegeln, ganz oben. Umgesetzt als Schalter über dem Hinweis (`routines.js` `pauseHtml`, nur im Fenster, `all.dlg`), mit Warnhinweis bei Pause; sofort gespeichert (`set_options` `routines_pause`, `device-panel.js` `_rtAllPause`), kein Entwurf. Der Nutzer hat nur "ganz oben" gesagt: die Gestalt (Schalterzeile mit Satz) ist meine Wahl nach dem Muster der Einstellungen, keine Mockups.
- Backend: `ws_routine_list` liefert `paused` (`options_api.effective`). Test in `test_routines`, Suite `routineall` (Reihenfolge, sofort gespeichert, Neuöffnen, Fehlerfall). Simulator `routine_list` mit `paused`.
- Fehler dabei gefunden: der verzögerte "close"-Hörer von `dialog.rtall-dlg` (wie schon bei `mgall-dlg`) löschte den Stand eines inzwischen neu geöffneten Fensters; er löscht nur noch bei geschlossenem Fenster.

## Stand (2.78.0, Abweichungen am Ende der Reiter Laden und Empfang)

- Wunsch des Nutzers (Screenshots Laden und Batterie): im Reiter Laden sieht man nicht, auf welchen Geräten ein Override besteht; einheitlich "immer am Schluss ein Abschnitt Abweichungen pro Integration und Gerät" (Ausnahme Neue Geräte). Keine Mockups: der Aufbau ist der des Reiters Batterie.
- Bestand vorher: Ausfall (Kasten + `offline` + `notify`) und Batterie hatten ihn, Neu nur den Kasten (es gibt keine Werte pro Gerät), Empfang nur die Geräteliste ohne Kasten, Laden nichts. Jetzt: `_integDiffBox(d, "charge" | "sig")` (`_integItems` liefert `chg`), `_overridesHtml("charge")`, Laden ruft beides am Ende auf (auch bei ausgeschalteter Lademeldung, nach der Liste "Pro Integration"), Empfang den Kasten vor der Geräteliste. Updates unverändert: die Listen dort (`updates_exclude`/`updates_include`) sind die Einstellung selbst, keine Werte pro Gerät.
- Backend: `devices.py` `CHARGE_SETTING_KEYS`, `async_device_overrides` liefert `charge` (je Gerät ein Wörterbuch `on/full/rise/stall/stop/live`), `async_reset_device_settings(..., charge)` nimmt alle sechs Schlüssel zurück und zählt je Gerät einmal; WebSocket `reset_device_settings` hat `charge`. Panel: `st.resets.charge`, `reset_charge` in `MON_TAB_KEYS.charge` und `SUB_TAB_KEYS.devset`, `_chargeOwnText`, Zeilenklasse `.ovr-row.long` (Wert unter dem Namen), Liste auch unter Geräte-Einstellungen und im Detail einer Integration, Übersicht zählt `overrides.charge`.
- Tests: neue Suite `chargediff-e2e`, `test_overrides` (neuer Test, `charge` in den Antworten), `test_availability`, Simulator (`overrides().charge`, Reset).

## Stand (2.77.0, Mindestdauer je Art, Empfänger als eigener Abschnitt)

- Wunsch des Nutzers: je Position (CPU, RAM, Festplatte) eine eigene Mindestdauer, "die Anforderungen sind ganz unterschiedlich". Optionen `status_cpu_minutes`, `status_ram_minutes`, `status_disk_minutes` (1 bis 60, Standard 3, `const.py` `INT_RANGES`); `status.py` `LOAD_KINDS` trägt als dritten Wert den Schlüssel, `_check_load` liest `hold` je Art. Die gemeinsame `status_load_minutes` (2.74.0, mit 2.75.0 veröffentlicht) entfällt; `__init__._migrate_options` übernimmt sie beim Start einmal für alle drei Arten (`setdefault`, eine schon gesetzte eigene bleibt) und löscht sie (`LEGACY_STATUS_LOAD_MINUTES`).
- Panel: `status-ui.js` `minutesKey(kind)`, `minutesBad(kind)`; je Art eine zweite Zeile `.opt-line.st-min` im selben Block (Kästchen rechtsbündig mit dem der Grenze, `st-pad`), `data-st-minutes="<kind>"`. Der Hinweis `stLoadShort` ist ein fester Text ohne Zahl.
- Empfänger: Antwort des Nutzers "oke das passt" auf die Empfehlung: eigener Abschnitt `stTargetTitle` "Empfänger der Meldungen" ganz oben (`configHtml`), darunter "Meldung bei Stillstand" nur mit dem Schalter. Keine Backend-Änderung.
- Geräte ohne aktivierte Entität (zum Beispiel reiner Bluetooth-Proxy): Antwort "wir lassen es so", keine Änderung und kein README-Hinweis.
- Tests: `statusload-e2e` (je Art Mindestdauer, Fehler im Block, Speichern von drei Werten, Reihenfolge der Abschnitte), `test_status` (je Art, Migration), `test_update_check`, Simulator.

## Stand (2.76.0, Status-App nicht mehr ausblendbar)

- Wunsch des Nutzers (Screenshot der Bearbeiten-Liste): Status wie das Protokoll mit Schloss statt Auge, weil dort die Einstellungen der Meldungen liegen; verschieben und als Favorit geht weiter. Routinen und Magic Push bleiben ausblendbar, standardmässig sichtbar. `apps.js`: `status` mit `locked: true` (`isHidden` ignoriert die Angabe in `hidden`, ein früher Ausgeblendeter ist wieder da); Hinweis am Schloss je App `appsLocked_<id>` (`appsLocked_log`, `appsLocked_status`). Test in `launcher-e2e`.
- Der Screenshot des Nutzers zeigte noch "Läuft das Panel?" unter Status: das ist der Stand vor 2.74.0 (zwischengespeicherte Seite, die Unterzeile entfällt seit 2.74.0).

## Stand (2.75.0, Magic Push als eigene App mit eigenem Fenster)

- Wunsch des Nutzers (Screenshot der Einstellungen, Reiter "Magic Push"): der ganze Teil raus aus den Einstellungen, eigene App wie Protokoll oder Status, mit eigenem, eigenständigem Pop-up wie bei den Routinen ("sind keine Einstellungen"). Keine Mockups: der Nutzer nannte das Muster selbst (Fenster "Alle Routinen").
- Neu `dialog.mgall-dlg` in `device-panel.js`: `_openMagicAll/_closeMagicAll/_renderMagicAllFrame/_renderMagicAll/_loadMagicAll/_bindMagicAll/_magicAllAction/_mgAllStale`, Stand `this._mgAll` (`dlg: true`, `query`), Rumpf `[data-mga-body]`, Aktionen `data-mga="magic-…"`, Suche `data-lsearch="magic"` mit `data-mga-clear`, Schliessen `data-mga-close`. Der "close"-Hörer setzt `_mgAll` nur zurück, wenn das Fenster nicht schon wieder offen ist (das Ereignis kommt verzögert). `magic-push.js` `overviewHtml` und Verwandte lesen die Suche aus `all.query`; `standalone` meldet Fehler an `host._mgAll`. App `magic` in `apps.js` ruft `_openMagicAll()`. Nach dem Schliessen eines Geräte-Popups lädt `_loadMagicAll()` (ohne Wirkung, wenn das Fenster zu ist).
- Aus den Einstellungen entfernt: Reiter `magic` (`MON_TAB_KEYS`, Reiterliste, `_monMagicHtml`), `st.magicAll`, Suche `search.magic`, Hörer. Die Reiterleiste hat acht Reiter (Desktop vier Spalten, Handy ebenfalls vier, siehe `styles.js` `nth-child(8)`). `_openSettings(tab)` behält den Parameter, nichts ruft ihn mehr mit einem Reiter auf. CSS: `mgall-dlg` überall neben `rtall-dlg`.
- Tests: `magicall-e2e` neu auf das Fenster (acht Reiter in den Einstellungen, Fenster ohne Plus, übrige Prüfungen wie zuvor), `launcher-e2e` (Magic Push öffnet das Fenster). `readme-shots.mjs` nimmt `magic-all` statt `settings-magic` auf. In dieser Sitzung lief Chromium nur mit `CHROMIUM_PATH=/opt/pw-browsers/chromium-1194/chrome-linux/chrome`.
- Offen, vom Nutzer zu entscheiden: Empfänger der Status-Meldungen (Empfehlung: eigener Abschnitt "Empfänger der Meldungen" oben, ohne Backend-Änderung); Geräte ohne aktivierte Entität (zum Beispiel reiner Bluetooth-Proxy) werden nicht gelistet (Hinweis in die README oder Anzeige "nicht überwachbar").

## Stand (2.74.0, Korrekturen aus dem Prüfbericht)

- Prüfbericht (gesamtes Repository) und Freigabe des Nutzers: W1 `routines.py` `_async_process` misst die Verspätung ab dem Start der Verarbeitung (`queued`), nicht erst nach der Sperre (kein Zeitlimit um den Schaltbefehl, Entscheid des Nutzers); W2 doppelter Schlüssel `integNone` (Liste: `integNoneList`); W3 `status.py` Uhrzeit mit `dt_util.now()`. Push: `push.async_push` wiederholt bei vorübergehenden Fehlern einmal mit denselben Zusatzdaten (`RETRY_DELAY_S`), nur bei `_REJECTED` (Prüffehler) gleich ohne. Status-Fenster fragt nicht ab, solange das Dokument verdeckt ist. `pytest.ini`: `error::DeprecationWarning:custom_components`. Entfernt: 14 ungenutzte Texte (u. a. `app_status_sub`: die Bearbeiten-Liste im Launcher zeigt bei "Status" keine Unterzeile), `level_of`, `recent`, `LIST_OPTIONS`, `CATEGORIES`, `WS_TYPE_LIST_DEVICES`, `ROUTINES_CATCH_UP_CHOICES`, `DOMAINS`. Danach auf Wunsch des Nutzers (Protokoll: CPU-Meldungen, aber 100-%-Spitze nicht auf der Kurve): `system_stats.thin_peaks` (je Abschnitt der höchste Wert statt Mittel, nur CPU/RAM; `thin` mittelte, "Spitze" nahm Rohwerte) und Option `status_load_minutes` (1 bis 60, Standard 3; Zahl der Prüfungen in Folge, ersetzt die feste `LOAD_HOLD`; eine Zeile "Mindestdauer" in `loadHtml`, `MINUTES_KEY`, `intBad`). Bewusst nicht gemacht (Empfehlung "Lassen"): teilweise gescheitertes Einrichten, Favicon-Abruf im eigenen Netz; optional offen: Lint-Kleinigkeiten (`asyncio.TimeoutError`, `zip` ohne `strict`). Tests: `tests/test_audit_fixes.py` (7), Suite `launcher` (Unterzeile).

## Stand (2.74.0, "Ausführen" im Fenster "Alle Routinen")

- Wunsch des Nutzers (Screenshot der Übersicht): pro Routine "Ausführen". Seit 2.24.1 war es dort bewusst weggelassen; jetzt `routines.js` `overviewCardHtml` immer mit `routine-run`, im Fenster `data-rta`. `device-panel.js` `_rtAllRun` (wie `_rtAllToggle`): `routine_run`, Ergebnis als `all.ran = {id, ok, text}` in der Karte (`[data-rt-ran]`, `.rt-ran`), weil oben in der langen Liste nicht sichtbar; jede andere Aktion setzt `all.ran` zurück; `all.busy` sperrt doppelte Klicks. Handy: `.mg-acts .linkbtn` 7 px seitlich, Herz 10 px Abstand (gemessen: vier Knöpfe auf 390 px DE in einer Zeile, Abstand Löschen-Herz 12 px wie vom Test verlangt). Tests: Suite `routineall` (144).

## Stand (2.73.0, Status-App mit drei Reitern Dienste/System/Einstellungen)

- Vorschlag des Nutzers, von mir bestätigt: erster Reiter `services` (Teile, `zoneHtml`), zweiter `system` (Kurven, `systemHtml` ohne Überschrift), dritter `settings`. `STATE_TABS` in `status-ui.js`; `open(tab)` setzt den Reiter nur beim frischen Öffnen (sonst bleibt er). Systemwerte (`loadSystem`) nur bei `system` und `settings` (beim Reiterwechsel, beim Öffnen und im 60-s-Takt); `settings` braucht sie für Kandidaten und Quelle. Deep-Link `?app=status&tab=system` (`push.panel_url(app, tab)`, `_deepLink` in `device-panel.js`): die Meldung bei hoher Auslastung in `status.py` nutzt es, die bei Stillstand nicht. Offene Idee, nicht umgesetzt: ein Punkt am Reiter "System", wenn eine Grenze überschritten ist (heute zeigt der erste Reiter und der rote Punkt am Launcher nur die Dienste). Tests: `statustabs` (92), `statussystem` (148, öffnet mit Reiter "System"), `deeplink` (48, neu: `tab=system`), `test_status` (Link).
- Die Zeile "Läuft das Panel?" unter dem Titel entfällt (Wunsch des Nutzers, passt nicht mehr): `stSub` gestrichen, Titel im Kopf mittig zum Symbol (`dialog.status-dlg .dlg-title` in `styles.js`). Die Kachel im Launcher trägt den Satz noch (`app_status_sub`), bewusst nicht geändert.

## Stand (2.72.0, Status-App mit Reitern Zustand/Einstellungen und Speichern)

- Wunsch des Nutzers: alle Einstellungen der Status-App (Meldung bei Stillstand, bei hoher Auslastung, Quelle der Werte) in einen zweiten Reiter "Einstellungen", dort immer mit Speichern. Keine Mockups (Nutzer hat Aufbau und Reiter selbst genannt; das Muster ist das des Panel-Fensters Einstellungen: Zähler, Speichern, Schliessen). `status-ui.js`: `this.draft` (nur geänderte Optionen, Grenzen als getippter Text), `val(key)`, `setDraft`, `limitBad`, `saveAll` (ein `set_options`, danach `load` und `loadSystem`), `guard` (Rückfrage über `host._askDiscard` bei Schliessen/Esc/Seite "System Monitor"), `renderFoot` (eigenes `[data-st-foot]` unter dem Körper, damit Tippen in einer Grenze die Leiste nachführt, ohne das Feld neu zu zeichnen), `tabsHtml` (`.sub-tabs`, `data-st-tab`, `_initSeg`-Schlüssel `st-tab`, Punkt `chg` am Reiter Einstellungen im Reiter Zustand). Reiter beim frischen Öffnen immer "Zustand". Nicht gespeichert wird beim Schliessen nichts. Tests: Suite `statustabs` (84, neu); `status`, `statusload`, `statussystem` angepasst (Entwurf, dann Speichern).

## Stand (2.71.0, Meldung bei hoher Auslastung, Pille am Launcher)

- Wunsch des Nutzers: Push bei hoher CPU/RAM/Festplatte, Grenze frei, Standard 99 % und an. `status.py`: `_check_load` (jede Minute im Takt des Wächters), `LOAD_HOLD` 3 Prüfungen über der Grenze, `LOAD_CLEAR` 2 darunter, `LOAD_MARGIN` 2 Punkte; `_async_notify_load` mit tag `device_panel_status_load_<art>` (Entwarnung ersetzt), Ziel wie die Stillstandsmeldung (`notify_target(opts, "status")`), Link `?app=status`. Wert über `system_stats.current_percent` (gleicher Sensor wie die Karte, Gigabyte mit Gesamtgrösse in Prozent). Optionen `status_<art>_alert` (bool, True) und `status_<art>_limit` (int 99, Bereich 1 bis 100 in `INT_RANGES.update` in `const.py`). Panel: `loadHtml()` in `status-ui.js` (Eingabe `.opt-input` mit Prozent, Schalter, Fehler am Feld, `saveLimit`; `render(force)` wegen des Fokus). Nicht persistiert: eine offene Meldung wird nach HA-Neustart erneut gesendet. Tests: fünf in `tests/test_status.py`, Suite `statusload` (32).
- Pille "Debug"/"Störung" an der Launcher-Kachel (Screenshot des Nutzers): `.ap-badge` oben mittig, Kachel oben 18 px Polster (`styles.js`); Prüfung in Suite `status` (Geometrie: Pille endet über dem Symbol).

## Stand (2.70.1, Einschalten mit Rückfrage, "pending", Verlauf bleibt)

- Nutzer drückte "Sensoren einschalten", obwohl schon Werte da waren: die Karte meldete danach "existiert nicht mehr" (neuer Sensor ohne Zustand bis zum Neuladen der Integration, 30 s `RELOAD_AFTER_UPDATE_DELAY` in `config_entries.py` geprüft) und die Kurve war leer (Prozent-Sensor hat erst ab jetzt Werte). Behoben: `auto_entity` bevorzugt Sensoren mit Zustand; `pending`/`off`/`missing` getrennt (`missing` nur ohne Registry-Eintrag); `_longer_history` rechnet den längeren Verlauf von "belegt" in Prozent um; im Panel Rückfrage `data-st-enable-ask` → `data-st-enable` mit Liste, Folgen und Rückgängig-Hinweis. Tests: `test_freshly_enabled_sensor_does_not_replace_a_working_one`, `test_new_percent_sensor_keeps_the_longer_history_of_used`, `test_own_choice_switched_off_in_ha_is_reported`; Suite `statussystem` (132).

## Stand (2.70.0, System-Sensoren finden, Auswahl mit Suche, Zeitstrahl)

- Befund vom Nutzer (Screenshot, Entitäten `sensor.system_monitor_arbeitsspeicherauslastung`, `sensor.system_monitor_belegter_massenspeicher`): CPU und RAM wurden gefunden, die Festplatte nicht, weil System Monitor "Massenspeicher-Auslastung" (Prozent) ausgeschaltet anlegt und nur "belegt" (GiB) an war; die Auswahl zeigte die Sensoren nicht (Liste bei 200 abgeschnitten, nur Prozent-Sensoren). Im HA-Quellcode geprüft: alle System-Monitor-Sensoren sind standardmässig aus (`legacy_enabled`), Namen sind übersetzt (unique_id ist der Schlüssel: `disk_use_percent`, `disk_use`, `disk_free`, Anhang = Pfad).
- `system_stats.py` neu geschrieben: Quellen mit Ausschlussanfang, `disk_group`, `_total_of` (belegt + frei bzw. Supervisor "gesamt"), Modus `percent` (auch aus Gigabyte gerechnet, `_percent_of`) oder `absolute` (`_plain`, `axis_max` aus `_axis_max`), `disabled_sources`, WebSocket `status_system_enable`, `integrations`. Auswahl: `candidates` mit `unit` und `pref` (naheliegende zuerst).
- Panel `status-ui.js`: Auswahl mit Suchfeld (`data-st-pick`, `data-st-pickq`, `data-st-choose`, Muster der Suchfelder mit `_fieldClearHtml`), höchstens 60 Einträge (`PICK_MAX`), Knopf "Sensoren einschalten" (`data-st-enable`), "System Monitor hinzufügen" (`data-st-add`, `host._navigate`), Zeitstrahl über `host._ticks` (Modi 24h, 30d, 180d, 365d). Tests: `test_system_stats.py` (16), Suite `statussystem` (120).
- Offen/Annahme: nach dem Einschalten lädt HA die Integration nach etwa 30 Sekunden neu (`RELOAD_AFTER_UPDATE_DELAY`); die App fragt nach 45 Sekunden nochmals. Nicht an einer echten Instanz geprüft.

## Stand (2.69.0, Festplatte auch in Gigabyte)

- Wunsch des Nutzers: Prozent und Gigabyte. `system_stats.disk_size`: aus dem Prozent-Sensor von System Monitor (unique_id `disk_use_percent<Anhang>`) die Sensoren `disk_use<Anhang>` und `disk_free<Anhang>` (gleiche Platte, im HA-Quellcode geprüft, Einheit GiB); gesamt = belegt + frei; ab 1024 GiB TiB. Fehlen sie, deaktiviert oder fremder Sensor: `size` None, das Panel zeigt Prozent und einen Hinweis. Panel: `[data-st-size]` in `metricHtml`. Hinweis zur Einheit: GiB (1024³), nicht GB (1000³), so wie HA sie meldet. Tests: `test_disk_size_in_gigabytes`, `test_status_system_carries_the_disk_size`, Suite `statussystem` (60). 2.68.0 ist veröffentlicht (Tag `v2.68.0`).

## Stand (2.68.0, Status-App: System-Grafiken)

- Wunsch des Nutzers: kleine Grafiken von HA im Status, CPU und RAM 24 Std., Festplatte mit 24 Std./30 Tage/6 Monate/1 Jahr. Quelle weiss der Nutzer nicht: automatisch + Auswahl in der App. `system_stats.py`: `auto_entity` (Registry: Plattform `systemmonitor` mit unique_id `processor_use` / `memory_use_percent` / `disk_use_percent`, sonst `hassio` `home_assistant_core_cpu_percent` / `_memory_percent`, geprüft im HA-Quellcode: System Monitor `slugify(key_argument)`, hassio `home_assistant_core_{key}`), `candidates` (Sensoren in % ohne Geräteklasse, mit state_class), Kurven über `battery_history._history/_statistics/held/thin` (ab 30 Tagen Statistik, ab 180 Tagen Tagesmittel). WebSocket `device_panel/status_system` (`range`), Optionen `status_cpu_entity|ram|disk` (leer = automatisch, in `options_api` validiert). Panel: Abschnitt "System" in `status-ui.js` (`metricHtml`, `plotHtml`, `sourceHtml`, Reiterleiste `data-st-range` mit Schlüssel `st-range` in `_initSeg`), alle 60 Sekunden neu. Nicht prüfbar ohne echte Instanz: ob "System Monitor" die Entitäten bei dir anlegt (Disk-Sensor ist je nach Version standardmässig aus).
- Simulator: `status_system` (erfundene Kurven), `__systemNone`, `__systemNoStats`, `__systemFails`. Tests: `tests/test_system_stats.py` (5), Suite `statussystem` (52).
- 2.67.0 hat keinen Tag und ist übersprungen ("Nicht veröffentlicht").

## Stand (2.67.0, keine zweite Auswahl nach Szene oder Gruppe)

- Wunsch des Nutzers (Screenshots: Seite "Was" zeigte die Liste der Szenen/Gruppen noch einmal): `chosenWhat()` in `routines.js` liefert die auf Seite 1 gewählte Szene/Gruppe (nur Anlegen aus dem Fenster aller Routinen, `w.pick && w.pickEnt`). Szene: `steps()` lässt Schritt 1 weg (Seite "Wann" folgt direkt, vier Seiten). Gruppe: Seite 1 zeigt nur die Aktion (Titel `rtQ_1_fixed`, Name `rtStepName_1_fixed`), keine Liste. Beim Bearbeiten (`w.pick` false) bleibt die Liste, der Bearbeiten-Assistent startet bei "Wann". Suiten `routinescene` (80), `searchclear` (Liste per `wiz.pickEnt = ""`).

## Stand (2.66.0, eine Liste mit Filter und Pille; Statusmeldung öffnet die Status-App)

- Wunsch des Nutzers: alle Objekte direkt anzeigen, Filter oben oder Pille. Gebaut: beides. `pickRows()` in `routines.js` liefert Geräte, Gruppen, Szenen einzeln (`kind`); Filterleiste `data-rt="dev-kind"` (Reiterleiste `.sub-tabs`, Zahlen wie im Fenster aller Routinen, nur wenn es Szenen oder Gruppen ohne Gerät gibt); Pille `.mg-kind` (Szene primär, Gruppe grün) statt "N Entitäten". Die Sammelzeilen und `ITEM_ROWS_MAX` (2.65.0) sind weg. Kein Mockup vorab: der Nutzer hatte beide Varianten genannt, Screenshots `tests/panel/output/routinescene-*-0.png`; bei Änderungswunsch Variante anpassen.
- Statusmeldung: `push.panel_url(app="status")` → `/device-panel?app=status`; `_deepLink` in `device-panel.js` öffnet `this._status.open()` (nur Administratoren) und entfernt den Parameter. Test `test_push_opens_the_status_app`, Suite `deeplink`.
- 2.65.0 ist veröffentlicht (Tag `v2.65.0`).

## Stand (2.65.0, Szenen und Gruppen direkt in der Suche des Routinen-Assistenten)

- Wunsch des Nutzers (Screenshot: Suche "grupp" fand nur den Sammeleintrag "Gruppen"): niemand soll die Wörter "Szene" oder "Gruppe" suchen müssen; jede Szene, Gruppe und jeder Helfer soll über den eigenen Namen direkt gefunden werden. `routines.switchable_devices` liefert bei den Sammelstellen `items` [{id, name}] (Name wie auf der Seite "Was", `entity_label`). `devsHtml` in `routines.js`: mit Suchtext je Treffer eine eigene Zeile (`data-id` = Sammelstelle, `data-ent` = Entität, rechts die Art "Szene"/"Gruppe"), höchstens `ITEM_ROWS_MAX` (40) mit Hinweis `rtMoreResults`; ohne Suchtext nur die beiden Sammelzeilen. `w.pickEnt` + `preselect()` setzen die Entität und die Aktion beim "Weiter" (wie das Antippen auf "Was"). Reiter (Geräte/Gruppen/Szenen) bewusst nicht gebaut: der Nutzer wollte lieber die direkte Suche. 2.64.0 ist veröffentlicht (Tag `v2.64.0`), 2.65.0 folgt direkt. Suite `routinescene` (72), Test `test_holders_in_listing_and_websocket`, `test_group_helper_is_found_and_searchable`.

## Stand (2.64.0, Einstellungen prüfen beim Öffnen auf eine neue Version)

- Wunsch des Nutzers: Bei jedem Öffnen der Einstellungen wird frisch nach einer neuen Version gesucht. `_openSettings` ruft `_loadVersion(true, { open: true })` (nicht, wenn gerade `installing` oder `restarting`): `force` umgeht den 6-Stunden-Zwischenspeicher
  (`CACHE_SECONDS`), der Server begrenzt weiter auf einmal pro Minute (`FORCE_MIN_SECONDS`); `open` lädt HACS nicht von sich aus neu (`_refreshHacs` nur auf Knopfdruck) und verwirft `installError` nicht. Das automatische Nachladen von HACS läuft einmal je neu gefundener Version
  (`v.hacsRefreshedFor`, vorher ein Schalter für die ganze Sitzung). Suite `version`: neuer Block 0 (80 Prüfungen). Zwei GitHub-Abfragen je Prüfung (Release und Vorabversionen) bei 60 pro Stunde ohne Anmeldung: Fehler "rate_limit" wird bereits angezeigt.
- Fehler "HTTP 404" im Fenster Release Notes: `update_check.async_release_notes` baute den Tag fest als `v{Version}`; der Nutzer legt Releases teils ohne "v" an (2.63.0). Jetzt werden beide Schreibweisen versucht (Rohdateien CHANGELOG(.de).md und Release-Text). Test `test_tag_without_v_prefix`. Tag-Prüfung vor dem Push: immer Tags UND Releases, mit und ohne "v".

## Stand (2.63.0, Status: Neustart von Hand)

- Wunsch des Nutzers: Knopf "Neu starten" je Teil, kein automatischer Neustart (Risiko doppelter oder verlorener Routinenläufe, verdeckt die Ursache). `StatusWatch.async_restart(key)` in `status.py`: nur bei Teil nicht "ok" und nach `RESTART_COOLDOWN_S` (20 s); hält die Objekte an (rückwärts, sie schreiben ihren Stand),
  baut frische (`_build`; Ausfall-Überwachung = Protokoll und Melder zusammen, der Melder hängt am neuen Protokoll), startet sie und setzt sie in `hass.data` (`RESTART_DATA`). Gelingt der Start nicht, kommen die alten Objekte zurück (Protokolleintrag Fehler). `_restarted[key]` ist die neue Messgrundlage (`_base`), weil ein frisches Objekt noch keinen Takt hat.
  Routinen: der neue Manager holt Fälliges über `async_at_started`/Resync nach (Nachhol-Fenster), sonst "verpasst". WebSocket `device_panel/status_restart` (Administrator). Panel: Knopf und Rückfrage in `status-ui.js` (`ui.confirm`, `ui.busy`, `restart()`, Hinweis `st-flash`). Simulator: `status_restart`, `__statusRestartFails`, `__statusRestarts`.
  Tests: fünf neue in `tests/test_status.py`, Suite `status` (112 Prüfungen).
- X in allen Suchfeldern (Wunsch des Nutzers, überall gleich): `_fieldClearHtml("data-fc", "", text)` neben dem Feld in einem `<label>`; zwei Hörer auf dem Shadow-Root in `device-panel.js` (`input`: Sichtbarkeit; `click`: leeren, `input` auslösen, Fokus). Neue Suchfelder: `type="search"` im `label.list-search` mit diesem Knopf, kein eigener Handler. Suite `searchclear` (18).
- Offen: an einer echten HA-Instanz nicht erprobt (besonders der Neustart der Routinen mit laufenden Aufträgen).

## Stand (2.62.0, App "Status": Wächter für die Teile der Integration)

- Wunsch des Nutzers (Watchdog, Stufe 1 und 2; Stufe 3, externer Ping, bleibt zurückgestellt, bis klar ist, ob er Uptime Kuma oder Healthchecks.io nutzt). Mockups `docs/mockups/status-v1` (Variante A). Entscheide: Name "Status"; nur wenn der Nutzer die App selbst
  mit dem Herz anheftet, steht ein Knopf in der Kopfzeile; Empfänger als Auswahlliste wie bei den Reitern (nicht als Reiterknöpfe wie im Mockup); Punkte: rot = Störung, orange = Debug, am Launcher-Knopf oder, wenn die App angeheftet ist, an ihrem eigenen Knopf (rot vor orange); Pille "Störung" im Launcher wie "Debug".
- Backend `status.py`: `StatusWatch` (Daten `DATA_STATUS`, als Letzter gestartet) prüft jede Minute (`CHECK_INTERVAL`). Teile mit Takt (`TICK_PARTS`: availability 30 s, battery, charge, signal je 60 s) setzen `last_tick` in ihrem Takt (je eine Zeile in `availability.py`, `battery.py`, `charge.py`, `signal_history.py`);
  `classify`: verspätet ab 4 × Takt (mindestens 120 s), steht ab 10 × Takt (mindestens 300 s). Routinen: `RoutineManager.overdue_s(now)` (fällig, aber nicht gelaufen), gemessen ab dem Start des Wächters. Magic Push, Neue Geräte, Updates (`LOADED_PARTS`) sind ereignisgesteuert: nur "geladen".
  Push erst, wenn ein Teil bei zwei Prüfungen hintereinander steht (`_suspect`, gegen Stocken von HA), einmal je Störung (`_alerted`), Entwarnung beim Wiederlaufen; Je Teil derselbe Tag (`device_panel_status_<teil>`): die Entwarnung ersetzt die Meldung. Optionen `status_notify` (bool, Standard an) und `notify_service_status` (Thema "status" in `NOTIFY_TOPICS`, leer = globales Ziel).
  `list_devices` trägt `debug` und `status` (Zahlen); WebSocket `device_panel/status_get` (Administrator). Tests: `tests/test_status.py` (10); die Fixtures von `test_outage_notify.py` und `test_updates.py` schalten `status_notify` aus, weil Tests mit grossen Zeitsprüngen sonst Wächter-Meldungen sehen.
- Panel: `status-ui.js` (`StatusUi`: Fenster `dialog.status-dlg`, Config oben mit `set_options`, Zustand aus `status_get`, alle 10 s neu), Stile `.st-*` und `status-dlg` neben jeder Regel von `rtall-dlg`; `apps.js`: App `status` (admin, `act: "status"`), `dotLevels`, `paintDots`, `_paintLauncherDot` (in `renderBar`), Pillen in `_badge`;
  `device-panel.js`: `_debugOn` und `_statusSum` aus `list_devices`. Simulator: `window.__statusStates` (je Teil "ok", "late", "down"), `__statusSnap`, `__statusSum`; Suite `status` (80 Prüfungen), `launcher` angepasst (Gruppe Device Panel hat drei Apps).
- Offen: nicht an einer echten HA-Instanz geprüft (Toleranzen der Takte, Verhalten nach Ruhezustand); Grenze bleibt, dass ein Stillstand von HA selbst nicht gemeldet werden kann.

## Stand (2.61.0, Routinen: Szenen und Gruppen)

- Wunsch des Nutzers: Beim Anlegen über "Alle Routinen" auch Szenen und Gruppen von Leuchten wählen; Titel "Gerät, Gruppe oder Szene?"; keine Skripte. Umsetzung: Sammelstellen statt Gerät, `device_id` = `@scenes` oder `@groups`
  (`HOLDERS` in `routines.py`; `_DEVICE_RE` lässt sie zu; `is_holder`, `in_holder`, `holder_entity_ids`, `log_device`). Szene = `SERVICES["scene"] = {"activate": ("scene", "turn_on")}`, Aktion `activate` (`ACTIONS`), ohne Gegenteil (`opposite` = None),
  also ohne Zurückschalten und ohne Optionen; Wort "activated" (Push `routine_text_activated`, Protokoll `routine_run_scene`, `routine_run_scene_manual`). Gruppe = schaltbare Entität (nicht Szene) ohne Gerät mit Liste in `entity_id` oder aus der Plattform "group" (`is_group_state`, auch unerreichbar), verhält sich wie die Lampe.
  Alle Szenen stehen bei "Szenen" (`in_holder`), auch die eines Geräts (Hue); sie stehen zusätzlich bei ihrem Gerät (`switchable_entities`). Die Suche in Schritt 0 trifft auch die Namen der Entitäten (`names` in `switchable_devices`), Schritt "Was" hat ab `ENT_SEARCH_MIN` Entitäten ein Suchfeld (`entsHtml`). Pro Sammelstelle keine Grenze von 20 (nur 200 insgesamt). `clean()` prüft bei Sammelstellen die Zugehörigkeit statt des Geräts; Push ohne Gerät öffnet das Panel ohne Gerät und ohne Integrationsbild;
  das Protokoll hat dort `device_id` None. `switchable_devices` hängt `{"id": "@scenes", "name": "", "entities": n, "holder": True}` an (nur wenn nicht leer); das Panel benennt sie (`rtHolderScenes`, `rtHolderGroups`).
  Panel (`routines.js`): `HOLDERS`, `isHolder`; Schritt 0 mit Emoji statt Gerätesymbol, Übersicht mit eigenen Karten nach den Geräten ohne "Gerät öffnen"; `routineEmoji("scene")` = 🎬, aber nicht in `DOMAIN_EMOJI` (der Reiter "Schalter" zeigt keine Szenen).
  Simulator: `HOLDER_ENTS` (`window.__noHolders` blendet sie aus). Tests: `tests/test_routines.py` (vier neue), Suite `routinescene` (48 Prüfungen), `routineadd` angepasst.
- Offen: nicht an einer echten HA-Instanz geprüft (Szenen ohne `unique_id`, Licht-Gruppen aus YAML). Gruppen der alten Art (`group.*`) werden nicht angeboten.

## Stand (2.60.0, App-Launcher als Vollbild auf dem Handy)

- Wunsch des Nutzers: `dialog.apps-dlg` bis 700 px vollflächig (`inset: 0`, ohne Rundung und `clip-path`), Kopf `.ap-head` 12/12/8/16 px, `.ap-x` 38 px: Kreuz 12 px vom oberen und rechten Rand wie bei den anderen Vollbild-Fenstern.
  Das Formular `dialog.app-dlg` bleibt ein Blatt, der Desktop ein Popover. Der Test "Tipp neben das Fenster" gilt nur noch am Desktop, am Handy schliesst das Kreuz.

## Stand (2.59.0, Routinen: eigene Zeit neben den Schnellwahlen)

- Wunsch des Nutzers: Bei den Zeiten des Assistenten, die nur Schnellwahlen hatten, steht ein Feld "oder eigene Zeit" mit Einheit (wie bei "Nach Dauer"/Zurückschalten, die es schon hatten). `routine-trigger.js`:
  Tabelle `FREE` (je Angabe `sel`, Wert im Entwurf, Feld im Entwurf `…Own`, Einheiten, Grenzen, Vorgabe): `hold` und `bhold` (Mindestens so lange erfüllt, Start und Zurück; Sek./Min./Std., 1 s bis `hold_max`),
  `pause` (Min./Std., unter 1 Min. = kleinste Schnellwahl nicht erlaubt, bis `pause_max`), `bmax` (Spätestens nach; Min./Std./Tage, `back_min` bis `back_max`). Methoden `freeHtml`, `freeError`, `pickFree`, `typeFree`
  (Tippen: Kapsel weg, Fehlerzone `ferr-<Schlüssel>` läuft mit; Feld geleert: Vorgabe, ganzes Neuzeichnen), `unitFree`, `freeOk`; `triggerValid`, `backValid`, `draftIncomplete` prüfen mit. `ownHtml` (routines.js) nimmt die Einheiten als Parameter.
  Der Server lässt weiter Pausen ab 10 s zu (`PAUSE_MIN`); die 1 Minute ist eine Grenze des Assistenten. Ein von Hand (API) gespeicherter Wert unter einer Minute steht beim Bearbeiten im Feld und wird als Fehler gezeigt.
  Suite `routinetrigger` (176 Prüfungen).

## Stand (2.58.0, Reiter "Schalter", Kreuz in Vollbild-Fenstern)

- Wunsch des Nutzers, Mockups `docs/mockups/switches-v1`, Entscheid: Variante C (kompakte Kacheln, drei Spalten), Emoji 🕹️ für Schalter und ⚡ für Routinen. Reiter `sw` an zweiter Stelle im Geräte-Popup
  (`device-panel.js`: `_switchEntities(d)` filtert `_detail.data.entities` nach `DOMAIN_EMOJI` aus `routines.js`, `_switchesHtml`), nur wenn das Gerät etwas Schaltbares hat; ist `sw` gewählt und das
  nächste Gerät hat nichts, gilt "Übersicht". Kachel = `<button class="sw-cell" data-dlg="more-info" data-entity=…>`: Der Tipp geht wie bei der Entitätenliste durch `_openMoreInfo`, es gibt keinen
  Schaltbefehl. "an" = Zustand in `SWITCH_ON`; Helligkeit (Lampe) und Position (Rollladen) aus den Attributen von `hass.states`. Simulator: `window.__detailExtra` ergänzt Entitäten je Gerät.
  Suite `switches` (52 Prüfungen).
- Schliessen-Knopf: in Einstellungen, Protokoll und "Alle Routinen" auf dem Handy 6 px höher (`margin-top: -6px`), damit er auf der Höhe des Zahnrad-Knopfs der Übersicht sitzt (12 px vom oberen Rand,
  im Nachbau gemessen); Launcher `.ap-x` bekommt nur den grauen Rand.
- Offene Frage des Nutzers (nicht gebaut): Langer Druck auf eine Kachel. Stand: Tipp = Bedienung von HA, nichts schaltet. Möglich wären Tipp = Umschalten und langer Druck = Bedienung (wie HA-Kacheln),
  was aber das versehentliche Schalten von Schloss und Rollladen erlaubt.

## Stand (2.57.0, Emoji und Text in den Reitern auf dem Desktop, Blitz für Routinen)

- Wunsch des Nutzers: Das Emoji der Reiter im Geräte-Popup steht jetzt in jeder Breite (`.dev-tabs .sub-tab[data-tab=…]::before`), auf dem Desktop vor der Beschriftung, auf dem Handy wie
  bisher nur das Symbol (die Beschriftung nur am gewählten Reiter). Zweizeilige Reiter sind auf dem Desktop ein Raster (Emoji über beide Zeilen). Routinen: ⚡ als Reiter-Emoji, Symbol `flash`
  (Kopfzeile, Launcher, Kopf des Fensters "Alle Routinen") und Titel der Push-Meldung "⚡ Routine: …". Das Symbol `timer` bleibt für die Marke "Ausgefallen nach" (Zeit) in Gebrauch.
- Offen: der Reiter "Schalter" (Mockups `docs/mockups/switches-v1`) ist noch nicht gebaut; der Nutzer hat nur den Blitz für Routinen gewählt, Schalter-Emoji und Anzeige (A/B/C) stehen aus.

## Stand (2.56.0, Kreuz, Herz und Plus wie die Knöpfe der Übersicht)

- Wunsch des Nutzers (Bild vom Handy): `.dlg-close`, `.dlg-fav` (und damit `.dlg-add`) tragen jetzt den Stil von `.gear-btn`: Rand `1px solid var(--dp-divider)`, Fläche `var(--dp-card)`, 42 px,
  auf dem Handy (bis 600 px) 38 px wie die Knöpfe der Kopfzeile. Auf dem Handy liegt das Kreuz 12 px vom rechten Rand, genau wie das Zahnrad (gemessen im Nachbau); auf dem Desktop
  sitzt das Fenster mittig, dort stimmt nur die Grösse. Kein neuer Test: `fav-e2e` prüft den Abstand Herz zum Kreuz (22 px), der gleich blieb.

## Stand (2.55.0, Timer heissen Routinen)

- Wunsch des Nutzers ("Wir nehmen Routinen", keine Überreste): Aus "Timer" wird "Routine", im Text und im Code. Dateien `routines.py`, `routines_ws.py`, `panel/routines.js`,
  `panel/routine-trigger.js`, Klassen `RoutineManager`/`RoutineUi`, WS `device_panel/routine_*` (Feld `routine_id`), CSS `.rt-*`, Attribute `data-rt`/`data-rta`, Texte `rt*`,
  Reiter-Id `routine`, Einstellungs-Abschnitt `routines`, Protokoll-Kategorie `routine`, Push-Tag `device_panel_routine_<id>`. Das Symbol war bis 2.56.0 `timer` (MDI),
  seit 2.57.0 ist Symbol, Reiter-Emoji und Titel der Meldung der Blitz (`flash`, ⚡).
- **Übernahme gespeicherter Daten (je einmal, bleibt im Code, bis die Version breit verteilt ist):** Speicherdatei `device_panel.timers` (Schlüssel `timers`) → `device_panel.routines`
  (`RoutineManager._async_load_stored`, `LEGACY_STORE_KEY`; die neue Datei gewinnt, die alte wird nur übernommen und gelöscht, wenn die neue fehlt); Optionen
  `timers_pause`/`timers_catch_up`/`timers_notify_error`/`notify_service_timers` (`const.RENAMED_OPTIONS`, `__init__._migrate_options` vor allem anderen in `async_setup_entry`);
  Benutzerdaten `device_panel_timer_stars` → `device_panel_routine_stars` (`_loadRtStars`, alter Eintrag wird auf `null` gesetzt) und die Launcher-App `timer` → `routine` in
  `sanitizeApps` (Favoriten, Ausgeblendetes, Reihenfolge). Tests: `test_routines.py` (3 am Ende), Suite `routinelegacy`, `launcher` (Bereinigen).
- Die alten Mockup-Ordner (`docs/mockups/timer-*`) und die Einträge im CHANGELOG bis 2.54.1 behalten den Namen "Timer": Sie beschreiben, was damals galt.
- Die deutschen Texte brauchten die Grammatik von Hand (die Routine, Mehrzahl Routinen, "sie" statt "er"); die Umbenennung selbst lief mit einem Skript, danach wurden die
  deutschen Sätze einzeln geprüft. Wer weitere Texte ergänzt: Reiter, Titel und Zahlen im Plural ("Routinen"), Einzelnes "Routine".

## Stand (2.54.1, Auslöser ohne Fehlermeldung beim Wechsel)

- Beim Wechsel auf "Durch einen Auslöser" fragte `fetchPreview` den Server ohne Bedingung, die Antwort "Bedingungen erwartet" stand als rote Meldung im Fenster. Jetzt überspringt `fetchPreview` die Anfrage, solange `draftIncomplete()` (`routine-trigger.js`: Bedingung fehlt, Wert leer, Zeitfenster ungültig, Zurück-Bedingung fehlt) gilt und leert `pv`/`pvError`. Suite `routinetrigger` prüft beides nach 900 ms.

## Stand (2.54.0, Routine: Auslöser und Zurückschalten per Zeit oder Auslöser)

- Wunsch des Nutzers, Mockups `docs/mockups/timer-trigger-v1`/`v2`, alles nach Empfehlung. **Backend** `routines.py`: `kind: "trigger"` mit `conditions` (Magic-Baum
  `{op, items[leaf|group]}`, wiederverwendet aus `magic.py`: `clean_conditions`, `eval_tree`, `leaf_met`, `condition_text`), `hold_s`, `window {from,to}`,
  `pause_s` (Standard 60, 10 bis 86400), `once_trigger`; Rückschalten `back_kind` (none/duration/time/trigger), `back_s`, `back_time`, `back_conditions`,
  `back_hold_s`, `back_max_s`, `back_mode`. Zustand im Arbeitsspeicher (`_met`, `_end_met`, `_holds`, ein Abo `async_track_state_change_event` über `_retrack`);
  Eintreten nur aus "nicht erfüllt" (`_init_met` setzt die Ausgangslage beim Start/Speichern). Auslösen über `rt["due"]=now` + `_async_process` (nutzt die
  vorhandene Retry-/Verpasst-Logik), Ende über `rt["revert_due"]=now`. Übersprungen wird mit `routine_skip_window`/`_pause`/`_busy` (`activity.py`).
  Sperre eigene Entität in `clean()`. Payload: `reverting`, `waiting_end`, `last_trigger`, `condition_text`, `back_condition_text`, `condition_entities`.
- **Panel**: neue Datei `routine-trigger.js` (per `import()` mit Cache-Buster in `routines.js`, Methoden per `Object.assign` an `RoutineUi`): Bedingungs-Editor,
  Seite "Wann" (Umschalter `whenmode`), Seite "Zurückschalten" (`BACK_STEP = 6`, in `steps()` nach "Wann", nur bei `opposite(action)`). Schreibzonen
  `winerr`, `csum-start/back`, `backsum` in `paintZones`. Wichtig: Das `change`-Ereignis von `c-value` zeichnet nicht neu (sonst ersetzt der Fokuswechsel
  den Knopf unter dem Zeiger und der Klick auf "+" geht verloren).
- Tests: `tests/test_routine_trigger.py` (21), Suite `routinetrigger-e2e` (124 Prüfungen); `routine`, `routineadd`, `routineopts` an die sechs Seiten angepasst.
- Nicht an einer echten Instanz geprüft: das Auslöse-Verhalten mit echten Entitäten; Haltezeiten ("Mindestens so lange") gehen bei einem Neustart verloren
  (nicht gespeichert); Auslöser, die während eines wartenden Zurückschaltens eintreffen, werden übersprungen (`routine_skip_busy`); das Zeitfeld folgt dem
  Zeitformat des Browsers.

## Stand (2.53.0, KI-Bereich abgesetzt)

- Wunsch des Nutzers, Mockups `docs/mockups/ai-frame-v1`, Variante A: `_aiHtml` setzt alles in `.ai-box` (Rahmen, violett getönt) mit Kopfzeile `.ai-head` ("KI-Einschätzung" = `secAiSettings`, rechts die Quelle `st.source`); der frühere Abschnittstitel `<h3>` steht jetzt in der Kopfzeile. Einschätzung (`.ai-card` ohne eigenen Rahmen) und Rückfragen (`.ai-ask` mit gestrichelter Linie oben) liegen innen. Fusszeile zeigt nur noch die Zeit (`aiAt`, vorher `aiBy` mit Quelle). Tests: `ai-e2e` angepasst (Titel, Quelle in der Kopfzeile).

## Stand (2.52.0, Routine: Schaltoptionen und "wie vorher")

- Wunsch des Nutzers nach Mockups `docs/mockups/timer-light-v1` (Variante A, dann als eigene Seite statt Aufklappen in der Karte): Beim Einschalten lässt
  sich einstellen, wie geschaltet wird, und beim Zurückschalten gibt es "Aus" oder "Wie vorher". Standard unverändert (nichts eingestellt = wie zuletzt).
- **Backend** `routines.py`: `SERVICES` um `climate` und `media_player` erweitert; `OPTION_SCHEMAS` (light: `brightness_pct`, `color_temp_kelvin`, `rgb_color`;
  cover: `position`; climate: `temperature`, `hvac_mode`; media_player: `volume_pct`; fan: `percentage`), `clean_options` (Form, nur bei Aktion `on`),
  `option_specs(state)` (was die Entität kann, aus `supported_features`, `supported_color_modes`, `min_/max_temp` und so weiter; im Payload `entity["options"]`),
  `validate_options` (gegen die Fähigkeiten, wenn erreichbar), `actions_for_state` (Klima/Medien: ein/aus als Fähigkeit), `service_calls` (Dienstfolge, bei zwei
  Diensten `CALL_GAP_S` = 1 s Pause), `snapshot_of` / `restore_calls` ("wie vorher"; Szene in `runtime["snapshot"]`, nur wenige Angaben je Art
  `SNAPSHOT_ATTRS`). Routinen-Felder `options` (Standard `{}`) und `back_mode` (`opposite`/`restore`, ohne `back_s` immer `opposite`). `_take_snapshot` behält die
  Szene, solange ein Zurückschalten aussteht. Lässt sich die Szene nicht herstellen (`restore_calls` gibt `None`), gilt das Gegenstück. WS `routine_try` nimmt `options`.
  Texte `routine_res_restored`, `routine_text_restored` in `push.py`.
- **Panel** `routines.js`: neue Seite "Optionen" mit der Nummer 5 (`OPTS_STEP`), in `steps()` zwischen 1 und 2, nur wenn `hasOptions()`; die übrigen Nummern
  blieben. `stepBy`, `setStep`, `canSaveAll`, Schrittanzeige zählen über `steps()`. Vorschau `prevHtml` (Zone `prev`), Regler `.to-range` (Eingabe aktualisiert nur
  Vorschau, Wert und Schnellwahl, damit das Ziehen nicht abreisst; `change` zeichnet neu), Farben `.to-col`, Schnellwahl als Reiterleiste (`data-rt="optq"`,
  `data-group` je Einstellung). Rückstellung `data-rt="bmode"` in Schritt 1 (nur mit Zurückschalten). `sentenceOf` nennt Einstellungen und "wie vorher".
- Tests: `tests/test_routine_options.py` (16), Suite `routineopts-e2e` (126 Prüfungen), Simulator kennt `options`/`back_mode`.
- Nicht an echten Geräten geprüft: die Dienstaufrufe von Klima und Medien (vor allem die 1-Sekunden-Pause und `turn_on` vor `set_temperature`/`volume_set`),
  die Wiederherstellung einer Lampe in den Modi `xy`/`hs`/`rgbww` (nur mit Testwerten), Farbwahl des Browsers auf dem Handy.

## Stand (README neu, ohne Versionswechsel)

- README.md/README.de.md neu geschrieben (Überblick der Funktionen, drei Grafiken zum Meldungsprinzip, rund 44 Bilder je Sprache). Grafiken: `docs/graphics/render.mjs`
  (HTML mit Chromium zu PNG, Texte DE/EN im Skript, Ebenen Allgemein/Integration/Gerät, Ablauf vom Ausfall bis zur Meldung, Ziele je Reiter). Printscreens:
  `tests/panel/readme-shots.mjs` (Fensterbilder als Ausschnitt des Dialogs `shotDlg`, Umgebungsvariablen `SHOTS_OUT/LANGS/MOBILE/ONLY`), danach die genutzten
  Dateien auf 256 Farben bringen (PIL `quantize`) und nach `docs/screenshots/` legen. Aussagen der README nur aus Code/Konzept belegt: "Erst melden nach" gilt nur
  allgemein, Ausgefallen nach, Meldungen, Batterie, Empfang, Laden gelten auf drei Ebenen, Neue Geräte und Updates auf zwei (Integration bzw. App).

## Stand (2.33.1, Favicon für externe Links)

- 2.33.0/2.33.1: Eigene Apps mit externem Link können ihr Favicon als Symbol verwenden. Backend `favicon.py` (WS `device_panel/fetch_favicon`, nur Administratoren):
  HA liest die Seite (`<link rel="icon">`, sonst `/favicon.ico`), 5 s je Abruf, 100 KB, Bildart am Inhalt erkannt (`sniff`), keine Zertifikatsprüfung
  (`verify_ssl=False`, nur ein öffentliches Bild), Fehlercodes `invalid_url`, `unreachable`, `not_found`, `too_large`. Panel `apps.js`: Formular mit
  Reiterleiste `data-set="fsrc"` (Symbol | Favicon), Knopf `data-f-fetch`; die App trägt `favicon` (Data-URI, `isFavicon` prüft Bildart und Länge,
  `sanitizeApps` nur bei `ext`); Batterie-Fenster/KI: `ChargeNotifier.rechargeable` (Lademeldung ODER eigene Ladeanzeige `charging_entity`) steuert "Laden" statt "Wechsel"; `_icon(a, size)` zeigt es statt des Symbols (Launcher, Bearbeiten-Modus, Kopfzeile, Vorschau); seit 2.33.1 in Originalfarben auf weisser Fläche (`.ap-fi`, `.ap-ico:has(> .ap-fi)` ohne blauen Kreis). Suiten `launcherfav`,
  pytest `test_favicon.py`.

## Stand (2.32.0, Debug-Modus über Neustarts)

- 2.32.0: Der Debug-Schalter des Protokolls bleibt 48 Stunden (`activity.DEBUG_HOURS`), auch über Neustarts von HA: Ablaufdatum in `.storage/device_panel.debug`
  (`activity.STORE_KEY`, `{"debug_until": ts|null}`), `activity.async_restore` beim Start (einmal je Start, `log.restored`), Zeitgeber `async_call_later`
  schaltet ihn aus (`debug_expired`), `activity.async_forget` beim Entfernen. WS `get_log`/`set_log` liefern `debug_until`; das Fenster zeigt "· 48 Std." bzw. "· 48 Std., bis …". Routine: `routines.js` (Vorbelegung beim Bearbeiten) lässt `enabled` eines erledigten Routines aus (vorher `rt.done ? true : rt.enabled`), Suite `routinedone`.
  Die Einträge selbst bleiben im Arbeitsspeicher. KI-Einschätzung: `battery_year` nennt bei aktiver Lademeldung `battery_charges`/`recent_charges`
  (`history["charging"]`), der Standard-Prompt (`ai_prompt`) sagt der KI, einen Anstieg Laden zu nennen.

## Stand (2.31.1, App-Launcher)

- 2.31.0 und 2.31.1: App-Launcher (`panel/apps.js`, Klasse `AppLauncher`, Mockups `docs/mockups/launcher-v1`/`launcher-v2`). Knopf `.apps-btn` und Favoriten
  `.app-pin` (Klasse auch `.rtall-btn`) in `.toolbar`; Fenster `dialog.apps-dlg` (Popover unter dem Knopf, am Handy Blatt), Formular `dialog.app-dlg`.
  Stand pro Benutzer: `frontend/set_user_data` unter `device_panel_apps` (`{fav, hidden, order, custom, layout, updated}`, lokale Kopie, neuerer Stand
  gewinnt, `sanitizeApps` prüft alles). Höchstens 5 Favoriten (`MAX_FAV`; Herzen nur im Bearbeiten-Modus, ein Favorit steht nur im Abschnitt Favoriten), am Handy nur der erste in der Kopfzeile (der Strich dazu nur im Bearbeiten-Modus, nicht in der normalen Ansicht). Raster/Liste getrennt für
  Desktop und Handy (`layout.desktop`/`layout.phone`). Protokoll (`locked`) nicht ausblendbar und nur noch hier (Knopf im Kopf der Einstellungen
  entfernt). Externe Links: `<a target="_blank" rel="noopener noreferrer">`, nur https/http (`checkTarget`). Hinweise mit "Rückgängig" erscheinen
  im Fenster (`snack`), weil der Toast der Seite unter dem modalen Fenster liegt. `_openSettings(tab)` nahm den Reiter (bis 2.74.0 Magic Push aus dem
  Launcher, seit 2.75.0 öffnet die App ein eigenes Fenster). Suite `launcher-e2e`; `log`, `busy`, `routineall` angepasst.

## Stand (2.23.1, Auto-Update bei jeder Erkennung)

- 2.23.1: `update_check.async_refresh_issue` stösst bei einer neueren Version `async_auto_install` an (Start, tägliche Prüfung, WS `version`
  beim Öffnen der Einstellungen); `async_auto_install` lud vorher das HACS-Repository neu (`_async_hacs_refresh`, seit 2.112.1 entfernt, HACS-Interna
  `hass.data["hacs"].repositories.get_by_full_name(...).update_repository(force=True)`, bestmöglich). Panel: `_loadVersion` installiert bei
  jeder Erkennung, pro Version und Sitzung einmal (`v.autoTried`), mit "Nach Updates suchen" erneut. Nicht geprüft: echtes HACS.

- 2.25.0: Panel-Updates. Optionen `update_check_time` (leer = automatisch, sonst `async_track_time_change`; `async_reschedule_daily` bei Änderung),
  `update_notify` und Reiter-Ziel `panelupdate` (`notify_service_panelupdate`); `update_check.async_notify` (einmal pro Version und Art `found`/`done`,
  gemerkt in `device_panel.panel` unter `notified`, erst nach erfolgreichem Versand). Ohne Auto-Update: Push "verfügbar" bei der Erkennung;
  mit Auto-Update: "installiert" nach `update.install` (bei Fehlschlag "verfügbar"). Roter Punkt am Zahnrad (`.has-dot`, `_gearDot`,
  `_versionDotInit`): `_versionState().restart` (HACS `installed_version` > laufende Version), alle 5 s höchstens neu berechnet.
- 2.23.1 auch: Protokoll-Knopf (`data-set="log"`, Klasse `dlg-close dlg-log`) im Kopf der Einstellungen statt `.log-btn` in der Kopfzeile;
  öffnet `dialog.log-dlg` über den Einstellungen. Suiten `log`, `busy` angepasst.

- 2.23.1 auch: Einstellungen › Routinen zeigt nur noch die Optionen (Sammlung aller Routinen entfernt: `_monRoutinesHtml`, `_loadRoutinesAll`,
  `_routinesAllAction` und `st.routinesAll` weg; nur noch das Fenster `_rtAll`). Fehlermeldung der Routine genau beschrieben
  (`optRoutinesNotifyErrorInfo`): normale Push-Meldung über `push.async_push` (Tag `device_panel_routine_<id>`), nicht anhaltend, nach 3 Versuchen,
  Ziel Routinen-Ziel, sonst `notify_service_routines` (neues Reiter-Ziel `routines` in `NOTIFY_TOPICS`, Zeile "Empfänger" in Einstellungen › Routinen), sonst `notify_service`, bei "none" nur Protokoll `routine_no_target`.

## Davor (2.22.0, Favoriten)

- 2.22.0 (Wunsch des Nutzers): Herz im Kopf des Geräte-Popups (`.dlg-fav`, `data-dlg="fav"`, sofort, ohne Entwurf) und Chip
  "Favoriten" (nur rotes Herz, `bare`-Eintrag in `HINTS` mit `key: "favorites"`, `.chip.hint.fv.bare`, immer sichtbar).
  Favoriten gehören dem Benutzer: IDs in `frontend/set_user_data` unter `device_panel_favorites` (`{ids, updated}`, lokale
  Kopie in localStorage, neuerer Stand gewinnt, wie die Ansicht); `_applyFavs()` setzt `d.fav` auf jedes Gerät (nach
  `list_devices` und jedem Tipp), `_toggleFav(id)`. Chip-Option: `CHIP_KEYS` bekommt `favorites` (hide_chips, Auswahlliste,
  `CHIP_ORDER_KEYS`); Standardfolge `all, pin, favorites, integration, …`; gespeicherte Folgen ohne `favorites` bekommen es
  in `chipOrder()` gleich nach "Alle" und hinter dem Anheft-Marker. Der Chip hat keine Zahl und keinen Text (`aria-label`
  und `title` aus `hintFavorites`). Suite `fav-e2e`; `chiporder`, `hidechips`, `filter`, `integ`, `table` an den neuen
  Chip angepasst, `fixed-e2e` wartet jetzt auf die verschwundene Zeile (war eine Wettlauf-Prüfung). Nicht umgesetzt:
  Herz in der Geräteliste/Kachel, Sortierung nach Favoriten. Auf einem echten Gerät nicht geprüft.

- Auto-Update (ebenfalls 2.22.0): Panel-Einstellung `auto_update` (Store `device_panel.panel`, `set_panel`, mit `prerelease` in
  `st.extra` des Panels, gilt mit "Speichern"; Schalter `data-auto-update` im Abschnitt "Panel-Version" unter
  "Täglich nach Updates suchen", gesperrt ohne tägliche Prüfung). Backend `update_check.async_auto_install(hass)`, aufgerufen
  nach jeder täglichen Prüfung (`_run`): nur wenn `auto_update_active` (Schalter und `update_check`); HACS-Entität über
  die Entity-Registry (`_hacs_update_entity`, Release-Link oder Titel), `homeassistant.update_entity`, dann `update.install`
  (Timeout 300 s), wenn HACS' `latest_version` über der laufenden Version liegt, nicht schon geladen ist (`installed_version`
  über der laufenden) und nicht läuft; Vorabversion nur mit eingeschaltetem "Vorabversionen". Danach Protokoll
  (`auto_update_done`/`_failed`, Kategorie "updates") und Reparatur-Meldung `restart_required` (nicht persistent, verschwindet
  mit dem Neustart). Der Neustart bleibt beim Benutzer. Im Panel installiert `_loadVersion(true)` (Knopf "Nach Updates
  suchen") sofort, wenn `_autoActive()`; das blosse Öffnen der Einstellungen installiert nicht. Tests `test_update_check.py`
  (sechs neue), Suite `autoupdate-e2e`. Nicht geprüft: echtes HACS (Entität, `update.install`-Dauer, Verhalten bei
  Vorabversionen) und der Ablauf über Nacht.

- Routine "Einmal" ohne Datum (2.22.0, Wunsch des Nutzers): `date` darf `None` sein (Standard im Assistenten); `routines.once_at(routine,
  tz, after)` liefert dann das nächste Eintreffen der Uhrzeit (wie täglich), `first_due`/`next_runs` übergeben "jetzt"; Prüfung
  "Vergangenheit" nur mit Datum; Einschalten plant neu. Panel: Schalter `data-rt="date-on"` ("Bestimmtes Datum", aus; an setzt morgen ein und zeigt das Datumsfeld), `whenText` "Einmalig, nächstes Mal um …". Der Schalter geht danach immer aus (wie bei jedem einmaligen Routine).

- Fenster "Alle Routinen" (2.23.0, Wunsch des Nutzers): Blitz (Symbol `flash`, wie der Reiter Routinen; die Glocke gehört Magic Push) `.rtall-btn` in der Kopfzeile, Dialog `dialog.rtall-dlg` (seit 2.28.3 Popup wie das Protokoll auf dem Desktop, bis 700 px Vollbild; vorher immer Vollbild,
  Inhalt max. 860 px). Eigener Zustand `this._rtAll` (`dlg: true`, `query`), nutzt `RoutineUi.overviewHtml/overviewListHtml/overviewCardHtml`
  mit Attribut `data-rta` statt `data-set` (`RoutineUi.a(all, action)`); nur Bearbeiten (Assistent darüber, `ui.open(device, true)`),
  Ein/Aus, Neu starten, Filter, Suche, Falten, "Gerät öffnen"; kein Neuanlegen, Löschen, Ausführen. Laden `_loadTmAll`,
  Aktualisierung nach Assistent/Popup über `closeWizard`, `_resetDevice`, `afterChange`. Suite `routineall-e2e`.

## Davor (2.21.0, Routine)

- 2.21.0 (Wunsch des Nutzers, Mockups `docs/mockups/timer-v1`): Routine, die eine schaltbare Entität eines Geräts einmalig
  (Countdown "In X Min." oder Datum mit Uhrzeit) oder wiederholt (täglich, wöchentlich mit Wochentagen, monatlich) schalten,
  optional mit "danach zurückschalten" und mit Push pro Routine (Schalter, fester Inhalt, Vorschau, Empfänger wählbar,
  Standard = `effective(hass)["notify_service"]`; Push nur, wenn die Routine schaltet).
  **Backend** `routines.py`: Klasse `RoutineManager` (Speicher `.storage/device_panel.routines` mit `routines` und `runtime`; je Routine
  ein `async_track_point_in_utc_time` für min(fällig, Zurückschalten); `asyncio.Lock`; Toleranz = max(`routines_catch_up` * 60,
  90 s), Verpasstes wird übersprungen (wiederholt: nächster Termin, einmalig: erledigt); zwei Wiederholungen nach 300 s;
  Countdown räumt sich nach 86400 s auf; Zeitzone von HA, Sommerzeit über UTC-Rundweg, monatlich fällt auf den letzten
  Tag, `mday = -1` = letzter Tag), `occurrence_after/first_due/next_runs`, `ROUTINE_SCHEMA`, `switchable_entities`,
  `routine_payload`. Befehle in `routines_ws.py` (`device_panel/routine_get|list|save|delete|enable|run|preview|test`).
  Push-Texte in `push.py` (`routine_*`), Protokoll-Kategorie "routine" in `activity.py`. Optionen `routines_pause`,
  `routines_catch_up` (Minuten, 0 bis 60, Standard 10), `routines_notify_error` (Standard an).
  **Panel** `panel/routines.js` (`RoutineUi`, wie `magic-push.js`): Reiter "Routinen" im Popup (Behälter `.rt-root`, `attach(root)`
  nach jedem Neuzeichnen), Assistent in eigenem Fenster `dialog.magic-dlg.routine-dlg` (Magic-Push-CSS `mgw-*`, `mg-*`;
  Schlüssel `data-rt`, in `_initSeg` über `dataset.rt`), Übersicht in den Einstellungen (Abschnitt "routines", `data-set="routine-*"`,
  Suchschlüssel `routines`). Reiterleiste: fünf Reiter, auf dem Handy (bis 600 px) Symbole per `::before`. Simulator
  `tests/panel/sim/ha-sim.html` kennt die Routinen-Befehle; Suite `routine-e2e` (258 Prüfungen), Python `tests/test_routines.py`.
  Offen: Entscheide 1 bis 5 und 7 der Mockup-Fragen sind nach Empfehlung gefallen (siehe `docs/mockups/timer-v1/README.md`),
  Marke "⏱ n" und Chip "Mit Routine" in der Geräteliste fehlen; nichts auf einem echten Gerät und Handy geprüft (vor allem
  das Schalten über einen Neustart, Sommerzeit und die Push-Zustellung).

## Davor (2.20.0, einheitlich speichern)

- 2.20.0 (Wunsch des Nutzers): Geräte-Popup und Zahnrad speichern nur noch mit "Speichern"; Schliessen mit Änderungen
  fragt "Änderungen verwerfen?" (`dialog.discard-dlg`, eigenes modales Fenster, `_askDiscard(onYes)`). Geräte-Entwurf
  `this._devDraft = {id, orig, cur}` (`_devEdit`, `_devChanges`, `_devDiscard`, `_devSave`, `_requestCloseDevice(after)`,
  `_reapplyDevDraft()` nach jedem `list_devices`): Werte werden direkt im Gerät (`this._devices`) gesetzt, `orig` merkt den
  gespeicherten Stand; `_setDeviceType/_setDeviceConnection/_setDeviceSettings` sind nur noch Hüllen um `_devEdit`.
  `_devSave` sendet erst Typ, dann Verbindungsart, dann einen gemeinsamen `set_device_settings`; Fehler stehen beim Wert
  (`_typeError`, `_connError`, `_devSetError`) und der Entwurf bleibt. Bewusst sofort geblieben: Umbenennen, Gerät
  ausblenden, Listenaktionen von Magic Push, "Anpassen", Filter. Neue Suite `savecheck-e2e`; Suiten, die im Popup etwas
  wählen, klicken danach `[data-dlg="save"]`. Auf einem echten Gerät noch nicht geprüft.

## Davor (2.19.0, Live-Aktivität beim Laden)

- 2.19.0 (Wunsch des Nutzers; Entscheide: gleicher Empfänger wie die Lademeldung, 10 Min. "Geladen", iOS und Android, nur
  Prozent, Takt 4 Min., Wegwisch-Ereignis ausgewertet). Option `charge_live` (global, aus), `charge_live_integrations`
  (`bool_map`), Gerät `charge_live` in den Geräte-Einstellungen; Auflösung `devices.charge_live_value` und
  `device_charge_opts()[CONF_CHARGE_LIVE]` (Gerät, Integration, global), unabhängig von `notify_charge`. Ziel:
  `notify_target(opts, "charge")`. Engine in `charge.py` (`ChargeNotifier`): `_live_eval(dev, now)` (aus `_on_state` und
  jede Minute `live_check()`), Zustand `self._live[dev] = {tag, phase active|done|dismissed, at, level, done_at}`, im Store
  `device_panel.charge` unter `live`; Start, wenn geladen wird (`_is_charging`: Ladeanzeige oder Anstieg, ohne Bedingung der
  Lademeldung) und Stand unter "Voll ab"; Updates `silent` höchstens alle `LIVE_INTERVAL` (240 s) und nur bei neuem
  gerundetem Prozentwert; bei "Voll ab" ein Update "Geladen", nach `LIVE_KEEP` (600 s) `clear_notification`; Ende bei
  beendeter Ladung (`check_stalls` merkt "beendet" jetzt auch für Geräte nur mit Live-Aktivität) oder ausgeschaltet.
  Daten: `live_update`, `tag` (`device_panel_live_<Gerät>`, nicht der der Meldung), `progress`, `progress_max` (= "Voll ab"),
  `notification_icon`, `critical_text`, `url`/`clickAction`, `alert_once`, bei Updates `silent`; Versand `push.async_live` und
  `async_live_clear` (nur notify-Dienste, Entitäten können es nicht, kein Wiederholen ohne Daten). Wegwischen:
  `_on_live_event` hört auf `mobile_app_live_activity_dismissed` (iOS, Core-PR #183255, bei Redaktionsschluss offen) und
  `mobile_app_notification_cleared` (Android; ein Ereignis in den 5 s nach unserem Senden gilt als Ersetzen); Tag aus
  `data.tag` oder `data.data.tag`; Phase "dismissed" = für diese Ladung nichts mehr. Bei einer Gruppe als Ziel stoppt das
  ganze Ziel. Tests: `tests/test_charge_live.py`. Offen: auf iPhone und Android prüfen (Start, stilles Update, Wegwischen,
  Gruppe als Ziel).

## Stand davor (2.18.0, eigener Empfänger pro Reiter)

- 2.18.0 (Wunsch des Nutzers, Screenshot "Überwachung und Meldungen"): Optionen `notify_service_outage|battery|charge|new|updates`
  (`const.NOTIFY_TOPICS`), leer = das globale `notify_service`. `options_api.notify_target(opts, topic)` löst auf; die fünf
  Module (`outage`, `battery`, `charge`, `newdevice`, `updates`) und `devices.py` (Push-Flags im Popup) benutzen es statt
  `opts[CONF_NOTIFY_SERVICE]`. `values_from` macht ungültige Werte zu "", `PANEL_SCHEMA` nimmt leer oder `notify.*`, "none"
  wird zu leer. `notify_targets(hass, current, extra)` und WS `get_options` führen eigene Ziele, die es nicht mehr gibt,
  als "missing". Panel: `_hasTarget(d, topic)`, `ui.targetRow(topic)` (Zeile direkt unter "Meldung", Auswahl "Standard (…)" +
  Ziele ohne "Kein Ziel"), Übersicht/Zusammenfassung/Integrationen rechnen je Reiter (`tg`, `tgt`). Magic Push hat sein
  Ziel weiter pro Meldung. Die Live-Aktivität beim Laden (geplant, Version 2.19.0) folgt dem Ziel des Reiters "Laden".
  Tests: `tests/test_notify_topics.py`, `notify-e2e`. 2.17.2 (Schrittbalken) ist nicht veröffentlicht, in 2.18.0 enthalten.

## Stand davor (2.17.1, Magic Push: robuster bei Absturz und Neustart)

- 2.17.1 (Frage des Nutzers zur Neustart-Festigkeit): `_fire` und `_resolve` schreiben mit `_save_now()` sofort
  (`async_save`, nicht mehr nur `async_delay_save(…, 5)`), damit ein Absturz nach dem Senden keine Doppelmeldung auslöst.
  "Ändert sich" mit Dauer: `_pending` enthält jetzt `due` (Zeitpunkt) und liegt im Speicher (Schlüssel `pending`);
  `_restore_pending()` (aus `_resync`, nach dem Start) setzt den Timer neu, meldet sofort bei abgelaufener Dauer und
  verwirft, wenn sich der Wert zurückgeändert hat. Bekannt und bewusst: nach dem Start gilt die Bedingung als
  durchgehend erfüllt, was dazwischen war, weiss HA nicht; die Wartezeit "Zurücksetzen erst nach" liegt nur im Speicher
  und beginnt nach dem Start von vorn. Tests: `tests/test_magic_restart.py`.

## Stand davor (2.17.0, Magic Push: Zurücksetzen erst nach Dauer)

- 2.17.0 (Wunsch des Nutzers, gegen Flattern bei "Automatisch"): Regelfeld `reset_for_s` (0 bis 7 Tage, Vorgabe 0, bei
  "ändert sich" immer 0). Engine (`magic.py`): in `_evaluate` startet bei nicht mehr geltender Bedingung (und nach der
  Meldung) statt `_resolve` einen Timer in `self._rtimers` (`_on_reset_timer`); gilt die Bedingung vorher wieder (oder liegt
  sie in der Zone des Rücksetzwerts), wird er verworfen (`_cancel_reset`), die Episode läuft weiter, nichts wird gemeldet.
  Vor der Meldung gibt es keine Wartezeit. Nicht erreichbar (`None`) setzt nichts zurück. `_cancel` räumt beide Timer.
  Rückblick: `evaluate`/`evaluate_tree` nehmen `reset_for_s` (ein kürzerer Unterbruch bleibt in der Episode), WS
  `magic_history` hat `reset_for_s`. Panel: neuer Block `resetForHtml` in Schritt 2 (`rfor`, `rfor-own`, `rfor-unit`,
  Zone `rforhint`), Entwurf `reset_for_s`/`resetForOwn`, neue Meldungen mit 60 s, `draftFrom` liest den gespeicherten Wert;
  Satz `zurück nach …`. Tests: `tests/test_magic_conditions.py` (Abschnitt "Zurücksetzen erst nach Dauer"), `magic-e2e`.
  2.16.0 (Pop-up, Touch-Ziele) ist nicht veröffentlicht und in 2.17.0 enthalten.

## Stand davor (2.16.0, Magic Push: Rückfrage beim Schliessen als Pop-up)

- 2.16.0 (Wunsch des Nutzers, Screenshot): "Änderungen verwerfen?" steht nicht mehr in `.mgw-foot`, sondern als Pop-up in
  der Mitte des Fensters: `.mgw-ov` (absolut über dem ganzen `dialog.magic-dlg`, abgedunkelt) mit `.mgw-discard` (Karte).
  Kopf, Fortschritt, Inhalt und Fuss tragen dabei `inert`, Fokus auf `discard-no` (`paintWindow`). Test: `magic-e2e`.
  Ebenfalls 2.16.0: Touch-Ziele der Bedingungs-Karten grösser (`.mg-xbtn` 44 px, Pfeil `.mg-lchev`).

## Stand davor (2.15.0, Magic Push: mehrere verknüpfte Bedingungen)

- 2.15.0 (Wunsch des Nutzers, Mockups `docs/mockups/magic-conditions-v1`, Variante "Eine Seite"): Schritte 1 Bedingungen ·
  2 Wie lange · 3 Versand · 4 Text · 5 Name. Regel hat `conditions` = `{"op": "and"|"or", "items": [Blatt | Gruppe]}`,
  Gruppe = `{"op", "items": [Blatt]}` (eine Ebene), Blatt = `{entity_id, kind (above|below|is), value, reset_value}`.
  Gespeichert nur bei mehr als einem Blatt (sonst `None`); das erste Blatt (Tiefensuche) steht zusätzlich in den alten
  Feldern `entity_id/kind/value/reset_value`, damit Altdaten und Einzelregeln unverändert laufen. Grenzen `MAX_LEAVES`
  10, `MAX_GROUPS` 4; "ändert sich" nur als einzige Bedingung.
- Auswertung (`magic.py`): `combine(op, werte)` dreiwertig (AND nach Kleene, OR übergeht `None`), `eval_tree`,
  `leaf_met`, `leaf_hold` (Zone je Blatt über `reset_value`), `has_reset`. Engine: `_retrack` hört auf alle Blatt-
  Entitäten, `_met`/`_held`, Dauer/Wiederholung/"wieder normal" gelten für das Ganze. AND mit `unavailable` → nichts
  passiert. Neue Variable `{conditions}` (`condition_text`, Texte `push.text` `magic_and/or/above/below/is`).
- Rückblick: `magic_history.evaluate_tree` rechnet in Zeitscheiben über alle Entitäten (Spannen je Blatt plus kombinierte
  Intervalle und Auslösungen); WS `magic_history` nimmt optional `conditions`, Antwort enthält `leaves`.
  `rule_payload` liefert immer einen Baum (`rule_tree`) und `condition_text`; `magic_list` hat `leaf_entities`.
- Panel (`magic-push.js`): Entwurf `draft.conds` (Baum mit nur im Panel gültigen `uid`), `syncPrimary()` spiegelt das erste
  Blatt in `d.entity_id/kind/…`; `w.cur` offenes Blatt (nur eines gleichzeitig), `w.adding` Hinzufügen. Seite 1:
  `pickerHtml` (leer) / `condListHtml` mit `leafHtml`, `groupHtml`, `leafEditorHtml`; Seite 2: `step2Html` mit
  `reviewChartHtml`/`timelinesHtml`. Rückblick Seite 1 je Blatt (`requestLeafHistory`, for_s 0), Seite 2 kombiniert
  (`requestHistory`). Seg-Kapseln der Gruppen brauchen `data-mg` plus `data-group=uid`.
- Tests: `tests/test_magic_conditions.py` (pytest), `magic-cond-e2e.mjs`, angepasst `magic-e2e.mjs`, `magicall-e2e.mjs`;
  Simulator versteht `conditions`. Offen: auf echtem iPhone prüfen. 2.14.0 und 2.13.1 sind nicht veröffentlicht und in
  2.15.0 enthalten.

## Stand davor (2.14.0, Magic Push: Vorschau unter jeder Nachricht)

- 2.14.0 (Wunsch des Nutzers): Schritt 4 hat zwei Vorschau-Zonen: `[data-mg-zone="pv"]` (`pvHtml("main")`) direkt unter
  Titel/Inhalt/Variablen und `[data-mg-zone="pvr"]` (`pvHtml("recover")`) am Ende von `recoverHtml()`, jede mit eigenem
  "Test senden". Schritt 5 zeigt beide zusammen (`pvHtml()` ohne Argument). `paintZones` kennt `pvr`; auf dem Desktop
  bleiben die Vorschauen in Schritt 4 im Fluss (nicht in `.mgw-side`), in Schritt 5 stehen sie rechts. 2.13.1 (Tastatur)
  ist nicht veröffentlicht und in 2.14.0 enthalten.

## Stand davor (2.13.1, Magic Push: Tastatur im Assistenten-Fenster)

- 2.13.1 (gemeldet: "Freie Entität wählen" scrollt zu weit): `scrollIntoView` im Fenster schob das Suchfeld über den
  oberen Rand der sichtbaren Fläche, weil das Handy die Seite (visualViewport) schon hochgeschoben hatte. Jetzt:
  `MagicPush.visibleArea()` (visualViewport des obersten Fensters minus Abstand des iframes), `fitWindow()` (Fenster nur so
  hoch wie die sichtbare Fläche, CSS `--mgw-top`/`--mgw-h`, ≤ 700 px), `watchViewport()` (resize/scroll), `revealField`
  scrollt nur den Inhalt (`scrollParent`) und stellt das Feld oben in die sichtbare Fläche. Test: `magic-e2e` simuliert
  die Tastatur mit einem Ersatz für `_topWindow().visualViewport` (unten und hochgeschoben). Offen: auf echtem iPhone
  prüfen; verhält sich die Companion-App anders (kein visualViewport-Ereignis), hilft nur die Lage des Feldes.

## Stand davor (2.13.0, Magic Push: Übersicht mit Gerätekarten, Suche, Filter)

- 2.13.0 (Entscheid des Nutzers: Variante B, keine wählbare Gruppierung; Mockups `docs/mockups/magic-overview-v1`):
  `MagicPush.overviewHtml` zeichnet Suchfeld (`data-lsearch="magic"`, Text in `_settings.search.magic`), Filter
  (`.mg-filter`, Aktionen `data-set="magic-filter"`) und die Zone `[data-mg-all-zone]` (`overviewListHtml`: Zahl, "Alle
  einklappen", Karten `.mg-dcard` mit Kopf `.mg-dhead`, Zeilen `.mg-card`, Fuss "Gerät öffnen"). Zustand in
  `_settings.magicAll`: `filter`, `open` (zu/offen ohne Filter; Standard: offen bis 3 Geräte), `sopen` (mit Filter,
  Standard offen, beginnt bei neuer Suche/neuem Filter neu). Suche: `_applyListSearch` zeichnet nur die Zone neu, wenn
  sich der Suchtext (`data-q`) ändert; Fokus und Cursor überstehen einen Neuaufbau (`refocus`, `lsearch`). Filter
  "Ausgelöst" = eingeschaltet und `active`. Tests: `magicall-e2e` (Suche, Filter, Falten, viele Geräte).

## Stand davor (2.12.0, Magic Push: Schrittfolge Versand vor Text)

- 2.12.0 (Wunsch des Nutzers): Schritte des Assistenten: 1 Wert, 2 Wann, 3 Versand (`step3Html`: Empfänger, kritisch +
  Lautstärke, Wiederholen; bei "ändert sich" nur Empfänger/kritisch und Hinweis), 4 Text (`step4Html`: Titel, Inhalt,
  Variablen, "wieder normal" mit eigenem Titel/Inhalt in `recoverHtml()`, Vorschau-Zone, Test), 5 Name. `canNext`: Schritt 3
  `!repeatError()`, Schritt 4 Titel gefüllt und (bei "wieder normal") dessen Titel gefüllt. Vorschau wird erst ab Schritt 4
  geholt (`requestPreview`, `goto`); `syncDefaults` ab Schritt 3. `pvHtml`: Test nur in Schritt 4 (`w.step === 4`). Strings
  `mgStepName_3/4`, `mgQ_3/4` getauscht. Tests: `magic-e2e` (488), `magicall-e2e` (120).

## Stand davor (2.11.0, Magic Push: Assistent im eigenen Fenster)

- 2.11.0 (Entscheid des Nutzers: Variante A, Vollbild auf dem Handy; Rest nach Empfehlung, Mockups
  `docs/mockups/magic-push-dialog-v1`): Der Assistent lebt in `dialog.magic-dlg` (steht fest im Panel-Template, ein
  Fenster, `MagicPush.bindWindow`). `MagicPush.win()/q()/qa()/inScope()` ersetzen `this.root` im Assistenten; `this.root`
  bleibt nur die Liste im Reiter. `paint()` zeichnet bei `view === "wizard"` über `paintWindow()` (Kopf, Fortschritt,
  `.mgw-body` scrollt, `.mgw-foot` fest; Scrollpositionen bleiben), Desktop (≥ 900 px, `placeSide`): Zonen `chart`, `hist`,
  `pv` wandern in `.mgw-side`. Schliessen: `requestClose()` fragt bei Änderungen (`wiz.snap` gegen Entwurf) "Änderungen
  verwerfen?" (`wiz.confirmClose`); Escape (`cancel`) ebenso, Klick daneben tut nichts. `attach()` zeichnet den Assistenten
  nicht neu; `_renderDevice` baut bei offenem Assistenten nicht neu auf. "Bearbeiten" in den Einstellungen:
  `MagicPush.open(deviceId, true)` (standalone) + `editWhenLoaded`, ohne Popup; nach Schliessen `reset()` und
  `_loadMagicAll()`; Ladefehler erscheint in der Übersicht. Tests: `magic-e2e` (484), `magicall-e2e` (120). Offen: iOS-Tastatur
  im iframe nicht auf echtem iPhone geprüft.

## Stand davor (2.10.0, Magic Push: Übersicht in den Einstellungen, freie Entität)

- 2.10.0: (1) WS `magic_list` (alle Meldungen aller Geräte mit `device_name` und `entity`-Angaben) und Reiter "magic" in
  `_monitorHtml` (`_monMagicHtml`, `_loadMagicAll`, `_magicAllAction`; Aktionen `data-set="magic-*"`; Schalter per
  `change`; `MagicPush.overviewHtml`). Bearbeiten: `_openDevice(id, "magic", ruleId)` → `editWhenLoaded`. Nach dem
  Schliessen des Geräte-Popups lädt die Übersicht neu (`_resetDevice`). (2) Freie Entität: `clean_rule` verlangt nur noch,
  dass die Entität existiert (Register oder Zustand); `entity_descriptor`, `search_entities`, WS `magic_entity_search`,
  `extra_entities` in `magic_get`, `entity_free` in `rule_payload`; `{entity}` heisst nach dem eigenen Gerät der Entität,
  `{device}` bleibt das der Meldung. Panel: unterster Block in Schritt 1 (`wiz.free`, `searchFree`, `extra`). (3) Handy:
  `.set-sec-sum` unter 600 px ausgeblendet; neun Reiter: 5 Spalten Desktop, 3 Handy. Tests: `magicall-e2e`, `magic-e2e`,
  `test_magic` (Suche, freie Entität).

## Stand davor (2.9.0, Magic Push: eigener Rücksetzwert)

- 2.9.0: Regelfeld `reset_value` (leer = automatisch wie bisher; Zahl bei über/unter, Zustand bei "ist"; bei "ändert sich"
  immer leer). `magic.reset_met` und `_clean_reset` (unter: Rücksetzwert ≥ Schwelle, über: ≤). Auslösen in `_evaluate`:
  nach der Meldung bleibt die Episode im Zwischenbereich bestehen (still, kein "wieder normal"), vor der Meldung gilt
  die Bedingung durchgehend; eine ruhende Wiederholung wird beim Wiedereintritt im alten Takt neu gesetzt. Rückblick:
  `magic_history.evaluate(..., reset_value)`, WS `magic_history` nimmt `reset_value`. Panel Schritt 2 "Zurücksetzen"
  (Reiterleiste, Zahlenwähler `reset-value`, Zustände `reset-state`), grüne Linie im Diagramm, Satz "zurück ab …".
  Offen: Rücksetzdauer ("erst nach n Min.") wurde bewusst nicht gebaut (Entscheid des Nutzers: nur der Wert).

## Stand davor (2.8.0, Magic Push: Titel und Inhalt getrennt)

- 2.8.0: Regelfelder `body` und `recover_body` (mehrzeilig, ≤ 300, leer = automatische Zeile wie bisher, `_body` in
  `magic.py`; ältere Regeln laden leer). `content()` ersetzt `info_line` beim Senden und in der Vorschau (`preview`).
  Panel Schritt 3: Titel `<input>`, Inhalt `<textarea>`, ein Chip-Satz je Gruppe (`data-group` main/recover) fügt in das
  zuletzt gewählte Feld ein (`wiz.focus`, per `focusin`); Schritt 4: eigener Titel und Inhalt für "wieder normal".
  Entwurf: `draft.touched` je Feld (Standardtexte folgen Art, Dauer und Entität, bis von Hand geschrieben wird).
  2.6.1 und 2.7.0 sind nicht getaggt (Nicht veröffentlicht); die Notes für 2.8.0 fassen alles seit 2.6.0 zusammen.

## Stand davor (2.7.0, Magic Push: kritische Mitteilung)

- 2.7.0: Regelfelder `critical` (bool) und `critical_volume` (1 bis 10, Vorgabe 10) in `magic.py` (`RULE_SCHEMA`; ältere
  Regeln laden mit den Vorgaben). `push.critical_data(volume)`: iOS `push.sound {name, critical: 1, volume: n/10}`,
  Android `ttl 0`, `priority high`, `channel alarm_stream`. Nur die Hauptmeldung ist kritisch (auch beim Wiederholen und
  im Test "main"), "wieder normal" nicht. Panel: Schalter und Regler in Schritt 4 (`data-mg="critical"`, `"volume"`).
  Quelle: companion.home-assistant.io "Critical notifications" (iOS-Volume dort nur als `1.0` gezeigt; 0.0 bis 1.0 nach
  Apples Doku, aus dem Gedächtnis bestätigt, nicht gegen die Apple-Seite selbst). Nicht auf einem Gerät gehört.
- 2.7.0 (ergänzt): Design-Regel "Auswahlknöpfe" (CLAUDE.md, DESIGN.md): alle Segmentauswahlen sind `.sub-tabs` mit `.seg-pill`.
  `_initSeg` kennt jetzt `data-mg` als Schlüssel und entfernt die Kapsel einer Leiste ohne `.on`.

## Stand davor (2.6.1, Fehlerkorrektur Release Notes)

- 2.6.1: HACS liefert `latest_version` mit Tag ("v2.6.0"); `_versionState` übernimmt das, und `release_notes` lehnte
  es ab (Schema `VERSION_ARG`). Korrigiert an beiden Enden: `_openNotes` entfernt das "v", `VERSION_ARG` und
  `async_release_notes` akzeptieren es. Tests: `test_release_notes.py` (WS mit "v"), `notes-e2e` (neue Version "v0.5.0").

### Magic Push (2.6.0)

- 2.6.0: Magic Push, vierter Reiter im Geräte-Popup (Entscheide des Nutzers: Variante C = Assistent, Wiederholung und
  "wieder normal" konfigurierbar, Text für "wieder normal" frei wie der erste, Empfänger wählbar mit Standard =
  Push-Ziel der Einstellungen, Rückblick 24 Std. (darf leer sein), unavailable/unknown melden nichts, Meldungen
  benennen/umbenennen/löschen, Name als fünfter Schritt). Backend: `magic.py` (Regeln, Prüfung `clean_rule`,
  `cond_met`, Variablen `render`, Klasse `MagicPush` mit Zustandsverfolgung, Timer für Dauer und Wiederholung,
  Store `device_panel.magic`), `magic_history.py` (Rückblick über den Recorder, gleiche `cond_met`), WS `magic_get/
  save/delete/enable/preview/test/history`. Panel: `panel/magic-push.js` (Klasse `MagicPush`, verwaltet Liste und
  Assistent selbst in `.mg-root`; `attach()` nach jedem Neuaufbau des Popups; solange der Assistent offen ist, baut
  `_renderDevice` nicht neu auf), Strings `mg*`, CSS `.mg-*`. Timer-Callbacks müssen `@callback` sein, sonst laufen sie
  im Executor (so gefunden). Tests: `tests/test_magic.py`, `suites/magic-e2e.mjs`; Mockups `docs/mockups/magic-push-v2`.
  Offen/Unsicher: nicht in echtem HA mit echtem Recorder und iPhone geprüft; Notify-Gruppen werden best effort erkannt.

## Stand davor (2.5.0, lange Listen zuunterst)

- 2.5.0: Regel für die Einstellungen: Eine lange Liste (Pro Integration, alle Apps, Chips, Abweichungen) steht
  immer als letzter Block ihres Reiters; Konfiguration, Emoji und Vorschau davor. Geändert: Reiter "Laden"
  (`integList` nach der Vorschau), "Updates" (`list` nach der Vorschau), "Darstellung" (Knopf "Reihenfolge
  zurücksetzen" über der Liste). Neue Listen halten sich daran. Test: `listlast-e2e`.

- 2.4.0 (nicht veröffentlicht, in 2.5.0 enthalten): Auch ohne Update hat die Zeile "Aktuell" den Knopf "Release Notes" (`data-ver="notes"`). `_openNotes`
  fragt dann ohne `installed` nach `latest = installierte Version` (Backend: nur diese Version, Tag `v<installiert>`);
  Kopf "Installierte Version x.y.z" (`notesInstalled`), Link auf deren Release. Eine Version ohne Tag (Entwicklung)
  ergibt "HTTP 404" mit Link/Erneut versuchen.

- 2.3.0: "Release Notes" in der Versionszeile der Einstellungen ist ein Knopf (`data-ver="notes"`) und öffnet
  `dialog.notes-dlg` (`_openNotes`/`_renderNotes`/`_bindNotes`) statt GitHub. WS `device_panel/release_notes`
  {installed, latest, language, force} → `update_check.async_release_notes`: Abschnitte aller Versionen nach der
  installierten bis zur neuesten aus `CHANGELOG.de.md` bzw. `CHANGELOG.md` am Tag `v<latest>`
  (`raw.githubusercontent.com`), Rückfall Englisch, zuletzt der Text des GitHub-Releases; Zwischenspeicher 6 Std.
  (Fehler 5 Min.). Die Versionsnummern gehen in den URL-Pfad: Prüfung mit `VERSION_ARG` (nur Nummern). Markdown
  setzt das Panel selbst um (`releaseMarkdownHtml`: Überschriften, Listen, fett, Code, https-Links; HTML wird
  escaped). Tests: `tests/test_release_notes.py`, `notes-e2e`. Nicht geprüft: Anzeige auf dem iPhone.

- 2.2.0: Emoji im Push-Titel pro Meldung einstellbar: Optionen `emoji_outage|group|online|battery|charge|charge_stop|new|updates`
  (`const.EMOJI_DEFAULTS`/`EMOJI_KEYS`; None = Standard, "" = ohne Emoji, höchstens 3 sichtbare Zeichen, Prüfung
  `options_api.emoji`/`grapheme_count`, Panel `_graphemes` mit Intl.Segmenter). `push.title(hass, opts, kind, key, **kw)`
  setzt das Emoji vor den Text (die Titel in `push.TEXTS` haben kein Emoji mehr; die anhaltenden Benachrichtigungen
  behalten es). Panel: `_emojiHtml` über der Vorschau (Ausfall: 3 Felder, Batterie, Laden nur bei eingeschalteter
  Meldung: 2, Neu, Updates), `_syncEmoji` führt Feld, Standard-Knopf und Vorschau-Spanne (`data-pve`) nach, ohne neu
  aufzubauen (setHtml überspringt gleiches HTML, darum auch beim Zurücksetzen von Hand). Nur im Panel, nicht im
  Optionsdialog von HA. Tests: `tests/test_push_emoji.py`, `emoji-e2e`.

- 2.1.0: Puls zeigt am rechten Rand den Stand jetzt: `availability.pulse` zählt im letzten Abschnitt nur noch
  laufende Ausfälle (`down_now`, `avail24.down` im Gerät); Panel `_inPulse`/`_headPulse` (Bereichsfilter, Fenster-Liste)
  ebenso; Streifen pro Gerät unverändert. Simulator (`ha-sim.html`) bildet das nach.
- 2.1.0: Push-Meldungen zeigen das Icon der Integration (`push_icon.py`): `async_integration_icon(hass, domain)` →
  URL unter `/device_panel/icons/<domain>.png` oder None; Quelle erst `brand/icon.png` der Integration
  (`integration.file_path`), dann CDN `brands.home-assistant.io/_/<domain>/icon.png` (4 s Timeout), mit Rand 512 × 512
  (Pillow, Anteil 62 %), Ordner `.storage/device_panel_icons` (statischer Pfad ohne Zwischenspeicher, in
  `async_remove_entry` gelöscht), Fehlschlag 6 Std. gemerkt, Auffrischen nach 30 Tagen. Sammelmeldungen nur bei
  gemeinsamer Integration (`async_common_icon`), Update-Erinnerung unverändert. Fallback: `push/icon.png`. Tests:
  `tests/test_push_icon.py`. **Nicht geprüft:** Anzeige auf einem echten iPhone; ob HA 2026.10 Core-Icons lokal
  liefert (der Code nutzt das CDN direkt, wie HA selbst).

- 2.0.10: Geräte-Popup, Reiter "Einstellungen" mit eigenen Einstellungen auf zwei Zeilen (`.sub-tab.two`, `.tab-l` 13 px,
  `.tab-s` 11.5 px; Text `devTabOwnCount`, `aria-label` bleibt "Einstellungen · n eigene"). Test in `popup-e2e`.

- 2.0.9: Fehler behoben: Nach dem Schliessen eines Fensters gibt der Browser den Fokus an die antippte Kachel zurück und
  zeigt dort `:focus-visible` (blauer Ring an "Ausfall-Puls"). `close`-Listener in der Einfangphase auf dem Shadow-Root
  ruft `_blurOnTouch()` (nur `pointer: coarse`). Neue Suite `focus-e2e`.

- 2.0.8: Zeichen für "Meldung aus" (`.mk-off`) in allen Grafiken: grauer Ring mit Schrägstrich (Mockups
  `docs/mockups/off-marker-v1`, B); bei den Balken steht der Ring am Ende der gestrichelten Linie. Nur Stile.

- 2.0.7: Einstellungen pro Gerät an einem Ort: "Geräte im Panel" › Reiter "Pro Gerät" (`devset`, alle fünf Override-Listen
  `_overridesHtml`: offline, notify, battery, connection, signal; Zähler über `_subCount("devset")`). Die globalen
  Empfang-Warnschwellen (`_sigGlobalHtml`) und die Empfang-Overrides stehen im neuen Reiter "Empfang" (`sig`,
  `_monSigHtml`) der Überwachung (jetzt acht Reiter, immer 4 + 4). "Darstellung" hat keine Unterreiter mehr, nur noch
  die Filter-Chips (`SUB_TAB_KEYS.conn` entfiel, `gosub` und `connMoved` aus 2.0.4 ebenfalls). Neue Suite `prodevice-e2e`.

- 2.0.6: Stift am Gerätenamen (`.dn-edit`) als getönter Kreis statt blauem Ring, Tastatur-Fokus neutral; `_blurOnTouch()`
  nimmt nach `showModal` auf dem Handy den Fokus vom ersten Knopf (Popup, Einstellungen, Statistik, Prompt).

- 2.0.5: Reiter (`.mon-tabs`, `.sub-tabs`) als Segmentschalter nach der UniFi-Aufnahme (Mockups `docs/mockups/segmented-v1`,
  mit `prototype.html`): Fläche, gleich breite Felder (Grid), Kapsel `.seg-pill` als eigenes Element, das `_initSeg()`
  per MutationObserver setzt und beim Wechsel gleiten lässt (FLIP über `_segLast`, weil die Leisten bei jedem Aufbau
  neu gezeichnet werden; ResizeObserver nur bei echter Breitenänderung, ersetzte Leisten werden ausgenommen). Ab fünf
  Reitern auf dem Handy vier Spalten (unter 390 px drei), "Bewegung reduzieren" ohne Gleiten. Handy: Zeile
  "Sortierung & Ansicht" (`.sort-btn` mit `.lbl`/`.val`) ersetzt Pille und Knopf oben (`.view-btn` auf dem Handy
  ausgeblendet; Mockups `sort-line-v1`, C). Tests: `graphics-e2e`, `view-e2e`.
  Ungeprüft auf einem echten iPhone: Gefühl des Gleitens, Verhalten bei sehr schmalen Fenstern.

- 2.0.4: "Verbindungsart pro Integration" (`connection_integrations`) steht neben dem Typ in "Geräte im Panel" ›
  "Integrationen" (`exTable` mit Liste von Zusatzspalten, `connExtra`); die eigene Liste in "Darstellung" ›
  "Verbindungsart" entfiel (Hinweis mit Sprung `data-set="gosub"`). `SUB_TAB_KEYS`, Zusammenfassungen und `conn-e2e`
  angepasst. Gleiche Einstellung, keine Datenänderung.

- 2.0.3: Reiter (`.mon-tabs`, `.sub-tabs`) ohne Fläche dahinter, jeder Reiter mit eigenem Rahmen, natürliche Breite
  linksbündig (`flex: 0 0 auto`), auf dem Handy (max. 600 px) mindestens 44 px hoch, Schrift 14 px. Mockups
  `docs/mockups/tabs-frame-v1` (A) und `tabs-touch-v1` (Variante 2). Test in `graphics-e2e`.

- 2.0.2 (regulär, keine Vorabversion): einheitliche Grafiken (`.mtl`/`.ptl`: Linie und Balken enden bei 80 %, Wert
  unter dem Ring am Endpunkt, Mockups `docs/mockups/graphics-v1`, Variante A; `_tlHtml` mit `at: 80`, `_ptlHtml` mit
  `.ptl-txt` statt `.ptl-head`), nicht gewählte Reiter mit leichtem Rahmen (`.mon-tab:not(.on), .sub-tab:not(.on)`,
  Schatten innen), Zeilen in Behältern (`.mrow`, `.set-sec-head`, `.ilist-row`, `button.lg-row`, …) werden beim
  Drücken nicht mehr kleiner (zeigte den Grund des Behälters als dunkle Fläche). Neue Suite `graphics-e2e`.
  Schritt 2 des Material-Looks (ziehbares Blatt) steht weiter aus, erst nach Rückmeldung des Nutzers.

- Repository `Diegofuego871/ha-device-panel`, nur Branch `main` (siehe
  `CLAUDE.md`, "Git und Releases").
- Integration `device_panel` (Config-Flow, eine Instanz), iframe-Panel in
  der Seitenleiste. WebSocket: `device_panel/list_devices` (Daten aus
  `devices.py`: Status nach dem Standard der Überwachung, Verbindungsart,
  Empfang, Hub, Batterie, Update, Typ, Integration mit Eintrag,
  Verfügbarkeit 24 Std., Puls, Sammelausfälle mit Geräte-IDs), `device_panel/device`
  (Popup), `device_panel/availability` (Statistik-Fenster),
  `device_panel/set_device_type` (Typ von Hand im Popup),
  `device_panel/set_device_connection` (Verbindungsart von Hand, seit
  0.12.0; `list_devices` liefert `connection`, `connection_auto`,
  `connection_integration`, `connection_manual`) und
  `device_panel/set_device_settings` (Popup "Meldungen für dieses Gerät":
  Batterie-Schwelle des Geräts oder "off", Ausfall-/Online-Meldungen aus),
  beides in `.storage/device_panel.devices`, und
  `device_panel/reset_device_settings` (Einstellungen, beim Speichern: Liste
  von Geräten je Art auf den globalen Wert, Arten `battery`, `notify`,
  `connection`; `get_options` liefert dafür `overrides`, auch ausgeblendete
  Geräte). Seit 0.23.0 `device_panel/hide_device` (Knopf "Gerät ausblenden" im
  Popup, Option `exclude_devices`, gilt für alle Benutzer) und in
  `list_devices` die Bereiche und Etagen in der Reihenfolge der Registries
  (`areas`, `floors`, je Gerät `area_id`) für den Filter "Bereich". Seit
  0.24.0 `device_panel/signal_history` (Fenster "Empfang", 24 Std./7/30
  Tage): Empfang von einem Sensor aus dem Recorder, für ZHA und Bluetooth
  aus der eigenen Aufzeichnung `signal_history.SignalLog`
  (`.storage/device_panel.signal`, jede Minute für überwachte Geräte, die
  online sind; 5-Min.-Blöcke 24 Std., Stunden 31 Tage; Quelle bestimmt
  `devices.signal_source`).
- Einstellungen im Panel (Zahnrad), Reihenfolge nach Bild 5:
  Versionskasten mit Update über HACS, Vorabversionen, "In HACS
  freischalten"; seit 0.34.0 zuerst "Überwachung und Meldungen"
  (`docs/mockups/notify-v3/`, Entscheid des Nutzers: Variante C, eigener
  Reiter "Integrationen", Batterie-Push pro Integration, Batterie-Inhalt
  anpassbar) mit vier Reitern (`st.tab`, Optionen je Reiter in
  `MON_TAB_KEYS`): "Übersicht" (Zeitstrahl je Meldung, Chips
  `data-set="chip"`, Abweichungen, `notify_service`,
  `notify_click_target`), "Ausfall" (Zeitstrahl mit `offline_after` und
  `notify_delay`, dann `flaky_outages`, `startup_grace`, `notify_outage`,
  `notify_online`, `notify_group`, `outage_persistent`, `notify_fields` mit
  Vorschau, Geräte-Ausnahmen `offline` und `notify`), "Batterie"
  (`battery_low` im Zeitstrahl, `battery_push`, `battery_push_mode`,
  `battery_push_time`, `battery_push_daily`, `battery_persistent`,
  `battery_fields` mit Vorschau, Ausnahmen `battery`), "Integrationen"
  (Liste mit Abweichungen, Filter, Detail `st.integ` je Integration:
  Überwachen = `offline_after_integrations` ≠ "off", Ausgefallen nach,
  `notify_exclude_integrations`, `persistent_exclude_integrations`,
  `battery_low_integrations`, `battery_push_exclude_integrations`, ihre
  Geräte mit eigener Einstellung, "Alles auf Standard"). "Erst melden nach"
  nie kürzer als "Ausgefallen nach" (`options_api.delay_too_short`, Fehler
  `notify_delay_short` im Optionsdialog, Fehler an beiden Feldern im
  Panel; gespeicherte kürzere Werte und 0 gelten als "Ausgefallen nach",
  `values_from`). Batterie-Push in `battery.py` (`_pushable`,
  `_async_parts`); `list_devices.battery_default` mit `push` und
  `push_integration`; `get_options.overrides` je Gerät mit `domain`.
  Bis 0.33.1 standen diese Optionen in "Ausfall-Erkennung", "Batterie",
  "Integrationen" (Spalten), "Push-Benachrichtigung" und "Anhaltende
  Benachrichtigung". Seit 1.0.0 (Nutzer, 2026-10-04, Mockups
  `docs/mockups/content-v1/`, A) fünf Abschnitte statt acht, in dieser
  Reihenfolge: "Geräte im Panel" (`devices`; `show_service_devices`,
  `show_disabled_devices`: deaktivierte Geräte in eigener Gruppe, nicht
  überwacht; Reiter "Integrationen" mit `exclude_integrations` und
  Verweis `data-set="goto"`, "Typen" mit `exclude_types`, "Geräte" mit
  `exclude_devices`, seit 0.23.0: einzeln ausgeblendete Geräte, wie
  ausgeschlossene Integrationen nicht überwacht; `get_options` liefert sie
  im Katalog als `hidden_devices`, gelöschte fehlen, ihre ID bleibt
  gespeichert; Zähler am Reiter und Zusammenfassung zählen die
  ausgeblendeten), "Überwachung und Meldungen" (`monitor`), "Darstellung"
  (`look`; bis 2.0.6 Reiter "Verbindungsart" mit `connection_integrations` und den
  Ausnahmen, "Filter-Chips" mit `hide_connections`: Chips der
  Verbindungsart, die nicht erscheinen, gilt für alle, seit 0.11.0, und
  `connection_order`: Reihenfolge dieser Chips, leer = nach Anzahl, nicht
  genannte folgen nach Anzahl, seit 0.13.0), "KI-Einschätzung", "Updates"
  (tägliche Prüfung mit Meldung unter "Reparaturen"). Die Reiter dieser
  zwei Abschnitte sind `SUB_TAB_KEYS` und `st.sub` im Panel (Klasse
  `sub-tab`, Aktion `subtab`); die Reiter der Überwachung bleiben
  `MON_TAB_KEYS`. Optionen und Optionsdialog haben sich nicht geändert. Backend `update_check.py`,
  `options_api.py` (`effective(hass)` liefert die wirksamen Werte),
  Optionsdialog in `config_flow.py` mit denselben Feldern in derselben
  Reihenfolge; WebSocket `device_panel/version`, `set_panel`, `get_options`
  (mit Katalog aller Integrationen und Typen sowie `limits`),
  `set_options`. Welche Geräte gezeigt werden, entscheidet nur das Backend
  (`devices.listed_devices`, Protokoll `monitored_devices`).
- Verfügbarkeitsprotokoll (`availability.py`, `.storage/device_panel.availability`,
  31 Tage), siehe `docs/CONCEPT.md`, "Verfügbarkeitsprotokoll". Seit 0.18.0
  einmal aus dem Recorder nachgefüllt (`backfill.py`, Merker `backfilled`;
  `recorder` in `after_dependencies`).
- Panel in Design C: Kopf mit Ring (Ø 24 Std.), Ausfall-Tafel und
  Ausfall-Puls; Chips nach Verbindungsart, "Nur Probleme" und Hinweisen;
  Gruppen ausgefallen, instabil, keine Daten, online; erste Spalte fixiert;
  Handy als Karten. Jede Zeile öffnet ein Popup wie unifi_dynamic, die
  Statistik-Kacheln ein zweites Fenster. Matter-Funkart holt das Panel
  selbst über `matter/node_diagnostics`.
- Geprüft im echten HA 2026.2.3 mit der Demo-Integration (Anleitung siehe
  `docs/LEARNINGS.md`, "Prüfung im echten Home Assistant").
- Icon und Logo: Variante "D mit Puls" (vom Nutzer gewählt). PNGs in
  `custom_components/device_panel/brand/` (Masse wie unifi_dynamic), Quellen
  in `docs/brand/` (siehe `docs/DESIGN.md`, Abschnitt "Icon und Logo").
- Push-Meldungen: Batterie (sofort oder täglich), Ausfall, wieder online,
  Sammelausfall; `push/` (Bild mit Rand) wird ohne Anmeldung unter
  `/device_panel/push/` ausgeliefert (`hass.data[DATA_PUSH_IMAGE]` für `icon_url`). Siehe
  `docs/CONCEPT.md`, Abschnitt "Push-Meldungen".
- CI: Python-Tests, Panel-Tests (DE/EN), Hassfest und HACS-Prüfung grün
  (Beschreibung und Topics sind gesetzt).
- Releases legt der Nutzer an; Claude liefert die Release-Angaben (siehe
  `CLAUDE.md`, "Git und Releases").
- `v0.1.0b1` (Vorabversion) zeigt versehentlich auf `8944f3b`, den Stand vor
  Icon und Sprachtests (Manifest 0.1.0). Der Tag bleibt (veröffentlichte Tags
  nie ändern); `0.1.0b2` ersetzt ihn. `0.1.0` (Commit `ea170ca`) wurde auf
  Wunsch des Nutzers nicht veröffentlicht; die erste stabile Version kommt
  mit `0.2.0`. Geändert (Nutzer, 2026-10-01): Die erste stabile Version ist
  `0.4.0`. `0.4.0b1` hatte keinen Tag und wurde direkt zu `0.4.0`. Grund: Ohne
  stabiles Release und ohne eingeschalteten Schalter "Pre-release" bietet HACS
  den neuesten Commit von `main` als Update an (bei jedem Push neu).

## Nächste Schritte (Reihenfolge)

1. Entschieden (Nutzer, 2026-10-01): Design Variante C mit allen Ideen
   (`docs/mockups/panel-v1/`, Bilder 5–8), Überwachung mit vier Ebenen
   (Bild 9, `docs/CONCEPT.md`, "Überwachung einstellen"), ohne HACS nur
   Hinweis wie unifi_dynamic. Offen: Recorder-Nachfüllen (mit Schritt 6).
2. Fahrplan-Schritte 1, 4, 5 und 6 erledigt (`0.2.0b1` bis `0.4.0`),
   Schritt 3 als Grundgerüst. Ausschlüsse nach Integration und Gerätetyp
   mit `0.5.0` erledigt (Nutzer, 2026-10-01: ein Typ pro Gerät, vier neue
   Typen, Typ im Popup änderbar). Ausfall-Erkennung und Anzeige mit `0.6.0`.
   Batterie-Warnung (Wunsch des Nutzers, 2026-10-01: Schwelle wählbar,
   Push und anhaltende Benachrichtigung getrennt wählbar) mit `0.7.0`,
   dabei die Push-Grundlage (Ziel, Klickziel, Versand, Deep-Link
   `?device=`). Schwelle pro Integration (Nutzer, 2026-10-01: Variante A)
   mit `0.8.0`. Releases: `0.6.0` und `0.7.0` ohne Release, in `0.8.0`
   enthalten. Mit `0.9.0` (Nutzer, 2026-10-02): Batterie pro Gerät im Popup
   (Variante A, `docs/mockups/notify-v1/`), Batterie-Push sofort oder
   täglich mit Uhrzeit und wählbarem Inhalt, Push bei Ausfall (sofort) und
   "wieder online", Sammelausfall, Meldungen pro Gerät aus; aufgeklappter
   Abschnitt der Einstellungen abgesetzt. `0.9.1` (Nutzer, 2026-10-02):
   "globaler Wert" statt "wie eingestellt", überall; Auswahl ging auf iOS
   nach der Wahl sofort wieder auf (Fokus nach Neuaufbau). Mit `0.10.0`
   (Nutzer, 2026-10-02, `docs/mockups/override-v1/`, Liste A, Einstellungen
   A, Typ von Hand zählt nicht): Symbole je Art beim Namen, Chip "Eigene
   Einstellung", Zurücksetzen einzeln oder alle in "Batterie" und
   "Push-Benachrichtigung". Mit `0.11.0` (Nutzer, 2026-10-02,
   `docs/mockups/view-v2/`, Variante C): Filter-Chips der Verbindungsart
   global ausblendbar (Einstellungen, "Anzeige"). `0.9.1` und `0.10.0` ohne
   Release, in `0.11.0` enthalten. Mit `0.12.0` (Nutzer, 2026-10-02):
   Verbindungsart im Popup wählbar wie der Typ, gespeichert in
   `.storage/device_panel.devices` ("connections"); zählt nicht als "Eigene
   Einstellung" (wie der Typ von Hand). Mit `0.13.0` (Nutzer, 2026-10-02):
   Reihenfolge der Chips der Verbindungsart per Ziehen in "Anzeige";
   `0.12.0` ohne Release, in `0.13.0` enthalten. Dazu in `0.13.0` behoben
   (Nutzer: "essentiell"): Ausfalldauer über Neustarts von HA aus dem
   Protokoll statt aus `last_changed`, Ausfall über Lücken zählt einmal,
   kein falsches "online" mehr in den ersten Minuten nach dem Start (siehe
   `docs/CONCEPT.md`, "Verfügbarkeitsprotokoll", "Ausfall über Lücken").
   Mit `0.14.0` (Nutzer, 2026-10-02): Batterie-Warnung für eine ganze
   Integration aus (`battery_low_integrations` mit Wert `"off"`,
   Reihenfolge Gerät → Integration → global), Darstellung Variante B aus
   `docs/mockups/battery-v2/` (Auswahl je Zeile wie im Geräte-Popup);
   Entfernen der Integration löscht ihre Dateien (`async_remove_entry`).
   `0.13.0` ohne Release, in `0.14.0` enthalten. Mit `0.15.0` (Nutzer,
   2026-10-02): Einstellungen bleiben nach "Speichern" offen. `0.12.0` bis
   `0.14.0` ohne Release, in `0.15.0` enthalten (`v0.15.0` veröffentlicht).
   Mit `0.16.0` (Nutzer, 2026-10-02, Variante B): Verbindungsart pro
   Integration (`connection_integrations`), neuer Abschnitt "Verbindungsart";
   Vorrang Gerät von Hand, dann Integration, dann Erkennung. Mit `0.17.0`
   (Nutzer, 2026-10-02): Verbindungsart von Hand zählt als "Eigene
   Einstellung" (Symbol, Chip, Zurücksetzen); Chip-Zahlen mit Suche und
   übrigen Filtern, aktiver Chip abwählbar, X im Suchfeld, Chip "Batterie",
   Kopf-Kacheln auf dem Handy gleich hoch, Prozent erst ab 1 Std. Daten
   (Entscheid Claude, vom Nutzer übertragen). Mit `0.18.0`: Nachfüllen des
   Protokolls aus dem Recorder. Mit `0.19.0` (Nutzer, 2026-10-02, Desktop
   nach Bild 6, Handy A in `docs/mockups/view-v1/`): Spalten, Sortierung,
   Gruppen oder Liste und Filter-Chips pro Benutzer, getrennt
   Desktop/Handy (Fahrplan Schritt 2). `0.19.0` bis `0.21.0` ohne
   Release, in `0.22.0` enthalten. Mit `0.20.0` (Bild 5): Spalten "Push"
   und "Anhaltend" bei
   den Integrationen, "Erst melden nach", Inhalt der Meldung mit Vorschau,
   Aktionen "Öffnen" und "24 Std. stumm", anhaltende Benachrichtigung bei
   Ausfällen; behoben: eine Abfrage, die vor einer eigenen Änderung begann,
   überschrieb sie (Fehlerbericht des Nutzers: Thread von Hand zeigte
   wieder Matter; `_fetch(true)` verwirft den alten Stand) und die Liste
   im Statistik-Fenster zeigte einen Ausfall über Neustarts als mehrere
   Einträge (jetzt `outages` aus `bridged`). `v0.22.0` veröffentlicht.
   Mit `0.23.0` (Nutzer, 2026-10-03): einzelne Geräte ausblenden (Variante
   A, `docs/mockups/hide-v1/`; ausgeblendet = ganz weg, nicht überwacht,
   keine Meldungen) und Filter "Bereich" (Variante A,
   `docs/mockups/area-v1/`; Nutzer: einen Bereich auswählen, nicht
   sortieren, und mit den Chips weiter filtern; Design Claude überlassen).
   Kopf bleibt beim Filter für das ganze Haus (Annahme, dem Nutzer
   genannt). `v0.23.0` veröffentlicht. Mit `0.24.0` (Nutzer, 2026-10-03):
   Batteriesymbol mit Füllung in vier Farben (Skala Claude überlassen:
   Stufen wie der Empfang, rot = schwach nach der Batterie-Warnung) und
   Empfangsverlauf per Tipp auf die Kachel "Empfang" (Rahmen wie
   "Batterie", ohne eigenes Mockup). `0.24.0` ohne Release, in `0.25.0`
   enthalten. Mit `0.25.0` (Nutzer, 2026-10-03): Chip "Alle" hebt alle
   Filter auf (Bereich, Verbindungsart, "Nur Probleme", Hinweise; Suche
   bleibt). `v0.25.0` veröffentlicht. Entscheide des Nutzers
   (2026-10-03, Fragen einzeln mit Bildern), umgesetzt mit `0.26.0`:
   Puls-Fenster Variante A (`docs/mockups/pulse-v1/`), Spalten-Dialog
   "Anpassen" Variante A (`docs/mockups/customize-v1/`; das Blatt
   "Ansicht" auf dem Handy mit denselben Augen und Knöpfen), Fenster
   "Empfang" bleibt so, Kopf (Verfügbarkeit, "Gerade ausgefallen", Puls,
   Sammelausfälle) folgt dem Bereichsfilter (nicht mehr das ganze Haus;
   `incidents[].devices` neu im Ergebnis). `v0.26.0` veröffentlicht.
   Mit `0.27.0` (Fehlerbericht des Nutzers, 2026-10-03: "Empfangsverlauf
   füllt sich nicht", Bild mit nur einem Punkt "jetzt" bei einem Sensor
   aus dem Recorder): Ursache beim Nutzer nicht sicher bestimmbar; beide
   möglichen Fälle abgedeckt. Wert lange unverändert (Recorder ohne Zeile
   im Zeitraum): Linie ab `last_changed` des Zustands
   (`battery_history.held`, auch für den Batterie-Verlauf). Sensor im
   Recorder ausgeschlossen (`signal_history.recorded`): eigene Aufzeichnung
   wie ZHA/Bluetooth, im Test-HA mit `recorder: exclude` geprüft. Knopf
   "Gerät ausblenden" (Wunsch des Nutzers). Offen: Rückmeldung des
   Nutzers, ob sich der Verlauf jetzt füllt (Sensor und ZHA/Bluetooth).
   `0.29.1` hat keinen Tag (im CHANGELOG "Nicht veröffentlicht", in 0.30.0
   enthalten).
   Erledigt mit `0.30.0`: Punkt 5 Variante B. Option
   `offline_after_integrations` ({Domain: Minuten 1–1440 oder "off"},
   `options_api.offline_map`, `offline_after_for(opts, domain)` in
   Sekunden oder None), Spalte "Ausgefallen nach" in der Tabelle
   "Integrationen" (Auswahl Standard/1/2/5/10/15/30 Min./1/2/6/12/24
   Std./Nicht überwachen), Optionsdialog als ObjectSelector. "off":
   `devices.monitored_devices` lässt die Integration weg (Protokoll,
   Batterie, Empfang, Meldungen), `listed_devices` behält sie;
   `list_devices` liefert je Gerät `unmonitored`, `offline_after` (Minuten
   oder None) und `online` None; Puls und Sammelausfälle zählen sie nicht.
   Panel: Gruppe und Status "Nicht überwacht", nicht im Kopf. Das
   Nachfüllen aus dem Recorder (`backfill.async_backfill`) nimmt
   `offline_after` je Gerät (Dict Gerät → Sekunden).
   Erledigt mit `0.31.0`: Punkt 7 Variante A. Einstellung "Ausgefallen
   nach" pro Gerät in `.storage/device_panel.devices` (`offline`: Minuten
   1–1440 oder "off"; `devices.device_offline_after` = Gerät vor Integration
   vor global, None = nicht überwacht; `valid_offline_setting`),
   WebSocket `set_device_settings` (`offline`), `reset_device_settings`
   (`offline`), `get_options.overrides.offline`; `list_devices` liefert
   `offline_setting`, `offline_default` ({minutes, integration, global}) und
   `notify_default` ({push, persistent, integration}). Popup: unter jeder
   Einstellung ein Etikett (`.opt-origin`, Klassen `std`/`integ`/`own`)
   mit Standardwert, Erklärung im Tooltip; Auswahl "Wie Integration (…)".
   Die Verbindungsart hat ihre Herkunft schon in der Kachel.
   Erledigt mit `0.32.0`: Punkt 4 Variante A. Das Panel liest aus
   `matter/node_diagnostics` (schon für die Funkart) zusätzlich `node_type`
   (Werte des Matter-Servers `end_device`, `sleepy_end_device`,
   `routing_end_device` = Router/Leader, `bridge`, `unknown`; geprüft an
   python-matter-server 8.1.2) und `network_name` (Thread-Netzname bzw.
   WLAN-SSID); Kacheln "Thread-Rolle" (nur Thread, nur bekannte Rollen) und
   "Netz" (Thread und WLAN) im Abschnitt "Verbindung"; Zwischenspeicher
   `_matter` mit `{type, role, network}`. Verbindungsart von Hand hat
   weiter Vorrang. Nicht an einem echten Matter-Gerät geprüft (im Test-HA
   gibt es keinen Matter-Server), nur im Nachbau.
   Erledigt mit `0.33.0`: Punkt 10 Variante A. Modul `ai_assessment.py`:
   `build_facts` (Fakten eines Geräts aus `async_list_devices`, ohne IDs,
   Entitäten, Adressen), `build_instructions` (Englisch, Antwort in der
   Sprache des Panels, erste Zeile = Überschrift), `_generate` (ruft
   `ai_task.async_generate_data`, 90 s Zeitlimit, Fehlercodes `no_ai_task`,
   `timeout`, `failed`; Tests ersetzen es), `async_assess`. WebSocket
   `device_panel/ai_assess` (nur Admin, nur mit Option `ai_assessment`);
   Option `ai_task_entity` (leer = Standard von HA); `get_options.catalog.
   ai_tasks`; `list_devices.ai_assessment`. Panel: Abschnitt
   "KI-Einschätzung" in den Einstellungen, Knopf und Karte im Popup
   (Zustand je Gerät nur im Speicher, `_ai`). Nicht gegen einen echten
   KI-Anbieter geprüft: `tests/test_ai_assessment.py` ruft die echte
   `ai_task`-Komponente mit einer Ersatz-Entität auf (dafür zuerst
   `homeassistant` einrichten), im Test-HA nur der Fehlerpfad.
   `0.33.1` (Rückfrage des Nutzers): Texte "Inhalt der Ausfall-Meldung"
   und Batterie-Warnung getrennt erklärt; Puls-Kachel stabil.
   Erledigt mit `0.34.0` (Nutzer, 2026-10-04, Mockups `notify-v2/` und
   `notify-v3/`; Wunsch: Push, Ausfall und Batterie an einem Ort, damit
   sofort klar ist, wann welche Meldung kommt): Abschnitt "Überwachung und
   Meldungen" (Variante C ausgebaut, Integrationen als eigener Reiter mit
   Detail), "Integrationen" nur noch "Anzeigen", Batterie-Push pro
   Integration, Inhalt der Batterie-Meldung wählbar, "Erst melden nach"
   nicht kürzer als "Ausgefallen nach" (0 entfällt, Speichern gesperrt,
   alte Werte gelten als "Ausgefallen nach"). Der Nutzer hat weitere
   Punkte angekündigt. `0.34.1` (Wunsch des Nutzers): Puls abschnittweise
   gefärbt, rot über 0, grün nur auf 0 (0.34.0 färbte die ganze Kurve grün,
   sobald gerade niemand fehlte); ohne Release, in `1.0.0` enthalten.
   `1.0.0` (Nutzer, 2026-10-04, `docs/mockups/content-v1/`, A): "Geräte im
   Panel" und "Darstellung" ersetzen "Integrationen", "Gerätetypen",
   "Verbindungsart", "Anzeige" und "Ausgeblendete Geräte" (verworfen: B
   nur Ausnahmen mit Auswahl "Ausblenden …"). `1.1.0` (Wunsch des Nutzers):
   Knopf "Alle zurücksetzen" im Reiter "Integrationen" (Aktion
   `integ-reset-all`, setzt die fünf Optionen pro Integration im Entwurf
   leer; Geräte mit eigener Einstellung bleiben). Die Liste der
   Filter-Chips (`_connCatalog`) zeigt alle Arten aus `CONN`, auch ohne
   Geräte (Wunsch des Nutzers). `1.1.0` blieb ohne Release, in `1.2.0`
   enthalten. `1.2.0` (Nutzer, 2026-10-04, `docs/mockups/ai-v1/`, A):
   Profi-Modus der KI-Einschätzung: Option `ai_prompt` (leer = Standard),
   Vorlage mit `{language}` und `{facts}` in `ai_prompt.py`
   (`DEFAULT_PROMPT`, `prompt_problem`, `render_prompt`), WebSocket
   `device_panel/ai_prompt_preview` (nur Admin, schickt nichts an die KI),
   `get_options.ai_prompt_default`; Panel: Fenster `dialog.prompt-dlg`
   (`_openPrompt`, `_renderPrompt`, `_promptPreview`). Der Optionsdialog von
   HA hat dafür kein Feld. `1.2.0` blieb ohne Release, in `1.3.0` enthalten.
   `1.3.0` (Nutzer, 2026-10-04): die Fakten der KI listen die anderen
   ausgefallenen Geräte der Integration (`same_integration_offline_devices`,
   Name, Bereich, Minuten, längste zuerst, höchstens `SAME_OFFLINE_MAX` = 10);
   die Hinweise `aiNote` und `optAiInfo` nennen es. `1.4.0` (Nutzer,
   2026-10-04): neuer `DEFAULT_PROMPT` (vom Nutzer im Profi-Modus getestet,
   Regeln, Bedeutung der Fakten, Reihenfolge der Ursachen, Antwort mit
   Prüfschritten und Sicherheit); Fakten `signal.weak` (`signal_weak`,
   Schwellen `SIGNAL_WEAK_DBM`/`SIGNAL_WEAK_LQI` wie `sigLevel` im Panel,
   mit `own_threshold`), `battery_powered`, `same_area_other_devices` und
   `same_area_offline_devices` (alle Integrationen, ohne deaktivierte und
   nicht überwachte).
   Batterie-Prognose (`1.5.0`, Nutzer, 2026-10-04, ohne KI):
   `battery_history.forecast()` rechnet immer aus höchstens 365 Tagen seit
   dem letzten Wechsel (Tagesmittel, kleinste Quadrate, Spanne aus dem
   Standardfehler der Steigung) bis zur Warnschwelle des Geräts
   (`device_battery_threshold`; ohne Warnung bis 0 %), unabhängig vom
   Zeitraum-Reiter; `async_battery_history` liefert das Feld `forecast`.
   Zustände `none`/`short`/`flat`/`reached`/`ok`; Panel `_batForecastHtml`,
   Strings `batFc*`, Simulator `__batForecast` und `batForecast()`.
   KI-Fakten `1.6.0` (Nutzer, 2026-10-04; "Funkstandard" = Verbindungsart):
   `same_area_devices` (ersetzt `same_area_offline_devices`; `_peer`,
   `_peer_rank`, höchstens `SAME_AREA_MAX` = 15), `same_area_same_connection`,
   `same_hub_other_devices`/`same_hub_offline_devices` (über `via`, nach
   Name), `same_model_other_devices`, `went_offline_within_5_min_of_this_device`
   (`SAME_TIME_SECONDS` = 300), `last_7d` und `battery_forecast` (beide aus
   `_extras`, async: Protokoll 7 Tage und `async_battery_history` 365d).
   `DEFAULT_PROMPT` (1.6.0: 3638 Zeichen; Grenze `AI_PROMPT_MAX`); die Kopie im
   Simulator (`AI_PROMPT_DEFAULT`) muss nachgeführt werden.
   Gruppen als Variablen `1.7.0` (Nutzer, 2026-10-04): `ai_prompt.FACT_GROUPS`
   (device, history, battery, signal, integration, area, hub, model; jeder Fakt
   genau eine Gruppe, ein Test prüft das), Platzhalter `{facts_<gruppe>}`;
   `prompt_problem`: zuerst unbekannt, dann "no_facts" (weder `{facts}` noch
   Gruppe); `render_prompt` ersetzt in einem Durchgang (Regex), Gruppe ohne
   Fakten = `{}`. Panel: `PROMPT_GROUPS`/`PROMPT_VARS`, `promptVarInfo`,
   `promptVarsHint`; Simulator `promptProblem` nachgeführt.
   Batterie 12 Monate `1.8.0` (Nutzer, 2026-10-04): Fakt
   `battery_last_12_months` (`battery_year()` aus dem Batterie-Verlauf 365d,
   `_extras` liefert `battery_year`; Gruppe `battery`); Standard-Prompt
   (3941 Zeichen) verlangt einen Satz dazu; `AI_PROMPT_MAX` 6000 (Panel
   `PROMPT_MAX`, Simulator nachgeführt).
   Filter "Integration" `1.9.0` (Nutzer, 2026-10-04, "wie Bereich"): Chip
   `chip area integ` (`_integChipHtml`, `data-integ-open`/`data-integ-clear`),
   Ansicht-Feld `integs` (Domains, `AREA_NONE` = ohne Integration);
   Popover und Blatt teilen sich mit dem Bereich (`_pickKind`, `_pickGroups`,
   `_pickPicked`, `_setPick`, Textschlüssel `integ*`); `_scopePass` =
   Bereich und Integration, `_scoped()`, `_scopeText()` für Kopf und Puls-Fenster;
   Zahlen in beiden Auswahlen zählen den jeweils anderen Filter mit.
   Unsichere Prognose `1.10.0` (Nutzer, 2026-10-04): `battery_forecast_fact()`
   liefert `uncertain` und `uncertain_reasons` (Sicherheit nicht "high",
   `accelerating`, unter `FORECAST_DAYS_OK` = 30 Tage Verlauf), `days_range`,
   `days_of_history`; Status "short" wird als Fakt gemeldet. Standard-Prompt
   (4282 Zeichen) verlangt grobe Spanne, nie ein festes Datum, und senkt die
   eigene Sicherheit der KI. Simulator-Kopie nachgeführt.
   Weitere Chips ausblenden `1.11.0` (Nutzer, 2026-10-04, global): Option
   `hide_chips` (`CHIP_KEYS`: area, integration, problems, batteries, battery,
   signal, update, override, new; Validierung `options_api._chips`, feste
   Reihenfolge; auch im HA-Optionsdialog); `list_devices` liefert
   `hide_chips`. Panel: `_hideChips`, `_dropHiddenFilters()` hebt Filter
   ausgeblendeter Chips auf (Probleme, Hinweis, Bereich, Integration),
   Tabelle "Weitere Chips" in Darstellung › Filter-Chips (`CHIP_OTHER`,
   `chipOther`), Trenner nur, wenn "Nur Probleme" oder ein Hinweis erscheint.
   Gruppen/Liste `1.12.0` (Nutzer, 2026-10-04, Variante A): der Schalter
   (`view.flat`) steht nicht mehr in der Chip-Zeile (`_flatSegHtml` entfernt),
   sondern zuoberst im Dialog `cols-dlg` (Desktop) und weiter im Blatt "Ansicht"
   (Handy); `_vseg()` teilen beide; "Standard wiederherstellen" setzt auch `flat`.
   Zurück von der HA-Geräteseite `1.12.2` (Nutzer, 2026-10-05; Pfeil oben links
   landete in der HA-Geräteliste, App und Browser): Ursache im HA-Frontend
   20260930: die Geräteseite hat `back-path="/config/devices/dashboard"`,
   `goBack()` geht nur bei `history.state.from` im Verlauf zurück, sonst
   `navigate(backPath)`. `_navigate()` legt den Eintrag deshalb wie HAs
   navigate() an (`pushState({from: pathname})`). Geprüft in der Testumgebung mit
   beiden Frontends (Wheel `home-assistant-frontend` 20260930.0 über
   `pip download --python-version 3.14` holen, nach `hass_frontend`
   entpacken, HA mit `--skip-pip`). `historyBack=1` aus 1.12.1 wirkte nicht und
   ist wieder entfernt.
   Reihenfolge aller Chips `1.13.0` (Nutzer, 2026-10-05, "Batterie ganz oben";
   Entscheid: alles frei, Verbindungsarten als ein Block): Option `chip_order`
   (`const.CHIP_ORDER_KEYS` = `CHIP_KEYS` mit `connections` an Stelle 3;
   `options_api.chip_order`, Reihenfolge bleibt, Doppelte fallen weg; leer =
   Standard, nicht genannte folgen in der Standardfolge; nicht im
   HA-Optionsdialog, bleibt dort erhalten). Panel: `chipOrder()` ergänzt die
   Folge, `_chipsHtml` baut jeden Chip als Stück und setzt Trenner nur um
   `connections` neben sichtbaren Nachbarn; Einstellungen: `exTable(..., drag)`
   nimmt jetzt den Optionsnamen (`data-drag`, `data-drag-list`), feste Zeile
   `fixed` (Schalter an, ohne `data-list`), `_dragOrder()`; Standardfolge wird
   als `[]` gespeichert. Tests: `chiporder-e2e.mjs`, `test_update_check.py`.
   Geräte, die gerade laden `1.35.0` (Nutzer, 2026-10-10, Mockup `charging-state-v1`, B in der Liste, C bei gewähltem Chip):
   `ChargeNotifier` beobachtet jetzt alle überwachten Geräte mit Batterie (Push nur für die eingeschalteten, `_on_state`);
   `step()` führt zusätzlich `peak` und `up_at`; `charging()` (Anstieg >= `charge_rise`, nicht voll, Anstieg in den letzten
   `CHARGE_STALE` = 2 Std., Rückgang um `CHARGE_DROP` = 5 Punkte beginnt neu) und `charging_of()` (Ladeanzeige-Entität geht
   vor: `charging_entity()`, Binärsensor battery_charging oder Companion `_battery_state`). `devices._charging()` liefert
   `charging` {level, from, since, source} in `list_devices`. Chip `charging` (`CHIP_KEYS`, `HINTS`, `CHIP_OTHER`,
   `CHIP_DEFAULT`), `_chargingPillHtml`, `_chargingInfoHtml`, Chip-Ansicht flach nach Stand. Simulator `window.__charging`.
   Tests `test_charge.py`, `chargechip-e2e.mjs`. Unterreiter Laden: Zeitstrahl mit `charge_rise` (Feld) und
   `charge_full` (Auswahl `data-cfull`) im Zeitstrahl wie bei der Warnung (`_chargeHtml`, `.mtl-mk .opt-select`). X in den Suchfeldern der Listen und Auswahlfenster: `_fieldClearHtml`,
   `data-lclear` / `data-area-search-clear`, `.field-clear`.
   Lademeldung pro Gerät (eigene Werte, 1.35.0): `device_settings` `charge_full` {Gerät: 90..100} und `charge_rise`
   {Gerät: 5..80} (`.storage/device_panel.devices`), `devices.device_charge_opts()` mischt sie in die Optionen für
   `ChargeNotifier` (Push und "lädt"); WS `set_device_settings`; Popup `dev-charge-full`, `dev-charge-rise`,
   `dev-charge-rise-val`. Tests `test_charge.py`, `charge-e2e.mjs`.
   Pro Integration (1.36.0): Optionen `charge_full_integrations`/`charge_rise_integrations` ({Domain: Wert}, `options_api.charge_map`),
   `devices.charge_values()` (Gerät > Integration > global), `charge_default` mit `full_integration`/`rise_integration`;
   Panel `data-cfull-integ`/`data-crise-integ` im Integrations-Detail (Auswahl mit Stufen), `INTEG_OWN_MAPS`.
   Fehler 1.36.0 (Nutzer, Kühlschrank-Sensor mit Knopfzelle als "lädt" markiert): `ChargeNotifier.charging_of()` nimmt den Stand nur noch,
   wenn `enabled()` (Lademeldung für das Gerät) gilt; die Ladeanzeige des Geräts gilt weiter immer. Test `test_charging_flag_in_list_and_entity_wins`.
   Reiter im Geräte-Popup `1.37.0` (Nutzer, Mockups `popup-tabs-log-v1`, R3): `_renderDevice()` baut `ov` (Statistik, KI, Verbindung,
   Gerät; Typ und Verbindungsart nur als Text), `set` (`_typeSelHtml(d, true)`/`_connSelHtml(d, true)` + `_deviceNotifyHtml`) und `ent`
   (Entitäten); Zustand `_devTab` (öffnet immer auf "ov", Knopf `data-dlg="tab"` mit `data-tab`), Zähler `devOwnCount(d)` am Reiter
   (Punkt über `.sub-tab.chg`). Tests tippen zuerst `dialog.device [data-tab="set"]`. Hinweis: das geschlossene Popup behält sein
   HTML, `.sub-tab` darum in Tests immer mit `dialog.settings` einschränken.
   Protokoll `1.38.0` (Nutzer, Mockups `popup-tabs-log-v1`, P1): Backend `activity.py` (Ringspeicher der letzten 500 Einträge im
   Arbeitsspeicher, `record(hass, severity, cat, code, name, device_id, **args)`, Texte DE/EN in `TEXTS`, Debug-Einträge nur bei
   eingeschaltetem Schalter, Eintrag geht zusätzlich ans Python-Protokoll); Einträge in `push.py` (jeder Versand), `charge.py`
   (beobachtet, lädt, voll, aus/kein Ziel, Debug je Stand), `outage.py` (`_log_flush`), `battery.py` (`_log_new`), `newdevice.py`,
   `updates.py`, Start in `__init__.py`; WS `get_log`/`set_log`/`clear_log` (Admin). Panel: Knopf `.log-btn` links vom Zahnrad
   (eigene Klasse, damit `.gear-btn` in den Tests das Zahnrad bleibt), `dialog.log-dlg` mit `_openLog`/`_renderLogFrame`/
   `_renderLogBody` (Kopf und Suche nur beim Öffnen, damit die Eingabe das Nachfragen alle 4 s übersteht), Zeile mit Gerät
   öffnet `_openDevice` über dem Protokoll. Tests `test_activity.py`, `log-e2e.mjs`; Simulator `window.__log`.
   "Voll ab" mit Stufen und eigenem Wert `1.39.0` (Nutzer): Stufen 100, 95, 90, 80 (`CHARGE_FULL_PRESETS`) oder "Eigener Wert" (Zahlenfeld,
   50 bis 100, `INT_RANGES[CONF_CHARGE_FULL]`), im Popup (`dev-charge-full`, `dev-charge-full-val`), global (`data-cfull`, `_tlInput(d, "charge_full")`)
   und pro Integration (`data-cfull-integ`, `data-cfull-integ-val`); ein Wert ausserhalb der Stufen gilt als eigener. `charge.step()`: Ersatzregel
   nur bei Sprung über `min(CHARGE_JUMP_FROM, full - 10)`. Tests `chargefull-e2e.mjs`, `test_charge.py`.
   Ladung beendet `1.40.0` (Nutzer): `ChargeNotifier.check_stalls(now)` (Termin jede Minute, `_on_tick`): Gerät, das nach dem Stand lädt, mit
   eingeschalteter Lademeldung, ohne eigene Ladeanzeige und seit `charge_stall` Minuten (Standard 15, 5..120) ohne Anstieg (`up_at`), bekommt den
   Merker `stopped` (`charging()` gibt dann None; ein Anstieg löscht ihn in `step()`); Protokoll `charge_stopped_*`, Push `_async_push_stop` nur mit
   `notify_charge_stop` (Standard aus). Panel: Zeilen in Batterie › Laden. Tests `test_charge.py`, `charge-e2e.mjs`.
   Ladung beendet pro Integration und Gerät `1.41.0` (Nutzer): Optionen `charge_stall_integrations` ({Domain: Minuten}, `charge_map`) und
   `charge_stop_integrations` ({Domain: bool}, `options_api.bool_map`); Geräte-Einstellungen `charge_stall` ({Gerät: 5..120}) und `charge_stop` ({Gerät: bool})
   in `.storage/device_panel.devices`; `devices.charge_stop_values()` und `device_charge_opts()` (Gerät > Integration > global) liefern `charge_stall` und
   `notify_charge_stop`, `check_stalls` nutzt sie je Gerät; `charge_default` hat `stall`, `stop`, `stall_integration`, `stop_integration`. Panel: Popup
   `dev-charge-stall`, `dev-charge-stall-val`, `dev-charge-stop`; Integrations-Detail `data-cstall-integ`, `data-cstop-integ`. Tests `chargestop-e2e.mjs`, `test_charge.py`.
   Wischen im Popup `1.41.0` (Nutzer, Video nicht angekommen, Ursache nur vermutet): `_renderDevice(soft)` und `_renderLogBody(soft)` bauen beim
   Abfragen nicht neu auf, solange `_dlgBusy()` gilt (Berührung aktiv oder weniger als 0,8 s her, Scroll/Wheel im Fenster);
   `_trackBusy(dlg)` setzt die Merker. Nur der Abfragepfad ist weich, eigene Aktionen bauen sofort neu auf. Test `busy-e2e.mjs`.
   Material nachgeschärft und Liste angepasst `2.0.1` (Nutzer nach Test): Blatt 64 %, kräftigere Oberkante, Liste (`.toolbar h1`, `.hero > *`, `.chips`, `.cards .gh`) im selben Block von `styles.js`.
   Material-Look `2.0.0` (Nutzer, Schritt 1 von 2, Mockups `docs/mockups/apple-design-v1`, Variante B; Skill `.claude/skills/apple-design`): Block am Ende von `styles.js`
   (durchscheinende Blätter mit `backdrop-filter`, nur unter `@supports` und `not (prefers-reduced-transparency)`, Druck-Rückmeldung unter `not (prefers-reduced-motion)`).
   Nur Stile. Schritt 2 offen: ziehbares Blatt mit Federn (Prototyp `prototype.html`), mit Schalter zum Abschalten und Touch-Test (iPhone-Scrollproblem!).
   Zurück: v1.44.0. Als Vorabversion veröffentlichen (Nutzer legt den Tag an).
   Reiter umbrechen `1.44.0` (Nutzer, Mockups `docs/mockups/tabs-style-v1`; der Nutzer wählte das bisherige Segment-Aussehen): `.mon-tabs, .sub-tabs { flex-wrap: wrap }`,
   `.mon-tab, .sub-tab { flex: 1 0 auto; white-space: nowrap }`; das seitliche Scrollen der Reiterzeile (1.42.0) entfällt. Test `levels-e2e.mjs`.
   Abschnittstitel `1.43.0` (Nutzer): ein Stil `.set-title` (= `.mon-grp`, `.ex-title`; 18 px fett mit Akzentbalken), Helfer `ttl(key)` in `_settingsBodyHtml`; neue Titel
   `ttlShow`, `ttlIntegShow`, `ttlTypes`, `ttlHiddenDevs`, `ttlAiShow`, `ttlAiTask`, `ttlAiPrompt`, `grpTarget`; Verbindungsart/Empfang-Köpfe sind Titel (nicht mehr `.bat-own`).
   Gleiche Reiter auf allen Ebenen `1.42.0` (Nutzer, "überall genau gleich aufgebaut"): Ausfall | Batterie | Laden | Neu | Empfang | Geräte.
   Global: "Laden" ist ein eigener `mon-tab` (`MON_TAB_KEYS.charge`, vorher Unterreiter `bat_charge`; die Tab-Zeile scrollt seitlich, `.mon-tabs`,
   der gewählte Reiter wird in `_renderSettings` zentriert). Integration: `_integDetailHtml` baut je Reiter `outHtml/batHtml/chgHtml/newHtml/sigHtml/devsHtml`
   mit der Grafik des globalen Reiters (wirksame Werte), `st.sub.integ` (`data-set="isub"`), Punkt `.chg` = eigene Einstellung der Integration.
   Gerät: `_deviceNotifyHtml` sammelt die Zeilen in `parts.out/bat/chg/sig`, Unterreiter `data-dlg="stab"` (`this._devSub`, beim Öffnen "out"), Grafik aus den
   wirksamen Werten des Geräts (`offline_default`, `battery_default`, `charge_default`), Hinweis `devNoBattery`/`devNoSignal`, wenn das Gerät es nicht kann.
   `.dev-tabs::after` blendet durchlaufenden Inhalt weich aus. Tests `devset-e2e`, `charge-e2e`, `integ-e2e`, `overview-e2e` u. a. angepasst.
   Emoji in Push-Titeln `1.41.0` (Nutzer): erstes Zeichen jedes Titels in `push.py` `TEXTS` (`*_title`, `*_title_many`, `update_title`), dieselben Emoji in den
   Panel-Vorschauen (`pv*Title` in `strings.js`); dieselben Emoji vorne an den Titeln der anhaltenden Benachrichtigungen (`*_persistent_title`). Tests passen die erwarteten Titel an.
   Ladebalken mit Ziel `1.41.0` (Nutzer, Mockup `charge-target-v1`, C): `charging()` liefert `full` (Voll ab des Geräts), `_chargeBarHtml(c)` zeichnet Rest/Strich/Zahl
   (`.chg-rest`, `.chg-tick`, `.chg-goal`, `.has-goal`), in der Liste (Chip "Lädt") und als `extra` der Batterie-Kachel im Popup. Test `chargechip-e2e.mjs`.
   Log-Chips `1.41.0` (Nutzer): `.lg-chips .chip:first-child` ist sticky (deckender Hintergrund). Test `log-e2e.mjs`.
   Batterie-Schwelle ab 1 % `1.41.0` (Nutzer): `INT_RANGES[CONF_BATTERY_LOW] = (1, 50)` (vorher 5), Panel `[1, 50]` (Popup, global, pro Integration), Simulator
   und Texte (`battery_map` "1 bis 50"); Tests `test_battery.py`, `devset-e2e.mjs`, `settings-e2e.mjs`.
   Feste Höhe der Fenster `1.41.0` (Nutzer): `dialog.device`, `.settings`, `.stat-dlg`, `.pulse-dlg`, `.area-sheet`, `.prompt-dlg` haben eine feste Höhe
   (Desktop `min(780px, 100% - 48px)`, Handy 92 %, Statistik 86 %), Flex-Spalte mit `.dlg-body { flex-grow: 1 }`, damit die Knöpfe unten bleiben und der
   Inhalt den Rest füllt. Fenster mit gleichbleibendem Inhalt (`view`, `cols-dlg`) bleiben wie sie sind. Test `dlgheight-e2e.mjs`.
   Übersicht mit allen Meldungen `1.34.0` (Nutzer, 2026-10-10): `_monOverviewHtml` hat fünf Zeilen (`lane(...)`: Ausfall,
   Batterie, Laden `data-lane="charge"`, Neue Geräte, Updates); `lane()` nimmt `sub` (Unterreiter, `data-sub` am
   "Ändern"-Knopf, der Handler setzt `st.sub.battery`) und `id`. Strings `laneCharge`, `tlCharge*`, `tlUpd*`, `laneUpd*`.
   Test `overview-e2e.mjs`, `newdevices-e2e.mjs` (fünf Zeilen).
   Lademeldung pro Integration auch im Reiter Integrationen `1.33.0` (Nutzer, 2026-10-10): Schalter `data-cinteg` in
   `_integDetailHtml` (Gruppe Batterie), gleicher Wert wie die Liste im Unterreiter Laden (`charge_integrations`);
   `INTEG_OWN_LISTS` enthält `charge_integrations` (Zurücksetzen = aus), `_integItems` zeigt "Laden an" (`diffCharge`).
   Test `charge-e2e.mjs`.
   Reiter Batterie `1.32.0` (Nutzer, 2026-10-10, Mockup `battery-layout-v1`, C): Unterreiter "Warnung | Laden"
   (`st.sub.battery` = `bat_warn`/`bat_charge`, `SUB_TAB_KEYS`, Handler `data-set="subtab" data-group="battery"`);
   "Abweichungen" heissen `grpDiffBat` ("Abweichungen von Schwach ab") und stehen bei der Warnung; `_chargeHtml`
   ohne Überschrift. Test `charge-e2e.mjs`.
   Fehler `1.31.1` (Nutzer, 2026-10-10, hohe Priorität): Panel lud seit HA 2026.10 langsam/gar nicht. Ursache:
   `DeviceEntry.config_entries`/`primary_config_entry` melden ab 2026.10 zur Laufzeit (`report_usage`); das
   Panel las sie hundertfach je Abfrage. Neu `compat.device_entry_ids()` / `device_primary_entry_id()`
   (`config_entry_id`, Rückfall `config_entries`); `tests/test_compat.py` verbietet direkte Lesezugriffe.
   Ursache durch das Log des Nutzers bestätigt (Logger homeassistant.helpers.frame: Warnungen zu
   `config_entries`, `primary_config_entry` und `device_registry.devices.values()`); zweite Stelle: neu
   `compat.registry_devices()`. Nicht gegen HA 2026.10 selbst getestet (nur 2026.2.3 verfügbar).
   Update-Erinnerung pro Eintrag `1.31.0` (Nutzer, 2026-10-10): `updates.catalog(hass)` liefert alle `update.*`-Entitäten
   (`id, name, kind, platform, installed, latest, available`, nach Art und Name) als `catalog.updates` in `get_options`;
   Optionen `updates_exclude`/`updates_include` (Entitäts-IDs, `options_api.update_ids`); `updates.is_wanted()`: Ausnahme
   vor Art. Panel: Liste im Reiter "Updates" (`data-uitem`, Suche `updates`, Normalisierung `_normalizeUpdateItems`),
   Vorschau mit den echten offenen Updates. Art "Add-ons" heisst "Apps (Add-ons)". Tests `test_updates.py`, `updates-e2e.mjs`.
   Lademeldung `1.30.0` (Nutzer, 2026-10-10, Mockup `charging-v1`, Konzept `docs/CONCEPT-laden-updates.md`):
   `charge.ChargeNotifier` beobachtet die Batterie-Sensoren (`battery_entity`), `step()` merkt den tiefsten Stand
   seit dem Entladen; Anstieg >= `charge_rise` (2..80 seit 1.42.0, Standard 20) = lädt, Push bei Stand >= `charge_full`
   (90..100, Standard 100); Ersatzregel: Sprung von < 90 auf >= voll (`CHARGE_JUMP_FROM`), wieder scharf bei
   Stand < voll - `CHARGE_REARM`. Schalter `notify_charge` (aus), Integrationen `charge_integrations`, pro Gerät
   `charge` (true/false/None) in `.storage/device_panel.devices` (Gerät geht vor); Merker in
   `.storage/device_panel.charge`. Ladeanzeige-Entität (Konzept Regel 1) bewusst nicht umgesetzt. Panel:
   `_chargeHtml` im Reiter "Batterie" (Voll ab `data-cfull`, Anstieg, Integrationen `data-cinteg` mit Suche
   `charge`, Vorschau), Popup-Zeile `dev-charge` (nur mit Batteriestand). Tests `test_charge.py`, `charge-e2e.mjs`.
   Update-Erinnerung `1.29.0` (Nutzer, 2026-10-10, Mockup `charging-v1`, Konzept `docs/CONCEPT-laden-updates.md`):
   `updates.UpdateNotifier` hört auf `update.*` (EVENT_STATE_CHANGED), Modi `instant` (Sammelfenster
   `updates_window`), `daily`/`weekly` (`updates_time`, Montag), Arten `updates_kinds` (core/addons über
   Plattform `hassio`, `hacs`, `devices`), Merker `{Entität: {v, at}}` in `.storage/device_panel.updates`,
   `updates_repeat` (nie/3d/7d). Standard täglich 09:00, aus. Panel: Reiter "Updates" (`_monUpdatesHtml`,
   `MON_TAB_KEYS.updates`, Vorschau mit Beispielen); Abschnitt "Updates" heisst "Panel-Version". Tests
   `test_updates.py`, `updates-e2e.mjs`.
   Suchfeld in langen Listen `1.28.0` (Nutzer, 2026-10-10, Mockup `settings-search-v1`, A): `_searchHtml(key, n)`
   (ab 8 Einträgen) und `_applyListSearch(root)`; Zeilen in Behältern `.srch-rows[data-srch]` (exTable ohne
   Ziehen, `conn`, `integ`, `ovr-*`), `hidden` per Eingabe ohne Neuaufbau, Suchtext in `st.search`. Test `listsearch-e2e.mjs`.
   Grund der Warnung im Popup `1.27.0` (Nutzer, 2026-10-08, Mockup `warn-reason-v1`, K2): `why`-Marken
   (`.why-tags`) unter dem Namen für instabil, schwachen Empfang, Batterie niedrig (ersetzen die Pille
   "Instabil"); `_statTile/_staticTile(..., warn)` setzen `.st-tile.warned` (gelber Rahmen, Punkt per `::after`).
   Strings `warnWeakSignal`, `warnBatteryLow`. Test `warnwhy-e2e.mjs`.
   Kopf auf dem Handy `1.26.0` (Nutzer, 2026-10-07, Mockup `docs/mockups/hero-mobile-v1`, V2): bis 600 px
   stehen "Verfügbarkeit" (`.kt.ring`, Ring 62 px, Text über `.rtxt` mit `display: contents` ins Raster) und
   "Gerade ausgefallen" (`.kt.offl`) je halbe Breite nebeneinander, der Puls (`.kt.pul`) ist eine schlanke
   Zeile (Raster: Titel und Hinweis links, Kurve rechts, `.pticks` aus, `.inc-text` aus). Kurzfassungen
   stehen doppelt im Markup und werden per CSS umgeschaltet (`.kwarn .w-long/.w-short`, `.olist .more-long/
   .more-short`, Text `warnShort`); Liste auf dem Handy nur die zwei längsten Geräte. Der Text des
   Sammelausfalls (`_incidentHtml`) steht zusätzlich im Puls-Fenster (bis 3). Tablet und Desktop unverändert.
   Test: `hero-mobile-e2e.mjs` (iPhone 17, 375 pt, Grenze 600/601 px); `filter-e2e.mjs` und `warn-e2e.mjs`
   angepasst. `docs/screenshots/*/overview-mobile.png` neu.
   Gerätetyp pro Integration `1.25.0` (Nutzer, 2026-10-06, ohne Mockup, nach dem Muster der Verbindungsart
   pro Integration): Option `type_integrations` {Domain: Typ} (`options_api.type_map`, auch im
   Optionsdialog); Vorrang in `devices.effective_type`: von Hand am Gerät, dann
   `devices.integration_type` (primäre Integration), dann Erkennung. `list_devices` liefert `type`
   (wirksam), `type_auto`, `type_manual` und neu `type_integration`; Ausschlüsse nach Typ und der
   Katalog der Typen rechnen mit dem wirksamen Typ. Der Typ gilt nur im Panel (nicht im HA-Register).
   Platzierung nach Bildschirmfoto des Nutzers: Spalte "Typ" in der Liste der Integrationen
   (Reiter "Integrationen" von "Geräte im Panel", `SUB_TAB_KEYS.integrations` enthält
   `type_integrations`), nicht im Reiter "Typen". Panel: `exTable(..., extra)` (die
   Auswahlspalte `.ex-col.sel` aus 0.30.0, Handy: Auswahl mit Beschriftung unter dem Namen)
   mit `typeExtra`, Erkennung je Zeile aus `_typeIntegInfo()`, festgelegte Integrationen ohne
   Geräte bleiben zum Zurücksetzen in der Liste; Popup "Wie Integration: X" (`typeAutoInteg`,
   `typeByInteg`), Zusammenfassung `sumTypeInteg`. `.ex-row:has(.ex-col.sel) .ex-name` bricht
   lange Erkennungstexte um, statt Schalter oder Auswahl zu verdrängen. Simulator: `applyTypes()`. Tests:
   `test_type_integration.py`, `typeinteg-e2e.mjs`.
   Push bei neuen Geräten `1.24.0` (Nutzer, 2026-10-06, ohne Mockup, nach dem Muster von Ausfall und
   Batterie; Entscheide: nur Geräte ab dem Einschalten, Sammelfenster einstellbar, Override pro
   Integration): `newdevice.NewDeviceNotifier` lauscht auf `EVENT_DEVICE_REGISTRY_UPDATED` (action
   "create"), sammelt `new_window` Minuten ab dem ersten Gerät und meldet dann (`async_flush`: nur
   `devices.shown_devices`, nicht `new_exclude_integrations`; ein Gerät einzeln mit Tag
   `device_panel_new_<id>`, mehrere als Sammelmeldung `device_panel_new`); `new_persistent` legt
   eine Meldung `device_panel_new` mit den letzten 10 Geräten an (Wegklicken leert die Liste,
   `.storage/device_panel.new`, beim Entfernen der Integration gelöscht). Optionen `notify_new`,
   `new_window` (1..60), `new_persistent`, `new_fields` (`NEW_FIELDS`), `new_exclude_integrations`;
   `NEW_INSTALL_OPTIONS` schliesst "ibeacon" aus. Panel: Reiter "Neu" (`_monNewHtml`,
   `_newFieldsHtml`, `_newRows`, `MON_TAB_KEYS.new`), dritte Übersicht-Zeile, Schalter im
   Integrations-Detail, `_ptlHtml(rows, edit, zero)` mit Null "Gerät gefunden". Tests:
   `test_new_devices.py`, `newdevices-e2e.mjs`.
   Logos auch in den Einstellungen `1.23.0`: `_ibadge(domain, name)` ersetzt die Buchstaben-Kennzeichen
   (`.ibadge`, Listen der Integrationen); die Logos der Katalog-Integrationen werden beim Laden der
   Optionen vorab geladen (`_brandPreloadDomains`), spät eintreffende Ergebnisse zeichnen auch den
   offenen Einstellungsdialog neu. Test: `brand-e2e.mjs`.
   Logos der Integrationen `1.22.0` (Nutzer, 2026-10-06; Entscheid: Avatar ersetzen, lokal
   von HA): `_avatar` zeigt `/api/brands/integration/<Domain>/icon.png?token=` (HA >= 2026.3,
   Token per WebSocket `brands/access_token`, alle 10 Min. neu; im dunklen Design zuerst
   `dark_icon.png`); `_brandSrc/_brandProbe` laden jedes Logo einmal vor und merken ok/fail,
   ohne Dienst oder Logo bleibt das Verbindungs-Icon. Das Popup nutzt weiter das Typ-Icon.
   Simulator: `brands/access_token`, Route in `server.mjs` ("matter" ohne Logo, `?nobrands=1`
   wie eine ältere HA); die README-Bilder entstehen mit `nobrands`. Test: `brand-e2e.mjs`.
   Gerät umbenennen `1.21.0` (Nutzer, 2026-10-06, ohne Mockup): WebSocket
   `device_panel/rename_device` (Admin) setzt `name_by_user` im Geräte-Register, leer =
   zurück; `list_devices` liefert `name_original` und `name_custom`. Popup: Stift im
   Kopf (`_nameHtml`, `_renameStart/_renameSave/_renameCancel`, Zustand `this._rename`,
   Enter/Escape im Feld). Nur das Gerät, keine Entitäts-IDs. Tests: `test_rename.py`,
   `rename-e2e.mjs`.
   Paralleler Ausfall-Zeitstrahl `1.20.0` (Nutzer, 2026-10-06): `_ptlHtml(rows)` und
   `_outageRows()` ersetzen `_outageMarks()` (Übersicht, Reiter "Ausfall", Integration);
   `_ptlWidth()` rechnet die Länge, `_updateSettingsMeta` passt `--w` beim Tippen an.
   Der Batterie-Zeitstrahl nutzt weiter `_tlHtml`. Tests: `notify-`, `settings-e2e`.
   Startwerte für neue Installationen `1.18.0` (Nutzer, 2026-10-06, nach
   Bildschirmfotos der Einstellungen): Die Standardfolge der Chips ist fest
   (`CHIP_DEFAULT` im Panel; "Alle", Anheft-Marker, Integration, Neu, Ausgefallen,
   Warnungen, Batterie niedrig, Batterie, Bereich, Thread, WLAN, Bluetooth,
   Zigbee, LAN, Cloud, Matter, Netzwerk, Unbekannt, Z-Wave, Schwacher Empfang,
   Update verfügbar, Eigene Einstellung) und gilt, wo `chip_order` leer ist, auch
   für bestehende Installationen; nur eine eigene `connection_order` aus 1.12.0
   ohne `chip_order` behält die alte Anordnung. Inhalt der Meldungen und der
   ausgeblendete Chip "Eigene Einstellung" stehen als `const.NEW_INSTALL_OPTIONS`
   in den Optionen einer neu eingerichteten Instanz (`config_flow`, `options=`);
   bestehende Installationen behalten ihre Werte und den alten Standard
   (`DEFAULT_NOTIFY_FIELDS`, `DEFAULT_BATTERY_FIELDS`). Bereich und Z-Wave bleiben
   sichtbar (Entscheid des Nutzers). Dazu der Fehler, dass die Haftgruppe der
   Chip-Vorschau (sticky, z-index 2) beim Scrollen den Dialog-Kopf überdeckte:
   `isolation: isolate` am Streifen und z-index 4 für Kopf und Aktionsleiste.
   Tests: `chiporder-e2e.mjs` (Schritt 1b prüft die Überdeckung mit
   `elementFromPoint`), `test_init.py`; Standardfolge in `area-`, `chips-`,
   `hidechips-`, `integ-` und `table-e2e` nachgezogen.
   Empfang-Warnschwelle pro Funkart `1.17.0` (Nutzer, 2026-10-06: "Wi-Fi,
   Bluetooth und Zigbee separat", Sollwert und "Aus" dazu; ohne Mockup, auf
   Empfehlung): Optionen `signal_low` {Verbindungsart: Zahl oder "off"} und
   `signal_low_integrations` {Domain: {Verbindungsart: ...}} (`options_api.signal_map`,
   `signal_integrations_map`, `signal_default`; Zahl negativ = dBm, positiv = LQI).
   Geltung: Gerät (`signal_setting`) vor Integration vor global vor festem Standard
   (`SIGNAL_WEAK_*`); eine Zahl gilt nur, wenn ihr Vorzeichen zur Einheit des
   Geräts passt, "off" immer. `list_devices.signal_default` {value, source} je
   Gerät (wie `battery_default`); Panel: `sigOwn(d)` für `devSigLevel` und die
   Verlaufslinie, `sigDefaultOf()` für die Zeilen. Einstellungen: Darstellung ›
   Verbindungsart, Block `_sigGlobalHtml`; Integrations-Detail, Abschnitt
   "Empfang" (`_sigRowsHtml(d, dom)`, `data-sig-mode`/`data-sig` = "Domain|Art",
   Domain leer = global); Entwurf über `_setSig`, Prüfung `_sigInvalid()` (Bereich
   nach Einheit der Gruppe, `_sigGroups()` zählt Geräte mit Empfangswert je Art und
   Integration; die Art ist die des Backends (`connection`), nicht die verfeinerte des
   Panels: ein Matter-Gerät bleibt "matter"). Eine Änderung zählt pro Option, nicht pro Funkart. KI:
   `ai_assessment._signal_limit`. Tests: `test_signal_default.py`,
   `sigtype-e2e.mjs`, Simulator `signal_default`.
   Warnung statt Problem `1.16.0` (Nutzer, 2026-10-06, Mockups
   `docs/mockups/chip-warn-v1/`, V1; Entscheid A): Zwei Stufen. `devOffline(d)` =
   offline, `devWarn(d)` = instabil, Batterie niedrig, schwacher Empfang oder keine
   Daten (ohne Ausfälle; deaktivierte und nicht überwachte zählen nicht). Chips
   `offline` (neu, `const.CHIP_KEYS`, Ansicht `view.offline`, `_offlineOnly`) und
   `problems` (Schlüssel blieb, Anzeige "Warnungen"); beide mit Zahl, nur
   sichtbar, wenn sie zutreffen oder aktiv sind (`_chipsHtml`/`level()`);
   `_problemPass`: ist einer aktiv, zählt Ausfall bzw. Warnung, beide aktiv =
   beides (oder). Zeile `.kwarn` unten in der Kachel (`_heroHtml`, Klasse
   `.kt.offl` als Spalte, `data-warn-open` setzt "Alle" zurück und dann
   "Warnungen"). `chipOrder` ordnet `offline` in älteren Folgen vor `problems`
   ein. "Warnschwelle" in Texten (Panel, HA, README); Optionsnamen unverändert.
   Tests: neue Suite `warn-e2e.mjs`, angepasst `table-`, `hidechips-`,
   `chiporder-`, `signal-`, `override-`, `devset-`, `settings-e2e`.
   Chips anheften `1.15.0` (Nutzer, 2026-10-05, Mockups
   `docs/mockups/chip-pin-v1/`, B): `"pin"` ist ein Schlüssel in `chip_order`
   (`const.CHIP_ORDER_KEYS`), kein Chip; ganz vorn (Standard, fehlt er in älteren
   Folgen, setzt `chipOrder()` ihn nach vorn) = nichts angeheftet. `joinChips(order,
   parts, mode, mark)` setzt die sichtbaren Chips vor `pin` in `<span
   class="chip-pin">` (Modus "group"; Vorschau: Modus "mark" mit Pin-Zeichen);
   CSS: ab 600 px sticky links mit Schatten (`.chips.scrolled`), auf dem Desktop
   `display: contents`; `_guardPin()` löst die Gruppe ab 60 % der Leistenbreite
   (`.too-wide`). Einstellungen: `pinLine` in `exTable` (Linie mit Etikett und
   Griff), Vorschau zusätzlich als Handy-Leiste (`.chip-prev-strip`,
   `_renderSettings` scrollt sie einmal an). Tests: `chiporder-e2e.mjs`
   (Linie, Pfeiltasten, Haftgruppe, Grenze, Scrollen).
   Eine Liste für alle Chips `1.14.0` (Nutzer, 2026-10-05, Mockups
   `docs/mockups/chip-order-v3/`, D2; ersetzt den Block "connections" aus
   1.13.0): `chip_order` enthält `all`, jede Verbindungsart und die übrigen Chips
   (`const.CHIP_ORDER_KEYS`); `options_api._stored_chip_order` macht aus dem
   Block "connections" beim Lesen `all` plus `connection_order`;
   `connection_order` bleibt als Ausgangsfolge (HA-Optionsdialog), das Panel
   leert sie beim Ziehen. Panel: `chipOrder(order, connOrder, counts)` ergänzt
   fehlende Verbindungsarten nach Anzahl hinter die letzte bzw. hinter `all`
   (Gleichstand in der Reihenfolge von `CONN`), `chipKind()`/`joinChips()`
   setzen die Trenner (Auswahlfenster | `all` und Verbindungsarten | Probleme und
   Hinweise), `_chipsHtml` baut jeden Chip als Stück; Einstellungen: eine
   `exTable` mit `x.list` je Zeile (`hide_connections` für Verbindungsarten),
   `fixed` für `all` (Schloss `.fix-badge`), `allKey` "chips" für "Alle
   umschalten", `_chipPreviewHtml` (Vorschau `.chip-prev`), `_setChipOrder`
   (Standardfolge als `[]`). Tests: `chiporder-e2e.mjs` (Ziehen, Pfeiltasten,
   Trenner, Vorschau, Ausblenden, Zurücksetzen), `test_update_check.py`
   (Migration).
   Neustart im Update-Kasten `1.13.1` (Rückfrage des Nutzers, 2026-10-05, ob ein
   HACS-Update das eigene Update behindert): HACS selbst stört nicht
   (`restart` = HACS-`installed_version` > laufende Version aus
   `device_panel/version`, `in_progress` je Entität). Fehler im Panel:
   `v.restarting` wurde nie zurückgesetzt, HA lädt die Seite nach dem
   Neustart nicht neu, "startet neu…" blieb stehen (`version-e2e` umging das
   mit `_version = null`). Jetzt `restartFrom`/`restartAt`: `_loadVersion`
   beendet den Zustand bei anderer laufender Version oder nach
   `RESTART_WAIT_MS` (5 Min.), `_fetch` lädt nach der Rückkehr der Verbindung
   neu; lehnt HA ab (kein Verbindungsfehler), steht `restartError` in der Zeile.
   Kachel "Verfügbarkeit" (Rückfrage des Nutzers, 2026-10-04: 98,7 % trotz
   vollem Ring): Variante B gewählt, gross der Anteil jetzt wie der Ring,
   darunter "Ø 24 Std." (verworfen: A wie bisher, C Durchschnitt mit dem
   Gerät, das ihn drückt).
   Offene Backlog-Punkte: 1 Ursache, 2 Gesundheitswert, 3 Funkweg,
   6 Regeln, 8 Entitäten, 9 CSV-Export, 10b KI-Zusammenfassung im
   Puls-Fenster (optional); offen ist auch die Bestätigung des
   Empfangsverlaufs für ZHA.
   Als Nächstes, in dieser Reihenfolge (Nutzer, 2026-10-03):
   b. Erledigt mit `0.26.0`: Puls-Kachel öffnet das Fenster mit den
      Geräten, die in 24 Std. Unterbrüche hatten (`docs/mockups/pulse-v1/`,
      A).
   c. Erledigt mit `0.23.0`: einzelne Geräte ausblenden, Liste der
      ausgeblendeten in den Einstellungen zum Wiedereinblenden
      (`docs/mockups/hide-v1/`, A; nicht überwacht, keine Meldungen).
   d. Erledigt mit `0.26.0`: Spalten-Dialog wie HA "Anpassen" (Auge,
      Ziehgriff, "Standard wiederherstellen", "Fertig";
      `docs/mockups/customize-v1/`, A).
   e. Erledigt mit `0.23.0`: Filter "Bereich" (`docs/mockups/area-v1/`,
      A). Gruppieren und Sortieren nach Bereich (`docs/mockups/area-v2/`)
      nicht weiter verfolgt: Der Nutzer will Bereiche auswählen, nicht
      sortieren (2026-10-03).
   f. Erledigt mit `0.21.0`: Empfang-Warnung pro Gerät (Variante A,
      `docs/mockups/signal-v1/`), gespeichert in
      `.storage/device_panel.devices` "signal", `list_devices` liefert
      `signal_setting`; Bewertung im Panel (`devSigLevel`).
   g. Erledigt mit `0.22.0`: Batterie-Verlauf im Popup (Variante A,
      `docs/mockups/battery-history-v1/`, Achse 0–100 %), WebSocket
      `device_panel/battery_history` in `battery_history.py`.
   h. Erledigt mit `0.21.0`: neue Geräte 3 Tage markiert, Chip "Neu"
      (`list_devices`: `created_at`, `new` nach Serverzeit, aus der
      Geräte-Registry).
   Danach die Backlog-Punkte 5–7: Überwachungsebenen, Geräteansicht
   (Ursache, Funkweg, Empfangsverlauf, Gesundheit), Empfangs- und
   Batterieprotokoll; `docs/CONCEPT.md`, "Pflicht"; Vorlagen in
   `docs/reference/`.
3. Umsetzung nach dem Fahrplan in `docs/CONCEPT.md` (Abschnitt "Fahrplan"),
   der Reihe nach: Geräteliste mit Statistik, Spalten pro Benutzer,
   Einstellungsmenü, Update-Bereich, Geräteansicht, Verfügbarkeitsprotokoll,
   Push-Meldungen, Ideen. Vorlagen liegen in `docs/reference/`.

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
