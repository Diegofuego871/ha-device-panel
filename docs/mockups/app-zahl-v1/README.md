# Zahl an der Kachel "Updates" im Launcher (v1)

Meldung des Nutzers (2026-12-09, Bildschirmfoto am Handy): "Wir haben so viel Platz hier, wieso ist zum Beispiel die Anzahl Updates so klein?"

**Heute:** die Zahl ist eine Pille (`.ap-badge`) oben in der Mitte der Kachel, 9,5 px Schrift, 14 px hoch. Sie ist für kurze Wörter wie "Debug" und "Störung"
gebaut, die über dem Symbol Platz brauchen (oben 18 px Polster); die Zahl der Updates teilt sich dieselbe Pille (`apps.js _badge`, `styles.js .ap-badge`).

Gezeichnet im echten Panel des Nachbaus (dunkel, erfundene Daten); die Varianten stellen nur CSS um. Quelle: `src/shots.mjs`
(Aufruf in `tests/panel`: `node ../../docs/mockups/app-zahl-v1/src/shots.mjs`).

| Variante | Handy | Computer |
| --- | --- | --- |
| Heute | ![](heute-handy.png) | ![](heute-computer.png) |
| A: runde Marke oben rechts am Symbol, Zahl 13 px fett | ![](a-handy.png) | ![](a-computer.png) |
| B: grosse Pille in der Mitte oben, Zahl 16 px, Kachel 8 px höher | ![](b-handy.png) | ![](b-computer.png) |

Empfehlung: **A** (wie die Zahl an einem App-Symbol auf dem Handy: sofort erkennbar, die Kachel bleibt gleich hoch). Textpillen ("Debug", "Störung",
"Neustart · 8") würden in A ebenfalls etwas grösser (12 px).

Offen: Entscheid des Nutzers.
