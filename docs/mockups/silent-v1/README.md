# Mockups "Offline bei Stille" (Issue #9, 2026-12-01)

Wunsch (Issue #9, Nutzer): Ein Gerät gilt als ausgefallen, wenn keine seiner Lebenszeichen-Entitäten länger als X etwas gemeldet hat, auch wenn nichts
"nicht verfügbar" ist (Batterie-Sensor behält den letzten Wert). Standard aus. Auf allen Ebenen im Reiter "Ausfall": einschalten, dann erscheint ein Feld
mit Wert und Einheit (Minuten, Stunden, Tage, Monate). Anordnung vom Nutzer vorgegeben; Umsetzung ab Samstag 05.12.2026, 04:05 Uhr.

Erstellt im echten Panel (Nachbau aus `tests/panel`, erfundene Daten): `node docs/mockups/silent-v1/src/render.mjs`. Die Zeilen sind Klone der echten Zeilen.

| Bild | Inhalt |
| --- | --- |
| `1a-global-aus-desktop.png`, `1b-global-an-desktop.png`, `1b-global-an-handy.png` | Global: Einstellungen › Meldungen und Überwachung › Ausfall, Gruppe "Erkennung", neue Zeile "Ausfall bei Stille" unter "Verbindungssensor zählt" (Schalter, aus = Standard); an: Unterzeile mit Wert und Einheit als Reiterleiste |
| `2-integration-handy.png`, `2-integration-desktop.png` | Integration (Label: dieselbe Seite): Auswahl "Standard (aus) / An / Aus" wie bei "Verbindungssensor zählt", bei "An" Wert und Einheit, Herkunft "Eigener Wert dieser Integration" |
| `3-geraet-einstellungen-desktop.png`, `3-geraet-einstellungen-handy.png` | Geräte-Popup › Einstellungen: Auswahl "Globaler Wert (aus) / An (für dieses Gerät) / Aus (für dieses Gerät)", bei "An" Wert und Einheit, Herkunft (Gerät) und Standard |
| `4-geraet-uebersicht-desktop.png`, `4-geraet-uebersicht-handy.png` | Geräte-Popup › Übersicht: neue Kachel "Zuletzt gemeldet" in der Gruppe "Gerät" unter "Hinzugefügt" (Markierung des Nutzers), Wert "vor 5 Std." und darunter klein die genaue Zeit |

## Festlegungen

- **Einheit:** Reiterleiste mit gleitender Kapsel (Design-Regel Auswahlknöpfe), nicht Dropdown. Gespeichert in Minuten (ganze Zahl); 1 Monat = 30 Tage; Bereich 10 Minuten bis 12 Monate.
  Beim Laden wird die grösste Einheit gewählt, in der der Wert ganzzahlig aufgeht.
- **Ebenen:** global (Schalter), Integration, Label und Gerät (je "wie darüber / an / aus", bei "an" Wert und Einheit). Wirksam: Gerät > Label > Integration > global.
- **Kachel "Zuletzt gemeldet":** immer sichtbar (nicht nur mit eingeschalteter Regel), weil sie bei der Wahl der Zeit hilft; Wert aus der eigenen Merkliste (siehe unten), sonst `last_reported`.
- **Meldung und Protokoll:** eigener Grund "still" (Ausfallprotokoll, Push-Text "seit X keine Meldung"), getrennt von "nicht verfügbar".

## Neustart von Home Assistant: so überlebt die Regel ihn

Problem: Nach jedem Start von HA ist `State.last_reported` bei allen Entitäten "jetzt". Ein toter Sensor sähe nach dem Neustart wieder lebendig aus, der Ausfall würde
enden ("wieder online") und nach der Zeit X erneut beginnen: bei jedem Neustart zwei falsche Meldungen. Lösung mit eigener, gespeicherter Merkliste (nicht `last_reported`):

1. **Eigene Datei** (`device_panel.silence`, `Store` mit `PeriodicSaver`): je Gerät `seen` (Zeitpunkt der letzten echten Meldung) und `silent` (seit wann still, solange der Stille-Ausfall läuft).
   Laufzeitdaten, nicht in der Sicherung; beim Entfernen der Integration mit gelöscht.
2. **Echte Meldungen zählen, Startzustände nicht:** `state_changed` mit `old_state is not None` und `state_reported` (gleicher Wert erneut gemeldet). Der erste Zustand einer Entität nach dem Start (`old_state is None`,
   das Wiederherstellen) zählt nicht. Zuhörer über `async_track_state_change_event` und `async_track_state_report_event` nur für die Lebenszeichen-Entitäten der Geräte, für die die Regel gilt.
   Meldet eine Entität `unavailable` oder `unknown`, ist das keine Meldung.
3. **Stille-Ausfall endet nur durch eine echte Meldung**, nie durch Zeit oder Neustart: Ist ein Gerät still, steht `silent[gerät]` (seit) in der Datei; es bleibt ausgefallen, bis ein Ereignis nach 2. eintrifft oder die Regel ausgeschaltet wird, das Gerät nicht mehr überwacht ist
   oder fehlt. Der offene Ausfall im Verfügbarkeitsprotokoll überlebt Neustarts ohnehin.
4. **Stillstand von HA zählt nicht als Stille:** Beim Start wird `seen` um die Zeit verschoben, in der HA nicht lief (Lebenszeichen-Datei des Verfügbarkeitsprotokolls, höchstens bis jetzt); ein Gerät, das HA nur wegen des Neustarts nicht melden "durfte", wird nicht still. Gilt nur für noch nicht stille Geräte.
5. **Neue Geräte oder neu eingeschaltete Regel:** `seen` wird einmal aus dem grössten `last_reported` der Lebenszeichen-Entitäten gesetzt (sonst "jetzt"); danach zählen nur Ereignisse.
6. Grenzen (in der Doku nennen): Meldet ein Gerät nur, während HA aus ist, merkt das Panel es erst bei der nächsten Meldung (der Ausfall endet dann). Die Regel wirkt nur für Integrationen, die auch unveränderte Werte schreiben (Zustandsmeldung), darum aus als Standard und je Integration/Gerät einstellbar.
