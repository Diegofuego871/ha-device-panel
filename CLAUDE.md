# CLAUDE.md – HA Device Panel

Anweisungen für Claude Code in diesem Repository. Zuerst `docs/HANDOVER.md`
(Stand, nächste Schritte, Zweisprachigkeit), dann vor jeder Arbeit lesen,
zusammen mit `docs/CONCEPT.md`, `docs/LEARNINGS.md` und `docs/DESIGN.md`.

## Projekt

Home-Assistant-Integration (HACS, Domain `device_panel`) mit einem Panel, das
alle Geräte von Home Assistant zeigt: wer gerade ausgefallen ist, wie oft und
wie lange Geräte ausfallen, dazu Angaben wie Softwarestand, Hersteller und
Bereich. Vorbild in Aufbau, Arbeitsweise und Design ist die Integration
"UniFi Dynamic Clients" (Diegofuego871/unifi_dynamic).

## Sprache und Stil

- Kommunikation mit dem Nutzer: Deutsch, Schweizer Rechtschreibung (nie "ß",
  immer "ss"), präzise, ohne Füllwörter. Anführungszeichen: "".
- Zeitangaben an den Nutzer immer in Schweizer Zeit (Europe/Zurich: im Winter MEZ = UTC+1, im Sommer MESZ = UTC+2), nie in UTC. Gilt für
  jede genannte Uhrzeit (geplante CI-Prüfungen, Zeitpunkte aus Logs, Release-Zeiten). Auch bei `send_later` und geplanten Aufgaben die Zeit
  mit `[Europe/Zurich]` angeben und dem Nutzer die Schweizer Zeit nennen. Zeitstempel in Commits, Logs und Dateien bleiben unverändert.
- Code-Kommentare und Docstrings auf Deutsch. Kommentare erklären das Warum,
  nicht das Was.
- README in zwei Sprachen: `README.md` (Englisch) und `README.de.md`
  (Deutsch), gleicher Aufbau, gegenseitig verlinkt, immer beide im selben
  Commit.
- Handbuch in zwei Sprachen: `docs/MANUAL.md` (Englisch) und `docs/MANUAL.de.md` (Deutsch), gleicher Aufbau, gegenseitig verlinkt, immer beide im
  selben Commit. Das README ist die Visitenkarte (Nutzen, Bilder, Installation, Links; Abzeichen, Marketplace-Knopf und Buy Me a Coffee bleiben oben; zuerst das
  grüne Bild `overview-ok`, Ausfälle erst danach). Alle Einzelheiten einer Funktion gehören ins Handbuch, ins README nur, was ein neuer Besucher wissen muss.
  Viele lesen das README im Marketplace der Companion-App (schmal, nichts zentriert): keine mehrspaltigen Tabellen, Handy-Bilder mit `width="250"` nebeneinander
  (sie brechen von selbst um), Bilder nie mit fester Höhe.
- CHANGELOG in zwei Sprachen: `CHANGELOG.md` (Englisch) und
  `CHANGELOG.de.md` (Deutsch), gleicher Aufbau nach Keep a Changelog
  (Added/Hinzugefügt, Changed/Geändert, Deprecated/Veraltet,
  Removed/Entfernt, Fixed/Behoben, Security/Sicherheit), immer beide im
  selben Commit. `tests/test_translations.py` prüft den gleichen Aufbau von
  README, Handbuch und CHANGELOG.
- Release Notes auf Englisch.
- Fehlertexte des Servers (`vol.Invalid`) bleiben deutsch; ihre englische Fassung steht in `panel/server-text.js` (Test in `tests/test_translations.py`).
- Panel-Texte in `panel/strings.js`, Deutsch und Englisch mit denselben
  Schlüsseln; HA-Texte in `strings.json` = `translations/en.json` und
  `translations/de.json`.

## Arbeitsweise

- Vor grösseren UI-Änderungen Mockups bauen (HTML, gerendert als Bild,
  mehrere Varianten mit Empfehlung). Der Nutzer entscheidet visuell.
- Bei Entscheidungen mit Verhaltensänderung oder Risiko nachfragen, mit
  Auswirkungen und Empfehlung. Kleine, klare Fehler direkt beheben.
