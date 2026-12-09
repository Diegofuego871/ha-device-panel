# Alle Zusatzangaben an den Kacheln des Launchers grösser (v2)

Entscheid des Nutzers (2026-12-09) nach `app-zahl-v1`: "A passt, aber es gibt noch andere Zusatzinfos, wie Neustart etc. Kannst du diese alle zusammentragen und
ebenfalls vergrössert darstellen?"

**Alle Zusatzangaben heute** (`apps.js _badge`, `_tile`, `_row`; `styles.js .ap-badge`, `.ap-ext`), jede mit 9,5 px Schrift in einer 14 px hohen Pille oben in der Mitte
(Zeichen: 12 px, ohne Hintergrund, oben rechts):

| Angabe | Wo | Farbe |
| --- | --- | --- |
| "Fehler" | Routinen, solange eine fehlgeschlagene Routine nicht gesehen ist | rot |
| "Neustart" | Einstellungen, solange nach einem Update ein Neustart aussteht | rot |
| "Neustart · N" | Updates, wie oben, mit der Zahl der offenen Updates | rot |
| Zahl N | Updates, offene Updates | blau (Hauptfarbe) |
| "Störung" | Status, wenn ein Teil nicht läuft | rot |
| "Debug" | Protokoll, solange der Debug-Modus läuft | orange |
| "Offen" | Einrichtung, solange der Assistent nicht beendet ist | orange |
| Link-Zeichen | eigene App, die einen externen Link öffnet | grau |
| Blitz-Zeichen | eigene App, die eine Aktion ausführt | grau |

(Nicht angefasst: die Punkte und Kometen an den Knöpfen der Kopfzeile, der Zustand beim Ausführen einer Aktion, das Herz im Bearbeiten-Modus.)

Gezeichnet im echten Panel des Nachbaus (dunkel, erfundene Daten); ein Hilfsaufruf setzt alle Zustände zugleich, die Variante stellt nur CSS um. Quelle:
`src/shots.mjs` (Aufruf in `tests/panel`: `node ../../docs/mockups/app-zahl-v2/src/shots.mjs`). "Updates (nur Zahl)" ist eine Hilfs-App nur für das Bild.

**Variante A** (einzige Variante, nach dem Entscheid zu v1): 
- Textmarken: 12 px fett, 20 px hoch, in einem Streifen oben in der Kachel; dafür wird jede Kachel 6 px höher (90 statt 84 px), damit nichts auf dem Symbol liegt.
- Zahl der Updates: runde Marke oben rechts am Symbol, 13 px fett, in der Hauptfarbe.
- Link- und Blitz-Zeichen: runde Marke 24 px, Zeichen 15 px, in der Textfarbe.
- Liste: dieselben Marken inline hinter dem Namen (12 px), Link-Zeichen 18 px.

| | Handy Raster | Handy Raster (Eigene) | Handy Liste | Computer |
| --- | --- | --- | --- | --- |
| Heute | ![](heute-raster-handy.png) | ![](heute-raster-handy-eigene.png) | ![](heute-liste-handy.png) | ![](heute-raster-computer.png) |
| A | ![](a-raster-handy.png) | ![](a-raster-handy-eigene.png) | ![](a-liste-handy.png) | ![](a-raster-computer.png) |

Offen: Bestätigung des Nutzers, dann Einbau (nur CSS und kleine Änderung in `apps.js`).
