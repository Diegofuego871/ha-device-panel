# Zahl oben rechts, Text oben links (v3)

Entscheid des Nutzers (2026-12-09) nach `app-zahl-v2`: "Die Anzahl soll immer oben rechts in der Kachel stehen. Und falls es einen Text gibt, ist der oben links."

**Regel in beiden Varianten:**
- Die Zahl (nur Updates) ist immer eine runde blaue Marke in der oberen rechten Ecke der Kachel. Auch das Link- und das Blitz-Zeichen eigener Apps stehen als
  runde Marke dort (die beiden gibt es nie zugleich mit einer Zahl).
- Ein Text (Fehler, Neustart, Störung, Debug, Offen) steht als Pille in der oberen linken Ecke. Hat die Kachel Text und Zahl, stehen beide: Updates mit
  Neustart zeigt links "Neustart" und rechts die Zahl (heute "Neustart · 8" in einer Pille).
- Liste: der Text hinter dem Namen, die Zahl (oder das Link-Zeichen) am rechten Rand der Zeile.
- Das Symbol rückt nach unten, jede Kachel wird höher, damit nichts auf dem Symbol liegt.

**Zwei Grössen:**

| | Text | Zahl | Kachel | Passt "Neustart" + Zahl in die schmale Kachel am Computer (rund 100 px)? |
| --- | --- | --- | --- | --- |
| A | 12 px fett, 22 px hoch | 24 px | 92 px (heute 84) | nein: Text wird zu "Neu…" gekürzt |
| B | 11 px fett, 20 px hoch | 22 px | 88 px | ja |

| | Handy | Handy (Eigene) | Handy Liste | Computer |
| --- | --- | --- | --- | --- |
| Heute | ![](heute-raster-handy.png) | ![](heute-raster-handy-eigene.png) | ![](heute-liste-handy.png) | ![](heute-raster-computer.png) |
| A | ![](a-raster-handy.png) | ![](a-raster-handy-eigene.png) | ![](a-liste-handy.png) | ![](a-raster-computer.png) |
| B | ![](b-raster-handy.png) | ![](b-raster-handy-eigene.png) | ![](b-liste-handy.png) | ![](b-raster-computer.png) |

Quelle: `src/shots.mjs` (Aufruf in `tests/panel`: `node ../../docs/mockups/app-zahl-v3/src/shots.mjs`); "Updates (nur Zahl)" ist eine Hilfs-App nur für das Bild.

Empfehlung: **B** (A kürzt am Computer den Text in der Kachel "Updates"; kürzen wäre auch der englische Text "Restart" nicht nötig, aber der deutsche schon).

Offen: Entscheid des Nutzers.