- Nichts annehmen, was sich prüfen lässt: Code, HA-Quellcode, Tests.
- Screenshots, Mockups und Testdaten nur mit erfundenen Daten.
- Sicherheitsrelevantes (Tokens, Keys) nie im Panel anzeigen.
- Andere Integrationen nie ohne ausdrücklichen Knopfdruck des Nutzers ändern.

## Regel: Ebenen einer Einstellung

- Eine Einstellung, die sich mehr als global ändern lässt, bekommt immer alle vier Ebenen zugleich: global, pro Integration, pro Label, pro Gerät (Wirksam: Gerät > Label > Integration > global).
  Dazu gehören jeweils Anzeige mit Herkunft, Zurücksetzen, Übersicht der eigenen Werte, Sicherung und Wiederherstellung, Einrichtungsassistent (Label-Seite), Simulator und Tests.
  Vorbild: "Erst melden nach" (`notify_delay`). Nie nur eine oder zwei Ebenen bauen und die anderen später nachreichen.

## Design-Regel: Auswahlknöpfe

- Jede Auswahl in Reiter- oder Segmentform (Reiter, Bedingung, Dauer, Wiederholung, Zustand, Verbindungsart …) ist eine
  Reiterleiste: Klassen `.sub-tabs`/`.sub-tab` (oder `.mon-tabs`/`.mon-tab`) mit `.on` am gewählten Knopf. Die gleitende
  Kapsel (`.seg-pill`) setzt `_initSeg` in `device-panel.js` von selbst; nie eine eigene Segmentleiste ohne Kapsel
  bauen. Die Grösse darf abweichen, der Stil (Fläche, Rundung, Schrift, Farbe, Gleiten) nie. Neue Gruppen bekommen
  ihren Schlüssel über `data-set`, `data-dlg`, `data-prompt` oder `data-mg` (sonst teilen sich Leisten die Lage).
  Eine Leiste ohne gewählten Knopf (zum Beispiel eigene Zeit getippt) zeigt keine Kapsel.

## Design-Regel: Suchfelder

- Jedes Suchfeld (Eingabe zum Filtern einer Liste) ist ein `<input type="search">` in einem `<label class="list-search">` mit Lupe links und dem
  Knopf zum Leeren rechts: `this.host._fieldClearHtml("data-fc", "", wert)` (Panel-Hauptklasse: `_fieldClearHtml`). Das X ist nur sichtbar, solange etwas
  im Feld steht; die zwei Hörer in `device-panel.js` (`input` und `click` auf `[data-fc]`) leeren das Feld, lösen `input` aus und lassen den Fokus im Feld.
  Kein eigener Handler und keine eigene Gestaltung je Feld; die Hauptsuche (`.search-clear`) und die Bereichssuche haben ihr eigenes bestehendes X.

## Design-Regel: Pfeile

- Jeder Pfeil, der eine Zeile, Kachel oder einen Abschnitt öffnet oder weiterspringt, ist ein Pfeil-Knopf: `<span class="cbtn">${mdi("chevronRight", 16)}</span>`
  (Klasse `.cbtn` in `styles.js`: rund, immer 24 px, Pfeil 16 px, blauer Rand und heller Grund; in der KI-Zeile violett). Nie eigene Grösse,
  Farbe oder Form je Stelle; drehen (auf/zu) tut der umgebende Rahmen, nicht der Knopf allein.
- Ausnahmen: Dropdowns und Auswahlfelder (`<select>`, Chips "Integration" und "Bereich", Sortierung, Auswahl-Knöpfe) behalten ihren kleinen Pfeil;
  ebenso Zeilen sehr langer Listen (Protokoll), damit die Seite ruhig bleibt. Mockup: `docs/mockups/chevron-v1`.

## Design-Regel: Ladeanzeige bei Grafiken

