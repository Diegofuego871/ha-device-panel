# Mockups "Empfängergruppen" (2026-11-29)

Wunsch des Nutzers: Das Device Panel soll wie Alarmageddon eigene Benachrichtigungsgruppen anlegen können (mehrere Empfänger unter
einem Namen, als eigener Dienst `notify.<name>` in Home Assistant) und die Gruppen zeigen, die Home Assistant schon kennt (nur lesbar,
mit Filter "Eigene" / "Home Assistant"). Abgestimmt mit der Alarmageddon-Session (dort Version 1.100.0): gleicher Name, gleiches Datenmodell,
gleiche Sicherheitsregeln, gleicher Aufbau der Fenster.

Erstellt im echten Panel (Nachbau aus `tests/panel`, erfundene Daten): `node docs/mockups/recipient-groups-v1/src/render.mjs`.

| Bild | Inhalt |
| --- | --- |
| `1a-einstieg-eigener-abschnitt-handy.png` | **A (Empfehlung):** eigener Abschnitt "Empfängergruppen" in den Einstellungen, nach "Magic Push" |
| `1b-einstieg-in-ueberwachung-handy.png` | B: Kapitel in "Überwachung und Meldungen", unter "Ziel der Meldungen" |
| `1c-einstieg-in-magic-push-handy.png` | C: Kapitel im Abschnitt "Magic Push" |
| `2-liste-desktop.png`, `3-liste-handy.png` | Fenster "Empfängergruppen": Suche, Filter (Alle / Eigene / Home Assistant), Tabelle (Desktop) oder Karten (Handy); Gruppen von Home Assistant mit Marke und Schloss, ohne Knöpfe |
| `4-bearbeiten-a-ein-fenster-handy.png` | **A (Empfehlung):** Gruppe anlegen oder bearbeiten in einem Fenster: Name mit Vorschau des Dienstnamens, Mitglieder |
| `5a-…`, `5b-bearbeiten-b-zwei-schritte-handy.png` | B: dasselbe als kleiner Assistent in zwei Schritten (wie bei den Routinen) |
| `6a-ziel-auswahl-handy.png` | Wo die Gruppen sonst auftauchen: jede Ziel-Auswahl (Gruppen zuerst, dann einzelne Dienste) |

## Empfehlung und Gründe

- **Einstieg A:** Gruppen gelten für alle Meldungen, nicht nur für Magic Push (C wäre falsch zugeordnet). B macht den ohnehin langen Abschnitt
  "Überwachung und Meldungen" noch länger. A entspricht dem Vorgehen der anderen Integration (eigenes Kapitel mit zwei Knöpfen) und der
  Wunsch-Skizze "auf gleicher Ebene wie Magic Push". Knöpfe "Gruppe anlegen" und "Alle Gruppen" bleiben kurz, damit sie auf dem Handy nebeneinander stehen.
- **Liste:** Tabelle am Desktop, Karten auf dem Handy (wie die HealthCheck-Liste). Filter als Reiterleiste (`.sub-tabs`, Design-Regel Auswahlknöpfe), Suche als `list-search`.
- **Bearbeiten A:** zwei Felder brauchen keinen Assistenten; B lohnt sich erst, wenn eine Gruppe mehr Angaben bekommt. Der Einrichtungsassistent (Schritt "Meldungen")
  bekommt nur eine Zeile mit einem Knopf, der dasselbe Fenster öffnet (kein zweiter Editor).

## Übernommen aus Alarmageddon (geprüft dort, nicht geraten)

- Eigener Dienst `notify.<name>` per `hass.services.async_register`, Gruppen im Store, beim Entladen abmelden.
- Jedes Mitglied einzeln aufrufen (eigene Aufgabe, 10 s Zeitlimit, eigenes `try/except`); `message`, `title`, `data` unverändert weiterreichen.
- Keine Schleifen (Gruppe in Gruppe beim Speichern abgelehnt, `ContextVar`-Stapel zur Laufzeit); nie einen fremden Dienst überschreiben (`name_taken`, auch `notify`,
  `send_message`, `persistent_notification`); Name nach dem Anlegen fix, Mitglieder änderbar, ein fehlendes bestehendes Mitglied bleibt; `slugify("!!!")` ist "unknown", also Namen ohne Buchstabe oder Ziffer ablehnen.
- Grenzen: höchstens 20 Gruppen, 20 Mitglieder, Name 40 Zeichen; gespeicherte Werte und Backups mit einer Prüffunktion lesen.
- Gruppen von Home Assistant (`notify: - platform: group`) nur lesen (interne Schnittstelle, alles in `try/except`, leer bei Fehler), Marke "Home Assistant"; Gruppen der Helfer (Entitäten) weglassen.

## Offene Punkte

- **Gemeinsamer Code:** der Serverteil (`recipient_groups.py` dort) wird bei uns eine Kopie; Änderungen später in beiden Repos nachführen.
- **Zwei Integrationen, ein Namensraum:** legt jemand dieselbe Gruppe in beiden an, gewinnt die erste (`name_taken` bei der zweiten). Gruppen von Alarmageddon erscheinen im Device Panel nicht
  in der Liste (sie kommen nicht aus der Gruppen-Plattform von Home Assistant), aber als Ziel in jeder Auswahl.
- **Sicherung:** eigene Gruppen gehören in die Sicherung (Teil "Meldungen und Überwachung"), mit Prüfung und Test (Sichern, zurücksetzen, wiederherstellen).
- **Regel "Ebenen einer Einstellung":** nicht betroffen, Gruppen sind Daten und keine Einstellung.
