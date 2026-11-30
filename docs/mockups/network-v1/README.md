# Mockups "Netzwerk-Karte" (2026-11-30)

Wunsch des Nutzers: Im Reiter "System" der Status-App ganz unten eine Grafik für den Netzwerkverkehr (Eingang und Ausgang), dazu
ein Hinweis, wenn die Sensoren fehlen (System Monitor nicht eingerichtet oder Sensoren ausgeschaltet) und eine Auswahl im Reiter "Einstellungen".

Erstellt im echten Panel (Nachbau aus `tests/panel`, erfundene Daten): `node docs/mockups/network-v1/src/render.mjs`.

## Quelle der Werte (im HA-Quellcode von "System Monitor" geprüft)

- **Zähler** `network_in` / `network_out` je Schnittstelle (unique_id `network_in_end0`): MiB, `total_increasing`, in Home Assistant
  schon eingeschaltet, mit Langzeitstatistik. Das Panel rechnet die Rate aus den Differenzen (Neustart des Zählers: Sprung ignorieren).
  Dazu Summen je Zeitraum (zum Beispiel "18,4 GB in 24 Std."). **Empfehlung.**
- Fertige Raten `throughput_network_in` / `_out` (MB/s): standardmässig ausgeschaltet, zwischen zwei Abfragen berechnet (unruhiger,
  Lücken), keine Summen. Nur als Fallback denkbar.

Einheit: Mbit/s (Wahl des Nutzers), automatisch kbit/s bis Gbit/s. Eine Karte mit zwei Linien (Wahl des Nutzers).

## Bilder

| Bild | Inhalt |
| --- | --- |
| `a-handy-dunkel.png`, `a-desktop-hell.png` | **A (Empfehlung):** Kopf mit beiden aktuellen Werten (EINGANG / AUSGANG), unter der Kurve Ø und Spitze je Richtung, darunter zwei Kacheln mit der Summe im Zeitraum |
| `b-handy-dunkel.png` | B: schlichter, Legende mit Werten unter dem Titel, nur eine Zeile Ø / Spitze, keine Summen |
| `c-quelle-handy-dunkel.png` | Status › Einstellungen › "Quelle der Werte": neue Zeile "Netzwerk" (automatisch: Schnittstelle mit dem meisten Verkehr, ohne lo, Docker, veth; oder eine eigene Schnittstelle) |
| `d-fehlt-handy-dunkel.png` | System Monitor nicht eingerichtet: Hinweis und Knopf "System Monitor hinzufügen" (gleiche Texte und Knöpfe wie CPU, RAM, Festplatte) |
| `e-ausgeschaltet-handy-dunkel.png` | Sensoren da, aber ausgeschaltet: Liste und Knopf "Sensoren einschalten" (nur auf Knopfdruck, wie bisher) |