- Jede Grafik, die langsam laden könnte (Kurven, Verläufe, Diagramme, Listen mit Zeitraum, auch bei grossen Datenmengen), hält diese Regel: Der Reiter (Zeitraum,
  Filter, Art) wechselt sofort; danach lädt es. Die alte Grafik bleibt gedimmt (`.pl-ldwrap`), darüber stehen die drei sich drehenden Punkte
  (`host._loaderHtml(farbe)`) in der Farbe der Grafik selbst (Linie bzw. Füllung der Grafik, nicht fest die Akzentfarbe). Ohne alte Grafik (erstes Laden):
  die Punkte allein in der Mitte (`.pl-ldwrap.empty`). Überholte Antworten verwerfen; schon geholte Zeiträume kurz zwischenspeichern. Nie einen Text
  "Lädt …" oder einen Balken als Ersatz. Mockup: `docs/mockups/loader-v1`.

## Git und Releases

- Nur auf `main` pushen, keine weiteren Branches. Gilt auch, wenn die
  Session einen anderen Branch vorgibt. Liegt Arbeit auf einem anderen
  Branch, nach `main` bringen und den Branch löschen. Lehnt GitHub den Push
  auf `main` ab, über einen PR mergen und den Branch danach löschen. Remote-
  Branches löschen kann die Session nicht (403): dann den Nutzer bitten.
- Tags und Releases legt der Nutzer selbst an, immer mit Ziel `main`
  (Sessions können keine Tags pushen). Claude darf jederzeit auf `main`
  pushen, auch bevor der Nutzer den Tag der aktuellen Version angelegt hat.
  Ob ein Tag existiert, prüft Claude auf GitHub, unmittelbar vor jedem Push: Tags und Releases, mit und ohne "v"-Präfix
  (der Nutzer hat 2.28.2 ohne "v" angelegt; die Tag-Liste allein zeigt so etwas nicht oben).
- Korrekturen an einer Version, deren Tag noch nicht existiert, bleiben in
  derselben Version (CHANGELOG-Abschnitt ergänzen). Neue Funktionen
  bekommen wie gewohnt eine neue Nummer, auch wenn die vorige noch keinen
  Tag hat; die vorige wird dann übersprungen.
- Nach jedem Push, der die Integration ändert (Code, Manifest, CHANGELOG),
  liefert Claude die Release-Angaben für den aktuellen Stand von `main`:
  - Version (wie in `manifest.json`), Tag und Titel `vX.Y.Z`
  - Ziel: `main` mit Commit-Hash
  - Vorabversion: standardmässig **ja**. Jedes Release ist eine Vorabversion (GitHub-Haken "Pre-release"), bis der Nutzer ausdrücklich sagt,
    dass eine Version offiziell wird. Die Versionsnummern bleiben dabei unverändert (keine a/b/rc-Suffixe in `manifest.json`); der Unterschied
    liegt nur am Haken im Release. Erst auf Ansage "offiziell" gebe ich "Vorabversion: nein" an. Grund: HACS zeigt Vorabversionen nur Nutzern,
    die sie selbst einschalten; so kommen nicht täglich Updates bei allen an.
  - Release Notes (Englisch) als Markdown-Codeblock, beginnend mit
    `## X.Y.Z (JJJJ-MM-TT)`. Grundlage ist der Abschnitt aus
    `CHANGELOG.md` (`python3 .github/scripts/changelog_section.py X.Y.Z`).
  - **Offizielles Release nach Vorabversionen:** Machen wir eine Version offiziell, fassen die Notes alles seit dem letzten *offiziellen*
    Release zusammen (alle Vorabversionen dazwischen, wie bei übersprungenen Versionen). Die Notes lesen sich für den Nutzer wie ein
    grosser Schritt: keine Einzelversionen nennen, auch nicht "Includes the changes from X and Y" und nicht "kam schon in einer
    Vorabversion". Was in den Vorabversionen ein- und wieder ausgebaut oder geändert wurde, nur im Endstand erwähnen (nichts doppelt);
    erwähnt wird nur, was im Release wirklich drin ist. Hinweise "noch nicht geprüft" aus Vorabversionen entfallen. Wir testen mit
    Vorabversionen; die Einzelabschnitte bleiben im CHANGELOG.
  - **Übersprungene Versionen:** Gibt es zwischen dem letzten
    veröffentlichten Release und der aktuellen Version Versionen ohne
    Release, fassen die Notes alles seit dem letzten Release zusammen:
    Abschnitte aller übersprungenen Versionen zusammengeführt (Added,
    Changed, Fixed …) und der Satz "Includes the changes from X and Y".
- Im CHANGELOG (beide Sprachen) bleiben übersprungene Versionen mit eigenem
  Abschnitt stehen, mit dem Vermerk "Not released" / "Nicht veröffentlicht"
  und ohne Link-Fussnote. Ausnahme: eine Version ohne eigene Änderungen
  (wie 0.1.0) entfällt.
- Veröffentlichte Tags nie ändern: Ist ein Release falsch, neue Version.

## Bei jeder funktionalen Änderung

1. Version in `manifest.json` erhöhen (SemVer: Patch für Fehler, Minor für
   Funktionen oder Verhaltensänderungen). Korrekturen an einer Version ohne
   Tag bleiben in derselben Version (siehe "Git und Releases").
2. `PANEL_VERSION` in `const.py` erhöhen, sobald sich Dateien unter
   `panel/` ändern (Cache-Buster).
3. CHANGELOG-Eintrag in `CHANGELOG.md` und `CHANGELOG.de.md` inkl.
   Link-Fussnote.
4. Handbuch DE und EN nachführen (`docs/MANUAL*.md`); README DE und EN nur, wenn sich das Wichtigste für neue Besucher ändert.
5. Backup und Wiederherstellung prüfen (Einstellungen › Panel › Sichern, `backup.py`): Ist die neue Einstellung oder Funktion etwas, das
   der Nutzer eingestellt hat (Optionen, Einstellung pro Gerät, eigene Daten wie Routinen), gehört sie in die Sicherung und die
   Wiederherstellung, mit Prüfung des Werts und einem Test (Sichern, zurücksetzen, wiederherstellen). Neue Optionen erfasst
   `tests/test_backup.py` selbst (jeder Schlüssel gehört zu einem Bereich), neue Schlüssel in `device_settings` ebenfalls; alles andere
   (eigene Ablagen) von Hand. Zustand der Installation, Laufzeitdaten und Daten pro Benutzer in HA (Launcher, Ansicht, Sprache) gehören
   nicht hinein; im Zweifel nachfragen.
6. Prüfungen (siehe unten) und Tests laufen lassen.
7. `.pyc`/`__pycache__` nie committen.
8. Nach dem Push die Release-Angaben ausgeben (siehe "Git und Releases").
9. Veröffentlichte Tags nie ändern: existiert der Tag schon, neue
   Patch-Version.

## Prüfungen vor jedem Commit

- Alles in einem Aufruf, nebeneinander: `tests/check.sh` (statische Prüfungen, Python-Tests auf allen Kernen, Panel-Suiten; `tests/check.sh status silent`
  nimmt nur die Panel-Suiten mit diesem Namensanfang, `PANEL=0 tests/check.sh` lässt sie weg). Die einzelnen Prüfungen darunter bleiben gültig.
- Python: `python -m pyflakes custom_components/device_panel/*.py`
- JSON gültig, `strings.json` identisch mit `translations/en.json`
- `node --input-type=module --check < Datei` für alle Panel-Dateien (`node --check`
  allein findet in den Modulen keine Syntaxfehler, siehe LEARNINGS)
- kein "ß" in Code, Texten, README, CHANGELOG
- README und CHANGELOG DE/EN gleich aufgebaut (Test)
- `python -m pytest -n auto` (Python 3.13, `pip install pytest-homeassistant-custom-component`; `-n auto` nutzt alle Kerne)
- `cd tests/panel && npm ci && npx playwright-core install chromium && node run.mjs`
  (die längsten Suiten zuerst nach `tests/panel/durations.json`; nach grösseren Änderungen an den Suiten mit `PANEL_DURATIONS=1 node run.mjs` neu messen.
  GitHub teilt den Lauf mit `--shard=I/4` auf vier Runner auf)
- Realistische Tests auf Desktop und Handy (390 × 844), echte Klicks/Taps.

## Commit-Nachrichten

Kurze Betreffzeile mit Version ("1.2.0: …"), Liste der Änderungen, am Ende
die vom System vorgegebenen Co-Author-/Session-Zeilen.
