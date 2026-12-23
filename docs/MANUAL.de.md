[English](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.md)

# Device Panel: Handbuch

Alle Funktionen im Detail. Die Kurzfassung und die Installation stehen im [README](https://github.com/Diegofuego871/ha-device-panel/blob/main/README.de.md); wer lieber klickt als liest, nimmt die [interaktive Tour](https://diegofuego871.github.io/ha-device-panel/docs/tour/).

## Inhalt

- [Die vier Ebenen](#die-vier-ebenen)
- [Übersicht und Geräteliste](#übersicht-und-geräteliste)
  - [Ausfälle auf einen Blick](#ausfälle-auf-einen-blick)
  - [Suchen, filtern, sortieren](#suchen-filtern-sortieren)
  - [Deine eigene Ansicht](#deine-eigene-ansicht)
- [Alles zu einem Gerät](#alles-zu-einem-gerät)
  - [Statistik und Verlauf](#statistik-und-verlauf)
  - [Empfang und Bluetooth-Weg](#empfang-und-bluetooth-weg)
  - [Batterie mit Prognose](#batterie-mit-prognose)
  - [Protokoll eines Geräts](#protokoll-eines-geräts)
  - [Lebenszeichen einer Entität](#lebenszeichen-einer-entität)
  - [Einstellungen pro Gerät](#einstellungen-pro-gerät)
- [Meldungen](#meldungen)
  - [Das Prinzip](#das-prinzip)
  - [Vom Ausfall zur Meldung](#vom-ausfall-zur-meldung)
  - [Wohin die Meldung geht](#wohin-die-meldung-geht)
  - [Die Arten von Meldungen](#die-arten-von-meldungen)
  - [Labels](#labels)
  - [Ohne Online-Status](#ohne-online-status)
- [Magic Push: eigene Meldungen](#magic-push-eigene-meldungen)
- [Routinen](#routinen)
- [Updates](#updates)
- [HealthCheck-Dienste](#healthcheck-dienste)
- [App-Launcher und Protokoll](#app-launcher-und-protokoll)
- [Einstellungen im Panel](#einstellungen-im-panel)
  - [Einrichtungsassistent](#einrichtungsassistent)
  - [Mehr erfahren](#mehr-erfahren)
  - [Sichern und wiederherstellen](#sichern-und-wiederherstellen)
- [KI-Einschätzung (optional)](#ki-einschätzung-optional)
- [Entitäten für Automationen](#entitäten-für-automationen)
- [Dashboard-Karten](#dashboard-karten)
- [Auf dem Handy](#auf-dem-handy)
- [Gut zu wissen](#gut-zu-wissen)

## Die vier Ebenen

Das wichtigste Prinzip zuerst, denn es gilt im ganzen Panel: Du setzt einmal eine Vorgabe (**Allgemein**), änderst sie für alle Geräte einer **Integration** oder eines **Labels** und überschreibst sie bei Bedarf an einem einzelnen **Gerät**. Die genauere Ebene gewinnt: Gerät vor Label vor Integration vor Allgemein. Jede Einstellung nennt, woher ihr Wert stammt, und lässt sich auf die Ebene darüber zurücksetzen.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/graphics/de/notification-levels.png" alt="Vier Ebenen Allgemein, Integration, Label und Gerät mit einem Beispiel und einer Tabelle, was wo einstellbar ist" width="900"></p>

Was auf welcher Ebene steht und wie aus einem Ausfall eine Meldung wird, erklärt das Kapitel [Meldungen](#meldungen).

## Übersicht und Geräteliste

Oben steht, wie viele Geräte online sind, wer gerade ausgefallen ist, und der Ausfall-Puls. Darunter ist die Liste in ausgefallene, instabile und online Geräte gegliedert. Jede Zeile zeigt Status, Verbindung, Verfügbarkeit der letzten 24 Stunden, Gerätetyp, Integration, Batterie, Hersteller und Software. Typ und Verbindungsart (Zigbee, Thread, Z-Wave, Matter, Bluetooth, WLAN, Ethernet, Netzwerk, Cloud, USB) werden automatisch erkannt und lassen sich pro Integration oder pro Gerät korrigieren.

**Ganzer Bildschirm und Menüknopf:** Mit Home Assistant 2026.9 oder neuer ist das Panel ein eigenes Panel, das bis ganz an den unteren Rand des Bildschirms reicht (kein dunkler Streifen darunter). Home Assistant zeichnet dann keinen eigenen Kopf; am Handy oder bei ausgeblendeter Seitenleiste steht oben eine schmale Leiste mit dem Menüknopf von Home Assistant (mit dem Punkt für offene Mitteilungen). Mit sichtbarer Seitenleiste, im Kioskmodus oder wenn die App die Seitenleiste selbst zeigt, gibt es keine Leiste. Vollbild-Fenster am Handy beginnen 44 px unter der Statusleiste und sind oben gerundet, damit das Kreuz in Reichweite des Daumens liegt. Ältere Versionen von Home Assistant behalten das eingebaute iframe-Panel mit seinem Kopf und dem Streifen unten.

### Ausfälle auf einen Blick

Ausgefallene Geräte mit der Zeit, seit der sie weg sind, instabile Geräte (drei oder mehr Ausfälle in 24 Stunden) und der Ausfall-Puls. Ein Tipp auf den Puls listet die Geräte mit Ausfällen, ein Punkt im Puls zeigt, wer damals weg war. Alle 10 Sekunden fährt ein kleiner Messpunkt der Linie entlang. Fallen drei oder mehr Geräte gleichzeitig aus, nennt das Panel die vermutete gemeinsame Ursache, zum Beispiel die Integration oder ihren Hub.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/pulse.png" alt="Fenster mit dem Ausfall-Puls und den Geräten mit Ausfällen in 24 Stunden" width="480"></p>

<details>
<summary><b>Suchen, filtern, sortieren und deine eigene Ansicht</b></summary>

### Suchen, filtern, sortieren

Die Suche läuft über alle Spalten. Filter-Chips grenzen die Liste ein: Warnungen, ausgefallen, Batterie, lädt, neue Geräte, Geräte mit eigenen Einstellungen, Favoriten, jede Verbindungsart, dazu ein Bereichs-, ein Integrations- und ein Label-Filter (nur solange ein Gerät ein Label trägt) und ein Filter nach Batterietyp (nur mit eingeschalteter Spalte "Batterietyp"), die sich mit den Chips kombinieren lassen. Ausgeblendete Geräte, Integrationen und Gerätetypen werden weder gezeigt noch überwacht. Ganz oben im Abschnitt "Panel" der Einstellungen öffnet ein Knopf die Seite der Integration in Home Assistant. Die Sprache des Panels (automatisch, Englisch oder Deutsch) und die Akzentfarbe ist pro Benutzer wählbar (Einstellungen › Panel › Allgemein): Home Assistant oder eine von neun Farben. Die Animationen (Messpunkt auf dem Ausfall-Puls, Sternschnuppe am Punkt der Knöpfe) sind standardmässig an und lassen sich dort ebenfalls ausschalten.

### Deine eigene Ansicht

Der Knopf "Ansicht" (Handy: die Zeile "Sortierung & Ansicht") öffnet einen Dialog mit zwei Reitern. "Spalten" (Handy: "Sortierung"): Spalten mit dem Auge ein- oder ausblenden, per Ziehen in jede Reihenfolge bringen, die Liste gruppieren oder als eine Liste zeigen; das gilt pro Benutzer, für Desktop und Handy getrennt. "Filter-Chips" (nur Administratoren): Chips ausblenden, umordnen und anheften, das gilt für alle Benutzer. Änderungen zeigt die Liste gleich, übernommen werden sie erst mit "Speichern"; beim Schliessen fragt das Panel "Änderungen verwerfen?". Ein Herz markiert Favoriten (eigener Chip), und in den Einstellungen unter "Panel" › "Allgemein" machst du das Panel zu deiner eigenen Startseite in Home Assistant (Browser und Companion-App).

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/columns.png" alt="Dialog Ansicht mit den Reitern Spalten und Filter-Chips, Auge und Ziehgriff" width="560"></p>

</details>

## Alles zu einem Gerät

Ein Tipp auf ein Gerät öffnet ein Pop-up mit allem zum Gerät.

- **Statistik:** Verfügbarkeit, Ausfälle, Empfang und Batterie als Kacheln; jede Kachel öffnet ihren Verlauf
- **Angaben:** Verbindung, Integration, Hersteller, Modell, Softwarestand und alle Entitäten
- **Aktionen:** umbenennen, als Favorit markieren, ausblenden, in Home Assistant öffnen und ein Update starten, wenn das Gerät eines anbietet
- **Reiter:** Übersicht, Schalter, Einstellungen, Entitäten, Magic Push und Routinen. Der Reiter "Schalter" ist standardmässig aus und wird in den Einstellungen eingeschaltet (Geräte im Panel › Was das Panel zeigt; ein einfacher Schalter, danach erscheint er bei jedem Gerät mit Schaltbarem). Magic Push und Routinen lassen sich in den Einstellungen ausschalten (Abschnitte "Magic Push" und "Routinen"); standardmässig erscheint jeder nur bei Geräten, die darin vorkommen (eine Routine, oder mindestens eine Magic-Push-Meldung), denn beides richtest du auch zentral ein; ein zweiter Schalter je Reiter zeigt ihn bei jedem Gerät

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/popup.png" alt="Geräte-Pop-up mit Statistik, Verbindung und Geräteangaben" width="640"></p>

<details>
<summary><b>Mehr zum Geräte-Pop-up</b></summary>

Ein Tipp auf ein Gerät öffnet ein Pop-up mit Verfügbarkeit, Ausfällen, Empfang und Batterie als Kacheln, dazu Verbindung, Integration, Hersteller, Modell, Software und alle Entitäten. Hat das Gerät etwas Schaltbares (Licht, Steckdose, Rollladen, Schloss, Klima und mehr), zeigt der Reiter "Schalter" (in den Einstellungen eingeschaltet, standardmässig aus) es als Kacheln mit Symbol und Zustand; ein Tipp öffnet die Bedienung von Home Assistant (Dimmen, Farbe, Position). Das Gerät lässt sich umbenennen (in Home Assistant, die Entitäts-IDs bleiben), als Favorit markieren, ausblenden und auf seiner Seite in Home Assistant öffnen. Das Popup hat Knöpfe, die die Geräteseite und die Seite der Integration in Home Assistant öffnen. Bietet das Gerät ein Update an, startet die Zeile "Update auf X verfügbar" in der Kachel "Software" es (nur Administratoren): ein Fenster zeigt Versionen und Release Notes (wenn die Integration sie liefert), auf Wunsch "Vorher ein Backup erstellen", fragt noch einmal nach und zeigt dann den Fortschritt. Ausfall-Meldungen dieses Geräts ruhen während des Updates und 5 Minuten danach. Die Reiter "Schalter" und "Entitäten" haben immer dasselbe Suchfeld (Name, Entitäts-ID oder Zustand). Am Ende des Reiters "Entitäten" kopieren zwei Knöpfe den Link genau zu diesem Gerät (und einen App-Link für die Home-Assistant-App). Eine Warnung nennt ihren Grund im Kopf. Ist ein Gerät ausgefallen, zeigt die Batterie-Kachel den letzten Wert vor dem Ausfall, gedämpft und mit Alter (nur zur Anzeige, sie löst keine Warnung aus).

### Statistik und Verlauf

Jede Kachel öffnet ein Fenster mit 24 Stunden, 7 oder 30 Tagen, 3, 6 oder 12 Monaten. Die Verfügbarkeit zeigt jeden Ausfall mit Beginn, Ende und Dauer und die Ausfälle pro Tag.

### Empfang und Bluetooth-Weg

Der Empfangsverlauf zeigt den Median als Linie und die Spanne vom schlechtesten bis zum besten Wert als Fläche, dazu die Warnschwelle des Geräts. Er kommt aus dem Recorder oder, bei ZHA, Bluetooth, Thread (Matter) und nicht aufgezeichneten Sensoren, vom Panel selbst. Bei einem Thread-Gerät liest das Panel die Nachbartabelle des Geräts (der stärkste Nachbar, bei einem Endgerät sein Elternteil), weil Home Assistant dafür keine Entität bietet. Ein Thread-Endgerät bekommt die Karte "Verbunden über" wie die Bluetooth-Karte (der Router, an dem es hängt, Anteil, Mittelwert und die Wechsel des Elternteils), ein Thread-Router die Karte "Nachbarn" mit der jetzigen Tabelle; im Popup steht die Rolle (Router, Leader, Endgerät, schlafendes Endgerät, Bridge) als zweite Zeile unter "Thread", und "Verbunden über" nennt den Router; ist er ein Gerät des Panels, öffnet ein Tipp auf die Kachel es; ein Thread-Router, der keinen einzelnen Elternteil hat, zeigt stattdessen die Kachel "Stärkster Nachbar". Dasselbe gilt für Bluetooth: die Kachel "Verbunden über" nennt den Proxy oder Adapter mit dem Namen seines Geräts in Home Assistant und öffnet ihn, wenn das Panel ihn zeigt. Bluetooth-Geräte bekommen zusätzlich die Karte "Empfänger": Ein Balken zeigt, über welchen Empfänger (Bluetooth-Adapter oder Proxy) das Gerät gehört wurde, Lücken sind schraffiert, und je Empfänger eine Zeile nennt den aktuellen Wert samt Alter, Anteil und mittleren Empfang im Zeitraum sowie die letzten Wechsel (Empfängernamen ohne Adressen). Wurde das Gerät längere Zeit über einen deutlich schwächeren Empfänger gehört, sagt das ein Hinweis. Den Weg zeichnet das Panel selbst auf, ab dem Update. Die Zeilen zeigen, welche Empfänger das Gerät gerade hören ("gerade -76 dBm · vor 8 s", alle paar Sekunden neu); der Empfänger, dessen Wert zählt, trägt die Marke "✓ zählt". Kennzahlen stehen als Kacheln oben, alle Hinweise (Quelle, Median, Lücken) hinter einem Info-Knopf. Damit einzelne Meldungen nicht entscheiden, ist der gezeigte Empfang bei Bluetooth, ZHA und nicht aufgezeichneten Sensoren, und damit auch "schwach", der Median der letzten 5 Minuten (das Fenster sagt es). Wechselt ein Gerät den Empfänger sehr oft (mehr als 1000 Wechsel), bleibt 7 Tage jeder Wechsel gespeichert, danach der überwiegende Empfänger je Stunde und nach 31 Tagen je Tag.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/signal-via.png" alt="Abschnitt Verbunden über mit Empfängern, Anteil und Wechseln" width="560"></p>

### Batterie mit Prognose

Der Batterie-Verlauf reicht bis zu 12 Monate zurück, mit markiertem Batteriewechsel. Die Prognose rechnet vom letzten Batteriewechsel (höchstens ein Jahr) bis zur Warnschwelle des Geräts und sagt, wie sicher sie ist.

**Batterietyp:** Welche Batterie ein Gerät braucht (zum Beispiel "CR2032" oder "2× AAA"), zeigt die Kachel "Batterietyp" in der Übersicht des Geräte-Fensters, klein darunter die Herkunft. Drei Quellen, in dieser Reihenfolge: Ein eigener Wert (Geräte-Popup › Einstellungen › Batterie, Feld "Batterietyp") gilt immer zuerst. Ohne eigenen Wert gilt der von [Battery Notes](https://github.com/andrew-codechimp/HA-Battery-Notes), falls installiert (das Panel liest ihn nur, es ändert nichts an Battery Notes). Ohne Battery Notes gilt die öffentliche Bibliothek (über 2000 Geräte; die Community pflegt sie im Projekt Battery Notes, MIT-Lizenz). Device Panel führt davon eine geprüfte Kopie im eigenen Repository (`data/battery_library.json`), die ein GitHub-Workflow jeden Tag mit der Quelle abgleicht; eine kaputte oder stark geschrumpfte Fassung übernimmt er nicht. Dazu kommen eigene Einträge für Geräte, die dort fehlen oder unter einem anderen Namen stehen (`data/battery_library_own.json`, zum Beispiel Geräte über Matter); sie werden beim Abgleich zusammengeführt. Fehlt dein Gerät, melde es im [Issue-Tracker](https://github.com/Diegofuego871/ha-device-panel/issues) mit Hersteller und Modell, wie sie im Geräte-Fenster stehen, und dem Batterietyp. Das Panel lädt nur diese Kopie, einmal am Tag, und ordnet die Geräte über Hersteller und Modell zu; widersprechen sich mehrere Einträge, gilt keiner. Gesendet wird dabei nichts. Ist der Abruf gestört (kein Netz, Datei nicht erreichbar oder kaputt), gilt der zuletzt geladene Stand weiter, auch nach einem Neustart; das Panel versucht es nach einer Stunde wieder, bei anhaltender Störung in wachsenden Abständen bis einmal am Tag. Der Schalter "Öffentliche Bibliothek" (Einstellungen › Überwachung und Meldungen › Batterie, Standard: an) schaltet den Abruf ab; darunter steht, wie viele Geräte die Bibliothek kennt und wann sie geladen wurde, bei einer Störung der Grund und der Stand, der weiter gilt. Der geerbte Wert steht grau im leeren Feld, die Pille daneben nennt die Quelle ("Battery Notes" oder "Öffentliche Bibliothek"); Feld leeren: es gilt wieder der geerbte Wert. Passt kein Eintrag von selbst (zum Beispiel weil Hersteller oder Modell über Matter anders heissen), öffnet "Bibliothek durchsuchen" unter dem Feld ein Dropdown: Suche über Hersteller, Modell, Modell-ID, Hardware und Typ (alle Wörter müssen passen, vorbelegt mit dem Hersteller des Geräts, Einträge dieses Herstellers zuerst); ein Tipp auf einen Treffer übernimmt dessen Typ als eigenen Wert (gilt mit "Speichern"). Ist Battery Notes installiert, lädt die Suche die Bibliothek bei Bedarf einmal, solange der Schalter "Öffentliche Bibliothek" an ist. "Rechargeable" aus der Bibliothek zeigt das Panel als "Akku". In der Liste gibt es dazu die Spalte "Batterietyp" (auf dem Handy die Angabe der Karte), standardmässig aus (Ansicht anpassen). Nur solange sie eingeschaltet ist, erscheint der Filter-Chip "Batterietyp": er zeigt nur Geräte mit den gewählten Typen, zum Beispiel alle mit CR2032 vor dem Batterie-Einkauf. In der Batterie-Meldung steht der Batterietyp ab Werk mit ("Batterie CR2032"); abwählen lässt er sich unter Einstellungen › Überwachung und Meldungen › Batterie › "Inhalt der Meldung".

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/battery.png" alt="Batterie-Verlauf mit Batteriewechsel, Warnschwelle und Prognose" width="480"></p>

### Protokoll eines Geräts

Ein Fenster mit allem zu einem Gerät: Ausfälle und Rückkehr mit der Dauer, Batterie, Laden, Empfang, Updates, neue Geräte, Push, Meldungen von Magic Push und Läufe von Routinen, nach Tagen. Ein Balkendiagramm zeigt die Einträge je Tag (bei langen Zeiträumen je Woche, Störungen rot) und folgt den Chips und der Suche; ein Tipp auf einen Balken setzt den Zeitraum auf diesen Tag. Chips filtern nach Art, ein Tipp auf einen Eintrag wie "wieder online nach 9 Min.: Meldung wird gesendet" zeigt die gesendete Meldung (Titel, Text, Ziel und Ergebnis), ein Tipp auf eine Magic-Push-Zeile zeigt die Meldung, ein Tipp auf eine Routine-Zeile ihren Trace. Die Reiter "Magic Push" und "Routinen" behalten ihre Auswertung mit Kennzahlen und Diagramm. Es öffnet mit "Protokoll" oben rechts im Geräte-Popup und über den Kopf der Übersichten von Magic Push und Routinen für alle Geräte.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/devicelog.png" alt="Protokoll eines Geräts: Liste nach Tagen mit Chips für Ausfall, Empfang, Updates, Magic Push und Routinen" width="640"></p>

### Lebenszeichen einer Entität

Im Reiter "Entitäten" zeigt die Marke "Lebenszeichen", welche Entitäten entscheiden, ob ein Gerät als ausgefallen gilt. Die Marke ist ein Knopf: ein Tipp schliesst die Entität aus (gestrichelter Rand, durchgestrichen), ein weiterer zählt sie wieder mit; "Speichern" übernimmt die Wahl. So verhindert man, dass ein selbst angehängter Helfer, der immer verfügbar ist, einen Ausfall verdeckt.

### Einstellungen pro Gerät

Jedes Gerät kann die Vorgaben im Reiter "Einstellungen" seines Pop-ups überschreiben: eine eigene "Ausgefallen nach"-Zeit, kein Online-Status oder keine Überwachung (dieselben Zeilen wie bei einer Integration), Batterie-Warnung, Empfang-Warnung, Laden und Ausfall- und Online-Meldungen ausgeschaltet. Jede Zeile zeigt, woher der Wert stammt und wie der Standard wäre. Ein Symbol neben dem Namen in der Liste markiert Geräte mit eigenen Einstellungen.

</details>

## Meldungen

Alles, was dich benachrichtigt, folgt einem Prinzip: Du setzt einmal eine Vorgabe, änderst sie für alle Geräte einer Integration (oder eines Labels) und überschreibst sie bei Bedarf auf einem einzelnen Gerät. Die genauere Ebene gewinnt; ein Label steht zwischen Gerät und Integration.

### Das Prinzip

Die Grafik zu den vier Ebenen steht am Anfang dieses Handbuchs: [Die vier Ebenen](#die-vier-ebenen).

- **Allgemein:** in den Einstellungen unter "Überwachung und Meldungen", die Vorgabe für alle Geräte
- **Integration:** am selben Ort, Reiter "Integrationen": eine Liste aller Integrationen mit dem, was von der Vorgabe abweicht, und eine Detailseite pro Integration mit eigenen Reitern
- **Label (optional):** in den Einstellungen unter "Überwachung und Meldungen", Reiter "Labels" (neben "Integrationen"): ein Label aus Home Assistant bekommt dieselben Reiter wie eine Integration und gilt für alle Geräte, die es tragen, vor der Integration und nach dem Gerät. Bei mehreren Labels gilt das strengste ("Nicht überwachen", dann die längere Zeit oder die tiefere Schwelle)
- **Gerät:** im Pop-up des Geräts, Reiter "Einstellungen": nur dieses Gerät, mit der Herkunft jedes Werts
- **Herkunft:** jede Einstellung sagt, woher sie stammt (Standard, Integration, Label oder Gerät), und ein Chip "Eigene Einstellung" filtert Geräte mit eigenen Werten (die kleinen Markierungen neben den Gerätenamen sind standardmässig aus; der Schalter "Markierungen für eigene Einstellungen" steht in der Ansicht); in den Einstellungen lassen sie sich einzeln oder alle auf einmal zurücksetzen

### Vom Ausfall zur Meldung

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/graphics/de/notification-flow.png" alt="Sechs Schritte vom Ausfall eines Geräts bis zur Meldung, mit der Ebene, die jeden Schritt entscheidet" width="900"></p>

<details>
<summary><b>Mehr zu den Ausfall-Meldungen</b></summary>

- **Zwei Zeiten, nicht addiert:** "Ausgefallen nach" (Standard 2 Minuten) entscheidet, wann das Panel das Gerät als ausgefallen zeigt, "Erst melden nach" entscheidet, wann die Meldung kommt; beide laufen ab Beginn des Ausfalls, und die zweite kann nicht kürzer sein als die erste; beide lassen sich global, pro Integration und pro Gerät einstellen
- **Instabil:** Ein Gerät, das online ist, aber in 24 Stunden mehrere Unterbrüche hatte (Standard 3), gilt als instabil; "Instabil ab" lässt sich global, pro Integration, pro Label und pro Gerät einstellen
- **Verbindungssensor:** Ein Verbindungssensor (zum Beispiel "Cloud" bei einem Shelly oder "Android Auto" bei einem Handy) entscheidet allein, ob ein Gerät online ist. "Verbindungssensor zählt" schaltet das global, pro Integration, pro Label oder pro Gerät ab; dann zählen die übrigen Entitäten des Geräts. Im Reiter "Entitäten" ist ein Verbindungssensor, der nicht zählt, gesperrt, und ein Tipp nennt, wo er ausgeschaltet wurde
- **Ausfall bei Stille:** Manche Sensoren behalten bei leerer Batterie einfach ihren letzten Wert und werden nie "nicht verfügbar". Mit "Ausfall bei Stille" (Standard: aus) gilt ein Gerät als ausgefallen, wenn keines seiner Lebenszeichen eine eingestellte Zeit lang etwas gemeldet hat (10 Minuten bis 12 Monate, eingegeben als Wert und Einheit: Minuten, Stunden, Tage, Monate). Jede Meldung zählt, auch eine mit unverändertem Wert; der Ausfall beginnt bei der letzten Meldung und endet erst mit der nächsten echten, auch über einen Neustart von Home Assistant hinweg (das Panel führt eine eigene Liste der letzten Meldungen). Einstellbar global, pro Integration, pro Label und pro Gerät (Gerät > Label > Integration > global). Die Kachel "Zuletzt gemeldet" im Geräte-Fenster und die Spalte "Zuletzt gemeldet" der Tabelle (als Standard ausgeblendet, sortierbar; auf dem Handy als Angabe der Karte und Sortierung) zeigen, wie lange jedes Gerät schon still ist; das hilft bei der Wahl der Zeit. Ein Tipp auf die Kachel führt zum Reiter "Entitäten", wo die Entität, die zuletzt gemeldet hat, kurz aufleuchtet. Die Regel wirkt nur bei Integrationen, die auch unveränderte Werte in Home Assistant schreiben.
- **Eine Meldung pro Integration:** fallen mehrere Geräte einer Integration zusammen aus (Standard ab drei, einstellbar), kommt eine Meldung für diese Integration statt vieler; die Meldung wartet bis zu einer Minute auf weitere Geräte, die Rückkehr wird ebenso zusammengefasst
- **Ruhezeit:** eine globale Ruhezeit mit eigenen Zeiten je Wochentag hält die gewählten Meldungsarten zurück (je Art wählbar, auch Magic Push und Status-App) und sendet sie danach als Zusammenfassung oder einzeln; kritische Magic-Push-Meldungen kommen immer sofort
- **Sichern und wiederherstellen:** alle Einstellungen (Meldungen, Anzeige, pro Gerät, KI, auf Wunsch Routinen und Magic Push) in eine Datei und zurück, mit Vorschau der Änderungen, Hinweis auf Fehlendes (Gerät, Integration, Push-Ziel) und Rückgängig; keine Zugangsdaten oder Tokens in der Datei, mit einer Ausnahme: der Bereich "Meldungen und Überwachung" enthält die Ping-Adressen deiner HealthCheck-Dienste. Wer eine Adresse kennt, kann Lebenszeichen fälschen; gib die Datei darum nur ohne diesen Bereich weiter
- **Wieder online:** "Wieder online" mit der Dauer des Ausfalls ersetzt die Ausfall-Meldung
- **Empfängergruppen (Administratoren):** mehrere Empfänger unter einem Namen, zum Beispiel alle Handys der Familie, als eigener Dienst `notify.<name>` in Home Assistant, den du überall als Ziel wählen kannst (auch in Automationen). Einstellungen › Überwachung und Meldungen, ganz oben in "Allgemein" (und im Einrichtungsassistenten, Schritt "Meldungen", dasselbe Fenster). Ein Aufruf geht an jedes Mitglied einzeln, ein Handy, das aus ist, hält die anderen also nie auf; ein Name, den es schon als Dienst gibt, wird abgelehnt, und der Name ist nach dem Anlegen fest. Gruppen, die Home Assistant selbst kennt (aus der Konfiguration), stehen nur lesbar in der Liste, mit dem Filter "Eigene" / "Home Assistant"
- **Push-Aktionen einer Ausfall-Meldung:** das Gerät im Panel öffnen, das Gerät 24 Stunden stumm schalten oder seine Überwachung pausieren, bis es wieder online ist (als Schaltflächen unter der Meldung in der Companion-App). Auch deine eigenen Magic-Push-Meldungen können Push-Aktionen tragen, siehe "Magic Push"
- **Anhaltende Benachrichtigung:** auf Wunsch zusätzlich eine Meldung in Home Assistant, solange Geräte ausgefallen sind, pro Integration

</details>

<details>
<summary><b>Wohin die Meldung geht und die Arten von Meldungen</b></summary>

### Wohin die Meldung geht

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/graphics/de/notification-targets.png" alt="Ein Push-Ziel für alles, ein eigenes Ziel je Reiter, Magic Push und Routinen wählen ihren Empfänger selbst" width="900"></p>

- **Ein Push-Ziel:** ein Notify-Dienst, eine Gruppe oder eine Notify-Entität für alle Meldungen
- **Eigenes Ziel pro Reiter:** Ausfall, Batterie, Laden, Neue Geräte, Updates, Panel-Updates und Routinen können je an einen anderen Empfänger senden
- **Aussehen:** jede Meldung zeigt das Symbol ihrer Integration und ein Emoji, das du pro Art ändern kannst; jeder Titel beginnt mit einem passenden Emoji

### Die Arten von Meldungen

Jede Art hat in den Einstellungen einen eigenen Reiter. Ausfall, Batterie, Laden, Neue Geräte und Empfang sind auch Reiter jeder Integration, und Ausfall, Batterie, Laden und Empfang Reiter jedes Geräts (ein Gerät zeigt nur die Reiter, für die es etwas gibt: ohne Batterie entfallen "Batterie" und "Laden", ohne Empfangswert "Empfang"), damit die Ebenen für jede davon gelten. Ein Label hat dieselben Reiter wie eine Integration, dazu "Updates" und "Typ".

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/settings-outage.png" alt="Reiter Ausfall: Ausgefallen nach, Erst melden nach, Erkennung und Meldung" width="560"></p>

- **Ausfall und wieder online:** Push, anhaltende Benachrichtigung und Sammelmeldung, mit Beginn, Dauer, Bereich und Integration
- **Batterie:** einmal pro Gerät beim Unterschreiten der Schwelle (Standard 15 %, von 1 bis 50 %), sofort oder als tägliche Sammelmeldung, mit einer anhaltenden Benachrichtigung aller betroffenen Geräte (Name, Stand, Bereich und, wenn bekannt, Batterietyp); der Inhalt ist wählbar (Stand, Bereich, Integration, Hersteller / Modell, Batterietyp), Standard: Stand, Bereich und Batterietyp (neue Installationen beginnen auch mit der Integration), zum Beispiel "8 % · Flur · Batterie CR2032" (ein Akku erscheint als "Akku"; ohne bekannten Typ fällt die Angabe weg)
- **Laden:** Während ein Gerät lädt, zeigt sein Popup über der Statistik eine breite Kachel "Lädt": Stand, Balken mit dem Ziel ("Voll ab"), die Restzeit (dieselbe Schätzung wie die Live-Aktivität, sie erscheint erst, wenn sie trägt, bis dahin steht "Restzeit folgt ...") und die Uhrzeit, zu der es fertig ist; die Batterie-Kachel sagt "lädt · noch 25 Min.". Gibst du die Akku-Kapazität des Geräts in Wattstunden an (Geräte-Popup › Einstellungen › Batterie, sichtbar, sobald das Gerät geladen werden kann), schätzt die Kachel auch die Leistung, die ins Akku geht, und die Übersicht zeigt eine kleine Kachel mit der Kapazität. Die letzten 20 Ladungen eines Geräts werden aufbewahrt: Die Kachel "Ladungen" in der Statistik öffnet ein Fenster mit der gewählten Ladung als Kurve (Stand, mit Kapazität auch die Leistung in Watt), Dauer, durchschnittlicher und höchster Leistung und den Ladungen nach Datum (nur Administratoren). Als Ladung zählt eine sauber steigende Kurve (Rauschen und Temperatur bleiben weg); ein Gerät mit eigener Ladeanzeige zeichnet Beginn und Ende genau nach ihr auf. Aufgezeichnet werden nur Geräte, die das Panel als ladefähig kennt; unter Einstellungen › Laden des Geräts lässt sich "Ladungen aufzeichnen" auf automatisch, ein oder aus stellen. Push, wenn ein Gerät voll geladen ist ("Voll ab", Standard 100 %) oder die Ladung vorzeitig endet, standardmässig aus und nur für wiederaufladbare Geräte; Geräte, die gerade laden, bekommen den Chip "Lädt" mit grüner Markierung und Ladebalken
- **Live-Aktivität:** auf Wunsch der Ladefortschritt auf dem Sperrbildschirm (iPhone, Live-Aktivität) oder als Live-Update (Android 16), mit leisen Aktualisierungen und, sobald sie verlässlich ist, einer Schätzung, wann das Ziel erreicht ist ("fertig gegen 14:35"), standardmässig aus Wischst du sie auf dem iPhone weg, bleibt sie bis zum nächsten Laden weg (in der ersten Minute wird das nicht erkannt; bei einer Gruppe gilt es für die ganze Gruppe)
- **Neue Geräte:** ein Sammelfenster, dann eine Meldung mit allen neu erschienenen Geräten; das Gerät trägt drei Tage die Markierung "Neu"
- **Update-Erinnerung:** täglich, wöchentlich oder sofort für Updates von Home Assistant, Add-ons, Marketplace und Geräte-Firmware (standardmässig jede Art), einstellbar pro App, pro Integration und pro Firmware, auf Wunsch wiederholt, solange ein Update offen bleibt; ersetzt zwei selbstgebaute Automationen
- **Empfang:** eine Warnschwelle pro Verbindungsart, pro Integration und pro Gerät (Standard schwach unter -80 dBm oder LQI 61), auch abschaltbar
- **Panel-Updates:** ein optionaler Push einmal pro Version, wenn eine neue Version des Panels gefunden oder installiert wird

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/integ-detail.png" alt="Detail einer Integration mit Reitern für Ausfall, Batterie, Laden, Neu, Empfang und Geräte" width="560"></p>

</details>

<details>
<summary><b>Labels und Geräte ohne Online-Status</b></summary>

### Labels

Labels sind die Labels, die du Geräten in Home Assistant gibst (Einstellungen › Bereiche, Labels & Zonen). Sie fassen Geräte über Integrationen hinweg zusammen, zum Beispiel "oft offline" für Geräte, die keine Meldung auslösen sollen.

- **Einrichten:** Einstellungen › Überwachung und Meldungen › Reiter "Labels": das Plus wählt ein Label (nur Labels, die an mindestens einem Gerät hängen); die Detailseite hat die Reiter einer Integration, dazu "Updates" und "Typ"
- **Rangfolge:** Gerät › Label › Integration › Global; eine Wahl am Gerät gilt immer
- **Mehrere Labels:** das strengste gilt: zuerst "Nicht überwachen", sonst die längere Zeit oder die tiefere Schwelle; bei Typ, Verbindungsart und Meldung an oder aus zählt das Label weiter oben in der Liste (verschieben mit "Nach oben" / "Nach unten")
- **Im Panel:** der Filter-Chip "Label" (Mehrfachauswahl, "Ohne Label", kombinierbar mit den anderen Filtern) erscheint, sobald ein Gerät ein Label trägt; das Pop-up eines Geräts zeigt "Wie Label" und die Herkunft "Label <Name>"
- **Nur Geräte:** Labels an Geräten zählen, Labels an Entitäten nicht; "Label entfernen" löscht die Einstellungen des Labels und lässt Home Assistant unberührt

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/settings-labels.png" alt="Einstellungen, Reiter Labels: ein Label ohne Online-Status mit den Zeilen Überwachen, Online-Status beobachten und Ausgefallen nach" width="560"></p>

### Ohne Online-Status

Manche Geräte melden sich nur ab und zu, zum Beispiel Bluetooth-Sensoren, und wirken sonst dauernd ausgefallen. "Ohne Online-Status" lässt sie für Batterie, Laden, Empfang und Updates überwacht, sie haben aber keinen Online-Status, keine Ausfälle, keine Ausfall-Statistik und keine Ausfall-Meldungen.

- **Wo:** dieselben Zeilen bei einer Integration, einem Label und in den Einstellungen eines Geräte-Popups: "Überwachen" über den Reitern (es gilt für alle; ausgeschaltet entfallen die Reiter für Ausfall, Batterie, Laden und Empfang) sowie "Online-Status beobachten" und "Ausgefallen nach" im Reiter "Ausfall". "Online-Status beobachten: aus" bedeutet überall dasselbe. Am Gerät schaltet eine eigene Zeit den Status wieder ein
- **Pause:** Ein Gerät lässt sich zeitweise aus der Überwachung nehmen (zum Beispiel Gartengeräte über den Winter): In der Zeile "Überwachen" des Geräte-Popups öffnet der Chip "Pausieren …" ein Fenster mit "Bis wieder online" (endet von selbst, sobald das Gerät wieder erreichbar ist) oder "Bis Datum" (1 Monat, 3 Monate, 1. April oder ein eigenes Datum). Während der Pause bleibt das Gerät mit der Pille "Pausiert bis …" in der Liste und hat wie bei "Überwachen: aus" keine Ausfälle, Batterie-Warnung, Statistik und Meldungen; das Ende steht im Protokoll, danach läuft die Überwachung wieder. Die Meldung über ein ausgefallenes Gerät hat zusätzlich einen Knopf "Pausieren bis online", und das Popup eines ausgefallenen Geräts bietet "Pausieren" gleich im Kopf an. Ein Filter-Chip "Pausiert" (nur, wenn ein Gerät pausiert ist) listet sie.
- **Rangfolge:** Gerät › Label › Integration; bei mehreren Labels gilt das strengste: "Nicht überwachen", dann "Ohne Online-Status", dann eine Zeit
- **Im Panel:** ein grauer Ring statt des Punkts, eine Zeile in der Kachel "Verfügbarkeit" ("N ohne Online-Status") und der Filter-Chip "Ohne Online-Status" (wie alle Chips ausblend- und verschiebbar)
- **Einrichtungsassistent:** im Schritt "Meldungen", Reiter "Ausfall", ein Ring-Schalter je Integration und Gerät sowie der Schalter auf der Karte eines Labels

</details>

## Magic Push: eigene Meldungen

Eigene Meldungen pro Gerät ohne Automation, im Reiter "Magic Push" des Geräts. In den Einstellungen (Abschnitt "Magic Push") schaltest du den Reiter ein oder aus, wählst, ob er nur bei Geräten mit Meldung (Standard) oder bei jedem Gerät erscheint, und legst einen Standard-Empfänger für neue Meldungen fest (Standard: das Ziel aus "Überwachung und Meldungen"; bestehende Meldungen bleiben, wie sie sind).

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/magic-tab.png" alt="Reiter Magic Push eines Geräts mit zwei Meldungen" width="560"></p>

<details>
<summary><b>So funktioniert Magic Push</b></summary>

- **Jeder Wert:** einen Wert des Geräts wählen oder eine beliebige Entität von Home Assistant, die dem Gerät zugeordnet bleibt
- **Wann:** über, unter, ist oder ändert sich; mehrere Bedingungen mit Und/Oder und Gruppen verknüpft; wie lange sie gelten muss; wie lange der Wert normal bleiben muss, bevor zurückgesetzt wird, und bei welchem Wert
- **Empfänger:** jedes Notify-Ziel, auf Wunsch als kritische Mitteilung mit einer Lautstärke von 1 bis 10, und wie oft wiederholt wird
- **Uhrzeit als Bedingung:** eine Uhrzeit ("10:00") oder ein Zeitfenster "von bis" (auch über Mitternacht; es braucht eine Gerätebedingung), an gewählten Wochentagen; eine Uhrzeit allein (eine Erinnerung ohne Gerätezustand, zum Beispiel jeden Montag um 10:00) oder mit dem Zustand von Geräten durch "und" / "oder" verknüpft
- **Senden zu einer Uhrzeit:** statt "sofort" kann eine Meldung bis zu einer Uhrzeit zurückgehalten werden (zum Beispiel "Filter tauschen" um 10:00); sie kommt zur nächsten Uhrzeit, wenn die Bedingung dann noch gilt, entfällt, wenn der Wert vorher wieder normal ist, und kann täglich zu dieser Uhrzeit wiederholt werden
- **Push-Aktionen:** Ein Schalter im Schritt "Text" fügt der Meldung bis zu drei Aktionen hinzu; jede erscheint als Schaltfläche unter der Meldung auf dem Handy. Jede hat einen Titel (dieselben Variablen wie im Text, als Chips direkt beim Titel, dazu `{action}`, das für die gewählte Art steht: "Quittieren", "Öffnen", "Erinnern morgen 08:00" oder der Name der Routine; neue Push-Aktionen beginnen damit, du kannst es ändern oder löschen) und eine Art: **Routine** (durchsuchbare Liste aller Routinen; ein Tipp führt sie aus, eine Folge-Meldung sagt, wie es ausging), **Erinnern** (die Meldung kommt nach 15 Minuten, 1 Stunde oder morgen zu einer Uhrzeit deiner Wahl (vorbelegt 08:00) nochmals, mit dem dann gültigen Wert, solange die Bedingung noch gilt; Erinnerungen überstehen einen Neustart), **Öffnen** (das Gerät im Panel oder in Home Assistant) oder **Quittieren** (bestätigt die Meldung; keine Wiederholung, bis das Gerät wieder normal ist). Was ein Tipp tut, steht in der gespeicherten Meldung, nie in der Benachrichtigung selbst: ein gefälschter Tipp startet nichts. Ein Knopf gilt 7 Tage und nur, solange die Meldung eingeschaltet ist; danach steht im Protokoll "abgelaufen". Die Meldung "wieder normal" trägt keine. Sie gehören zur Sicherung
- **Vorschau:** zeigt das Logo der Integration des Geräts, wie es die echte Meldung trägt
- **Text:** Titel und Inhalt mit Variablen, die zum Wert passen (Name, Wert, Einheit, Schwelle, Bereich und mehr), mit Vorschau und einem Rückblick auf die letzten 24 Stunden vor dem Speichern
- **Assistent:** öffnet in einem eigenen Fenster (Vollbild auf dem Handy), fünf Schritte: Bedingungen, wie lange, Versand, Text, Name
- **Übersicht:** die App "Magic Push" (im Launcher) öffnet ein Fenster mit allen Meldungen aller Geräte, eine Karte pro Gerät, mit Suche und Filter; sind mehrere Geräte sichtbar, sind alle Karten zugeklappt (auch bei einer Suche), bei einer Meldung sitzt ihr Schalter im Kopf, bei mehreren bekommt jede Meldung eine schlanke Zeile mit Schalter, und aufgeklappt stehen unter dem Namen der Bereich und "Gerät öffnen"; unten legt "Neue Meldung" eine neue an (zuerst das Gerät wählen, dann wie im Popup des Geräts)
- **Protokoll:** ein Fenster für alles zu einem Gerät. Es öffnet mit dem Knopf "Protokoll" oben rechts im Geräte-Popup (links vom Herz), über die Karten und Links von Magic Push und Routinen oder über den Kopf der Übersichten von Magic Push und Routinen (für alle Geräte). Drei Reiter: **"Alles"** listet Ereignisse, Ausfälle (mit Dauer), Batterie, Laden, Updates, neue Geräte, Push, Magic Push und Routinen des Geräts (oder aller Geräte) in einer Liste nach Tagen, mit Chips, die nur Arten mit Einträgen zeigen, Suche und einem Tipp auf eine Magic-Push-Zeile für die Meldung, wie gesendet, oder auf eine Routine-Zeile für ihren Trace. **"Magic Push"** und **"Routinen"** behalten ihre Auswertung: jede Meldung oder jeder Lauf mit Datum, Art, Titel und Text, wie gesendet, Wert, Empfänger und was daraus wurde (gesendet, zurückgehalten, fehlgeschlagen). Zeitraum 7 Tage bis 12 Monate oder eigene Daten, Kennzahlen, ein Balkendiagramm (je Tag, bei langen Zeiträumen je Woche; ein Tipp auf einen Balken wählt den Tag), Auswahl, Suche, ein Download der Auswahl (zugleich der Weg zum Kopieren) (Reiter, Zeitraum, Chips, Suche; "Alle" ohne Filter ist alles Gespeicherte) als Textdatei. Auch der Empfang erscheint: das Panel schreibt einen Eintrag, wenn ein Gerät schwach wird und wenn es wieder in Ordnung ist (Prüfung alle 5 Minuten, ein Wechsel zählt nach zwei Prüfungen hintereinander). Aufbewahrt wird, solange Platz ist: höchstens 5000 Einträge je Meldung und 30 MB für alle zusammen (einstellbar unter Panel › Speicher)

</details>

## Routinen

Schaltet eine Entität eines Geräts einmalig oder nach Zeitplan, ohne Automation.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/routine-tab.png" alt="Reiter Routinen eines Geräts mit einer Routine" width="560"></p>

<details>
<summary><b>Was Routinen können</b></summary>

- **Was:** die Entität und die Aktion wählen (ein, aus, umschalten; **drücken** bei Buttons, die wie eine Szene nichts zum Zurückschalten haben; **setzen** bei Zahlen und Auswahlen wie der Helligkeit eines Displays, das nur "wie vorher" zurückgeht), auf Wunsch nach einer Weile zurückschalten. Über die Übersicht "Alle Routinen" angelegt, heisst die erste Seite "Gerät, Gruppe oder Szene?": neben den Geräten stehen **Szenen** (Aktion "Aktivieren", nichts zum Zurückschalten) und **Gruppen** (zum Beispiel eine Lichtergruppe, verhält sich wie eine einzelne Lampe), beide ohne Gerät; die erste Seite listet jedes Gerät, jede Gruppe und jede Szene als eigene Zeile, mit einem Filter oben (Alle, Geräte, Gruppen, Szenen) und einer kleinen Pille an Gruppen und Szenen, und die Suche findet sie über ihren Namen; eine gewählte Szene braucht keine Seite "Was" mehr, eine gewählte Gruppe fragt nur noch nach der Aktion
- **Als Timer:** "Wann" › "In …" lässt eine Routine einmal nach einer Dauer ablaufen (10 Sekunden bis 7 Tage), "Zurückschalten" › "Nach Dauer" schaltet nach einer Weile zurück, und ein Auslöser mit "mindestens so lange erfüllt" startet bei jedem Eintreten neu. So schaltet sich zum Beispiel ein Ladegerät jedes Mal nach 2 Stunden aus: Auslöser "Steckdose ist ein", mindestens 2 Stunden, Aktion "aus"
- **Mehrere Geräte:** am Ende der Seite "Was" (oder "Optionen") fügt der Knopf "+ Gerät hinzufügen" ein weiteres Gerät an; die Seiten Gerät, Was und Optionen wiederholen sich dafür. Die Geräte stehen als Karten in fester Reihenfolge, die bearbeitete ist offen. Jedes Gerät hat seine eigene Aktion, Optionen und sein "Danach" (aus oder wie vorher); Zeit oder Auslöser, Zurückschalten (wann), Push, an/aus und Name gelten für alle. Bis zu 10 Geräte. Alle werden zugleich geschaltet, ein Fehler stoppt die anderen nicht (das Protokoll sagt dann "teilweise geschaltet"). Die Routine steht im Reiter und in der Karte jedes Geräts, das in ihr vorkommt: zugeklappt wie bisher, aufgeklappt mit einer Zeile je Gerät
- **Optionen:** Kann die Entität beim Einschalten etwas einstellen, folgt eine eigene Seite: Licht Helligkeit, Farbtemperatur und Farbe; Rollladen Position; Klima Soll-Temperatur und Modus; Medien Lautstärke; Ventilator Stufe. Eine Vorschau zeigt das Ergebnis (die Lampe leuchtet in der gewählten Farbe), geschaltet wird damit nichts, und "Jetzt ausführen" probiert die echte Stärke; ohne Angabe bleibt alles "wie zuletzt"
- **Zurückschalten:** nach einer Weile zurück auf "aus" (das Gegenstück) oder "wie vorher": Die Routine merkt sich die Szene vor dem Schalten (zum Beispiel Helligkeit und Farbe) und stellt sie wieder her, so kann eine Lampe kurz heller werden und danach wieder sein wie vorher. Eigene Seite "Zurückschalten": nie, nach einer Dauer, zu einer Zeit oder durch einen Auslöser (zum Beispiel um 20:00 ein, aus wenn der Regensensor trocken ist), mit "spätestens nach" als Sicherung. Wer "durch einen Auslöser" auf etwas anderes stellt, während die Routine darauf wartet, bricht das Warten ab: Das Gerät bleibt, wie es ist, und die Routine reagiert wieder auf ihren nächsten Auslöser (mit "spätestens nach" schaltet sie zu diesem Zeitpunkt noch zurück)
- **Wann:** in X Minuten, einmal an einem Datum und zu einer Uhrzeit oder wiederholt täglich, wöchentlich an gewählten Wochentagen oder monatlich, mit einer Prüfung der nächsten Ausführungen vor dem Speichern; oder **durch einen Auslöser** statt einer Uhrzeit: beliebige Entität, "über" / "unter" / "ist" / "ändert sich", mehrere Bedingungen mit "und" / "oder" wie bei Magic Push, "mindestens so lange erfüllt", ein optionales Zeitfenster (auch über Mitternacht), eine Pause nach dem Schalten und "nur einmal". Jede Zeit hat Schnellwahlen und ein Feld für eine eigene Zeit (die Pause nicht unter 1 Minute). Es schaltet nur, wenn die Bedingung neu eintritt
- **Liste:** Jede Zeile zeigt, wann die Routine als Nächstes läuft; eine ausgeschaltete sagt fett "Aus" und dahinter, wann sie laufen würde ("nächster Lauf wäre morgen 10:00").
- **Test:** ein Knopf "Jetzt ausführen" probiert den gewählten Schalter aus
- **Erinnerung:** auf Wunsch ein Push im Moment des Schaltens, mit Vorschau und eigenem Empfänger; bei einer Routine mit Zurückschalten kann der Push die Push-Aktion "Sofort zurückschalten" tragen (eine Schaltfläche unter der Meldung, die das Zurückschalten sofort ausführt, solange es noch wartet)
- **Läuft in Home Assistant:** mit dessen Zeitzone, eine Routine löst also auch bei geschlossenem Panel und nach einem Neustart aus (innerhalb eines Nachhol-Fensters, das du festlegst), und "Alle Routinen pausieren" ist ein Schalter, auf Wunsch mit "Pausieren bis" (ein Chip neben dem Schalter öffnet ein kleines Fenster mit Schnellwahlen und eigener Zeit; danach laufen alle Routinen von selbst wieder; eine Warnung im Reiter jedes Geräts zeigt die Pause); ein Schaltbefehl ohne Antwort endet nach 45 Sekunden
- **Übersicht:** der Blitz in der Kopfzeile (auch im Launcher) öffnet alle Routinen, eine Karte je Routine mit dem Namen, den du gewählt hast, als Titel (auch Szenen und Gruppen ohne Gerät), mit Suche und Filter, bearbeiten, ausführen, ein- oder ausschalten, löschen und Favoriten; ganz oben der Schalter "Alle Routinen pausieren" (derselbe wie in den Einstellungen, gilt sofort). Sind mehrere Routinen sichtbar, sind alle Karten zugeklappt (auch bei einer Suche), mit dem Schalter im Kopf, so lässt sich alles ohne Aufklappen ein- und ausschalten; bei genau einer ist sie offen, ausser im Reiter mit dem Herz: dort sind immer alle zugeklappt. Aufgeklappt stehen darunter das Gerät, sein Bereich und "Gerät öffnen"
- **Reiter im Geräte-Popup:** derselbe Aufbau wie die Übersicht: ein Suchfeld und die Filter Alle, Aktiv, Aus und Läuft (immer da), jede Routine als Zeile mit Uhrzeit, Name, Schalter und Pfeil; bei mehr als einer Routine sind alle zugeklappt (auch bei Suche und Filter), bei genau einer ist sie offen. Aufgeklappt die Wecker-Karte mit allen Aktionen (Bearbeiten, Ausführen, Protokoll, Löschen)
- **Protokoll und Trace:** "Protokoll" auf einer Karte (es öffnet das Protokoll des Geräts mit dieser Routine schon als Chip gewählt; "Alle Routinen" hebt den Filter auf; dazu der Protokoll-Knopf im Kopf des Geräts) listet jeden Lauf: Datum, Auslöser (Zeit, Auslöser, von Hand, Zurückschalten), Aktion und Ergebnis (ausgeführt, zurückgeschaltet, verpasst, pausiert, fehlgeschlagen). Gleicher Zeitraum, gleiches Diagramm, gleiche Auswahl und Suche wie bei Magic Push. Eine Zeile öffnet den **Trace**: jeder Schritt der Reihe nach (Auslöser und Verspätung, Zeitfenster, gemerkter Zustand, Aufruf mit Dauer und Ergebnis, geplantes Zurückschalten, Meldung), als Text kopierbar für die Fehlersuche. Aufbewahrt wird, solange Platz ist: höchstens 5000 Einträge je Routine und 30 MB für alle zusammen (einstellbar)

</details>

## Updates

Die App "Updates" (Administratoren) listet jedes offene Update, das Home Assistant kennt, in einem Fenster und startet sie von dort. Jede Zeile trägt das Logo ihrer Integration.

- **Was sie listet:** Geräte (Firmware), Apps (Add-ons), Marketplace, Home Assistant Core, Betriebssystem und Supervisor. Eine Zeile ohne Gerät (App, Marketplace, Home Assistant) öffnet den Dialog von Home Assistant mit den Release Notes.
- **Wählen:** Chips nach Art (Home Assistant, Apps, Marketplace) und nach Integration der Geräte wählen vor, Häkchen verfeinern, ein Knopf startet die Auswahl nach einer Bestätigung, auf Wunsch mit vorheriger Sicherung, wo das Update sie kann.
- **Warteschlange:** Die Integration arbeitet die Auswahl in einer Warteschlange ab, sie läuft also auch bei geschlossenem Fenster weiter: höchstens drei Updates gleichzeitig und eines je Integration.
- **Neustarts:** Updates, die Home Assistant oder den Rechner neu starten (Core, Betriebssystem), sind nie vorgewählt, laufen zuletzt und allein, und nur eines davon je Start. Die Rückfrage sagt es; die Anzeige endet mit dem Neustart.
- **Ausfall-Meldungen:** Während eines Geräte-Updates hält das Panel die Ausfall-Meldungen dieses Geräts zurück, während eines App-Updates die aller Geräte (Geräte können an der App hängen), dazu 5 Minuten danach.
- **Launcher und Erinnerung:** Das Symbol im Launcher wackelt und zeigt die Zahl der offenen Updates. Die Update-Erinnerung (Einstellungen › Überwachung und Meldungen › Updates) gilt standardmässig für jede Art und öffnet bei einem Tipp diese App.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/updates.png" alt="Fenster Updates mit Chips nach Art und Integration und einer Auswahl" width="480"></p>

Ist für ein Gerät eine neue Version verfügbar, ist seine Kachel "Software" im Pop-up in der Hauptfarbe umrandet; ein Tipp öffnet das Update-Fenster dieses Geräts, und ein laufendes Update zeigt seinen Fortschritt auch in der Kachel.

## HealthCheck-Dienste

Ein externer Dienst wie [Healthchecks.io](https://healthchecks.io), [Cronitor](https://cronitor.io), [Better Stack](https://betterstack.com) oder Uptime Kuma erwartet regelmässig ein Lebenszeichen von Home Assistant. Fällt Home Assistant, das Netz oder der Strom aus, bleibt das Lebenszeichen aus, und der Dienst alarmiert dich; das kann das Panel selbst nicht melden.

- **Wo:** Einstellungen › Überwachung und Meldungen, das Kapitel "HealthCheck-Dienste" oberhalb der "Systemmeldungen": "Dienst hinzufügen" und "Dienste anzeigen". Bis zu fünf Dienste, nur für Administratoren.
- **Ein Dienst:** ein Name, die Ping-URL und ein Abstand (1 Minute bis 24 Stunden). Bekannte Dienste (Healthchecks.io, Better Stack, Cronitor, Uptime Kuma) erkennt das Panel an der URL. Freiwillig ein Link zum Dashboard des Dienstes (bei einem erkannten Dienst wird die Startseite eingetragen, sonst bleibt das Feld leer); er steht als Link in den Angaben des Protokolls.
- **Fehler:** ein URL-Zusatz je Dienst (zum Beispiel "/fail" oder "?state=fail"; für bekannte Dienste vorgeschlagen und deine Sache) und Kästchen für die Fälle, die ihn auslösen: Gerät ausgefallen, Backup fehlgeschlagen, hohe Auslastung (CPU, Arbeitsspeicher, Festplatte) und Systemstillstand. Solange ein angekreuzter Fall zutrifft, ruft das Panel die URL mit dem Zusatz auf statt des einfachen Lebenszeichens; das Ende folgt als Lebenszeichen. Ein Kästchen ist ausgegraut, wenn die Meldung dafür aus ist oder keinen Grenzwert hat.
- **Liste:** "Dienste anzeigen" öffnet die Liste mit Suche und Sortierung: eine Zeile je Dienst mit Name, URL, erkanntem Anbieter, angekreuzten Fällen, letztem Lebenszeichen und Zustand, dazu runde Knöpfe für das Protokoll, "Fehler senden", "OK senden", Bearbeiten und Entfernen (mit Rückfrage). Ein Aufklapptext erklärt, was die Dienste sind, mit Beispielen.
- **Test und Protokoll:** "Fehler senden" und "OK senden" testen den Dienst. Das Protokoll öffnet in einem Fenster wie das Gerätefenster (ein Dropdown zum Wechseln des Dienstes, nur bei mehr als einem Dienst): Reiter Verlauf, Antwortzeit und Dienst, sieben Zeiträume von 3 Stunden bis 1 Jahr mit je einer Grafik (Herzschlag, Zeitleiste, Raster), Kennzahlen, Antwortzeiten und die Liste der Ereignisse und aller Aufrufe. Die URL steht Administratoren ganz im Panel und in der Sicherungsdatei (privat halten); im Protokoll steht sie nie.
- **In der Übersicht (Administratoren):** die Einstellungen zeigen die Dienste als Ampel (grüner Punkt mit "Alles in Ordnung", roter Punkt und die Meldung, wenn etwas gescheitert ist). Ist ein Dienst gescheitert, steht unter dem Ausfall-Puls eine rote Zeile (Name und Grund, bei mehreren die Zahl), und die Kachel öffnet das Fenster "Unterbrüche in 24 Std.", in dem ein Abschnitt "Dienste" unter den Geräten die Dienste nennt, die jetzt oder in den letzten 24 Stunden gescheitert sind (ein Tipp öffnet das Protokoll). Läuft alles, kommt nichts dazu.
- **Herz in der Übersicht (Administratoren):** mit mindestens einem Dienst sitzt oben links in der Kachel "Verfügbarkeit" (auf dem Handy oben rechts) ein Herz mit Puls: grün, wenn alle in Ordnung sind, rot und pulsierend, wenn einer ausgefallen ist. Ein Tipp öffnet das Protokoll des Dienstes (bei einem einzigen oder genau einem ausgefallenen), sonst die Liste der Dienste.
- **Sicherung:** die Dienste gehören zur Sicherung (Teil "Meldungen und Überwachung") mit URL, Fehler-Zusatz, angekreuzten Fällen und Abstand, nie mit Zustand oder Protokoll.

## App-Launcher und Protokoll

Ein Knopf in der Kopfzeile öffnet einen Launcher mit nützlichen Seiten, in den Symbolen und Farben der Einstellungen von Home Assistant. Administratoren finden dort auch einen Ein/Aus-Knopf, der Home Assistant neu startet, immer nach einer Rückfrage.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/launcher.png" alt="App-Launcher mit Favoriten, Device Panel und Seiten von Home Assistant" width="360"></p>

<details>
<summary><b>Was der Launcher bietet</b></summary>

- **Seiten:** Routinen, Magic Push und das Protokoll dieser Integration, Seiten von Home Assistant (Automationen, Szenen, Skripte, Helfer, Geräte, Entitäten, Integrationen, Werkzeuge, der Marketplace mit seinem violetten Laden-Symbol und mehr; "Apps" und "Dashboards" gibt es auch, sie sind aber ausgeblendet, bis du sie im Bearbeiten-Modus einschaltest; die Verwaltungsseiten nur für Administratoren)
- **Eigene Links und Aktionen:** eine Seite in Home Assistant, ein externer Link, der in einem neuen Browser-Tab öffnet (auf Wunsch mit seinem Favicon als Symbol), oder eine **Aktion**, die einen Dienst von Home Assistant oder einen Befehl der Oberfläche aufruft (Daten als JSON, auf Wunsch mit Rückfrage); auf Wunsch auch als Knopf im Kopf der Einstellungen; beim Ausführen zeigt das Symbol drehende Pfeile, danach einen grünen Haken (oder ein rotes Kreuz), und das Ergebnis steht im Log
- **Farbe und Bild eigener Apps:** jede eigene App kann eine der neun Akzentfarben des Panels (oder "Standard", deine Akzentfarbe) und eines von 50 Bildern bekommen (darunter Einhorn, Schloss, Krone, Zauberhut, Kristallkugel, Gespenst, Eule, Teleskop, Blume und Leuchtturm); eine App mit Favicon hat keine Farbe. Die Wahl gehört zu den persönlichen Daten des Launchers (Sicherungsteil "Persönliche Einstellungen der Benutzer").
- **Ansicht und Einstellungen:** zwei Apps in der Gruppe "Device Panel" öffnen die Ansichtseinstellungen (Sortierung, Spalten, Filter-Chips) und die zentralen Einstellungen, so findet man alles an einem Ort; beide lassen sich ausblenden, weil auch die Knöpfe in der Kopfzeile dorthin führen
- **Favoriten:** ein Herz markiert bis zu fünf Apps, die eigene Knöpfe in der Kopfzeile bekommen (am Handy die ersten zwei); standardmässig sind es die Routinen und die Einstellungen. Das Zahnrad steht nicht mehr fest dort, sondern nur noch, wenn die App "Einstellungen" angeheftet ist; sie lässt sich nicht ausblenden. Steht ein Neustart aus, zeigt der Launcher-Knopf den roten Punkt, solange die Einstellungen nicht angeheftet sind. Alle 10 Sekunden fährt ein solcher Punkt als Komet einmal um seinen Knopf: der Punkt selbst ist der Kopf und bleibt sichtbar, der Schweif zieht hinter ihm her, er startet mit Anlauf, bremst vor dem Ziel, blitzt beim Ankommen hell auf und ein Ring breitet sich aus (rot, orange oder blau wie der Punkt; abschaltbar mit den Animationen).
- **Bearbeiten-Modus:** per Ziehen sortieren, Apps mit dem Auge ausblenden (Protokoll und Status bleiben sichtbar, mit Schloss), Raster oder Liste; alles wird pro Benutzer gespeichert
- **Status:** eine App für Administratoren, die zeigt, ob die Teile der Integration laufen (Routinen, Ausfall-Überwachung, Batterie, Laden, Empfangsverlauf, Magic Push, Neue Geräte, Updates: "läuft", "verspätet" oder "steht"). Steht ein Teil, kommt ein Push (an das Standard-Ziel oder an ein Ziel, das du in der App wählst) und eine Entwarnung, wenn er wieder läuft; ein verspäteter oder stehender Teil hat einen Knopf, mit dem sich genau dieser Teil von Hand neu starten lässt. Ein roter Punkt am Launcher-Knopf, oder am Status-Knopf, wenn du ihn angeheftet hast, zeigt eine Störung; ein oranger Punkt zeigt, dass der Debug-Modus läuft. Unter den Teilen zeigt der Abschnitt "Letztes Backup", wann das letzte erfolgreiche automatische Backup fertig wurde (wie auf der Backup-Seite von Home Assistant; Backups vor App-Updates zählen nicht) und wie lange es gedauert hat; ein Tipp öffnet die Backup-Seite von Home Assistant. Grenze: Steht Home Assistant selbst, kann das niemand melden
- **Fehlgeschlagene Routinen:** Schlägt eine Routine endgültig fehl (nach den Wiederholungen), fliegt die Sternschnuppe am Knopf der Routinen (in der Kopfzeile, sonst am Launcher-Knopf), das Symbol der App "Routinen" wackelt im Launcher und trägt den Chip "Fehler". Im Fenster der Routinen kreist sie um den Knopf "Protokoll", im Popup des betroffenen Geräts um dessen Protokoll-Knopf. Das Protokoll öffnet dann auf "Routinen" mit dem Filter "Fehlgeschlagen". Sie bleibt 24 Stunden oder bis du das Routinen-Protokoll einmal öffnest (am Gerät oder in der Übersicht)
- **Updates:** eine App für Administratoren (mit einem Knopf "Nach Updates suchen" im Kopf, der Home Assistant wie in dessen Einstellungen neu suchen lässt; der Marketplace wird dadurch nicht gefragt, und einem Knopf "Home Assistant neu starten" mit Rückfrage, wie im Launcher; nach dem Update einer Integration erscheint der Hinweis "Neustart nötig", wenn die Version auf der Platte von der geladenen abweicht) mit jedem offenen Update, das Home Assistant kennt (Geräte, Apps, Marketplace, Home Assistant Core, Betriebssystem, Supervisor), in einem Fenster. Chips nach Art und nach Integration wählen vor, Kästchen verfeinern die Auswahl; Updates, die Home Assistant oder den Rechner neu starten, sind nie vorgewählt, laufen zuletzt und allein, eines je Start; während eines App-Updates hält das Panel die Ausfall-Meldungen aller Geräte zurück, ein Knopf startet die Auswahl nach einer Rückfrage (auf Wunsch mit vorherigem Backup). Die Integration arbeitet die Auswahl in einer Warteschlange ab, sie läuft also auch bei geschlossenem Fenster weiter: höchstens drei Updates gleichzeitig und eines je Integration. Das Fenster zeigt wartet, Fortschritt, Neustart, fertig und fehlgeschlagen (mit Knopf zum erneuten Versuch). Solange ein Update offen ist, wackelt das Symbol im Launcher und zeigt die Zahl, und der Launcher-Knopf zeigt einen Punkt (Sternschnuppe) in der Hauptfarbe. Braucht eine Integration nach einem Update einen Neustart (ihre Dateien auf der Platte sind neuer als der laufende Code, egal woher das Update kam), ist der Punkt rot mit dem Tooltip "Neustart nötig: Name" und die Kachel zeigt oben links den Text "Neustart" (die Zahl der offenen Updates bleibt oben rechts); bei Device Panel selbst sitzt der rote Punkt an den Einstellungen. Solange der Launcher offen ist oder ein Update läuft, ziehen die Zahl der offenen Updates und der Neustart-Hinweis alle 3 Sekunden nach (sonst alle 10 Sekunden). Ein Schalter in der Fusszeile, "Danach Home Assistant neu starten" (standardmässig aus, nur für einen Start), startet Home Assistant von selbst neu, sobald alle gewählten Updates durch sind (nicht, wenn eines fehlschlägt). Er erscheint nur, wenn eine Integration aus dem Marketplace ausgewählt ist, denn Firmware, Apps und Dashboard-Karten brauchen keinen Neustart von Home Assistant, und nicht bei einem Update, das ohnehin neu startet. Die Meldung über neue Updates (standardmässig für jede Art) öffnet dieses Fenster
- **Protokoll:** ein Fenster mit allem, egal wie du es öffnest: aus dem Launcher (App "Protokoll") über alle Geräte, aus dem Geräte-Popup für dieses Gerät, aus den Übersichten von Magic Push und Routinen und aus Einstellungen › Speicher auf dem Reiter "System". Vier Reiter: "Alles" (alles, was ein Gerät betrifft), "Magic Push", "Routinen" und **"System"** (Einträge ohne Gerät: Start, Fehler, KI, Push-Ziele, Status-App, Launcher; mit Chips für Stufe und Art, Suche, Kopieren und Leeren). Der **Debug-Modus** wird im Reiter "System" eingeschaltet (48 Stunden, auch über Neustarts; Debug-Einträge von Geräten erscheinen dort auch); solange er an ist, wackelt das Symbol der App "Protokoll" im Launcher wie das der App "Updates"

</details>

## Einstellungen im Panel

Das Zahnrad (die angeheftete App "Einstellungen", oder der Launcher) öffnet alle Einstellungen auf Deutsch oder Englisch, in Abschnitten. Die Versionsleiste oben zeigt die installierte und die neueste Version und aktualisiert über den Marketplace.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/settings-general.png" alt="Einstellungen, Reiter Allgemein: Ziel der Meldungen und Ruhezeit" width="640"></p>

<details>
<summary><b>Alle Einstellungen, Einrichtungsassistent, Sichern und Wiederherstellen</b></summary>

- **Geräte im Panel:** Integrationen, Gerätetypen und einzelne Geräte ausblenden (ein Gerät erst nach Rückfrage; unter jeder Integration steht, wie viele ihrer Geräte nicht sichtbar sind und warum), Typ und Verbindungsart pro Integration festlegen, Geräte mit eigenen Einstellungen sehen und zurücksetzen
- **Überwachung und Meldungen:** die Reiter Allgemein (Ziel der Meldungen, Ruhezeit), Ausfall, Batterie, Laden, Neu, Updates, Empfang, Integrationen und Labels; jeder Reiter einer Meldung beginnt mit einer kleinen Übersicht (Zeitstrahl und Pillen zum schnellen Umschalten)
- **Abweichungen:** jeder Reiter von "Überwachung und Meldungen" (bei "Neue Geräte" ohne Geräte) endet mit den Integrationen und Geräten, die vom Standard abweichen, mit Zurücksetzen (auch unter "Geräte im Panel" › "Geräte-Einstellungen")
- **Ansicht:** liegt nicht mehr in den Einstellungen, sondern im Dialog "Ansicht" über der Liste (Spalten und Sortierung pro Benutzer, Filter-Chips für alle); beide Reiter haben ein eigenes "Speichern"
- **Routinen und KI-Einschätzung:** Pause, Nachhol-Fenster, Empfänger; KI-Aufgabe und Prompt
- **Status-App:** ob die Teile der Integration laufen, mit Push-Meldung und Neustart-Knopf (auch eine Meldung, wenn ein Backup von Home Assistant fehlschlägt oder über eine längste Dauer hinaus hängt (standardmässig aus deinen letzten Backups berechnet), und eine, wenn es wieder klappt, sofort oder einmal täglich zu einer wählbaren Uhrzeit, und wenn CPU, Arbeitsspeicher oder Festplatte eine frei wählbare Grenze erreichen, Standard 99 %, je für eine frei wählbare Mindestdauer, Standard 3 Minuten); darunter kleine Grafiken zu CPU, Arbeitsspeicher und Festplatte von Home Assistant und dem Netzwerkverkehr rein und raus (eine Grafik mit zwei Linien, dazu die Summe je Zeitraum; je mit eigenem Zeitraum: 24 Stunden, 7 Tage, 30 Tage, 3, 6 oder 12 Monate), aus den Sensoren von "System Monitor" oder eigenen (CPU, Arbeitsspeicher und Festplatte aus einer durchsuchbaren Liste von Sensor-Entitäten gewählt, die Netzwerk-Schnittstelle aus einer kurzen Liste; ausgeschaltete Sensoren lassen sich mit einem Knopf einschalten). Drei Reiter: "Dienste" (die Teile), "System" (die Grafiken; die aktuellen Werte frischen sich alle 3 Sekunden auf, in jedem Zeitraum, Grafiken mit 24 Stunden alle 30 Sekunden, längere Zeiträume alle 5 Minuten; Durchschnitt und Spitze stimmen in jedem Zeitraum: der Durchschnitt ist nach Dauer gewichtet, die Spitze von CPU, Arbeitsspeicher und Festplatte ist der höchste Wert, den der Sensor hatte, die Spitze des Netzwerks die höchste Rate im Mittel über eine Minute, die das Panel selbst je Stunde für 12 Monate aufzeichnet und mit "seit …" kennzeichnet, solange die Aufzeichnung kürzer ist als der Zeitraum) und "Einstellungen" (Meldungen, Grenzen, Quellen; sie gelten erst nach "Speichern").
- **Panel:** drei Unterreiter. "Allgemein": das Panel als deine Startseite in Home Assistant, die Sprache des Panels ("Automatisch" folgt Home Assistant, oder Englisch / Deutsch; die Namen der Sprachen stehen in der gewählten Sprache), die Akzentfarbe und die Animationen (alles gilt nur für dich), das Kapitel "Sichern und wiederherstellen" (siehe unten), das Kapitel "Einrichtungsassistent" (erneut starten, siehe unten) und ganz am Schluss "Mehr erfahren". "Updates" (die Versionszeile mit Suchen und Installieren steht ganz oben in den Einstellungen): Prüfung bei jedem Öffnen der Einstellungen (höchstens einmal pro Minute), tägliche Prüfung zu einer festen Zeit (bei einer Neuinstallation aus, bei bestehenden Installationen an), optionaler Push, Vorabversionen und automatische Installation über den Marketplace (den Neustart von Home Assistant machst du selbst). **"Speicher"**: alles, was die Integration selbst speichert, mit einem Balken für das Ganze und der belegten Grösse in jeder Zeile. Kapitel "Geräteverläufe": Aufbewahrung in Tagen (7 bis 365, Standard 1 Jahr) und Grenze in MB für die Verfügbarkeit und für den Empfang (Standard 365 Tage, 20 MB und 50 MB; der Empfang wird nach 31 Tagen als Tageswerte aufbewahrt); der Batterie-Verlauf hat keinen eigenen Speicher, er kommt aus dem Rekorder. Kapitel "Gesendete Meldungen": Aufbewahrung in Tagen und Grenze in MB für die Meldungen im Protokoll eines Geräts (Standard 365 Tage, 10 MB); eigener Speicher, damit häufige Einträge des Panel-Logs die Meldungen nicht verdrängen. Kapitel "Protokolle und Log": wie viel die Protokolle behalten, als Grösse in MB und als Zahl der Einträge, einmal für Meldungen und Routinen (Standard 30 MB, 5000 Einträge je Meldung oder Routine) und einmal für das Panel-Protokoll (Standard 10 MB, 4000 Einträge). Ist eine Grenze erreicht, fallen die ältesten Einträge über alle Geräte weg; eine tiefere Grenze kürzt sofort und fragt vorher. Kapitel "Weitere Daten": die Grösse der Zustände und Einstellungen (ohne Grenze, sie wachsen kaum)
- **Speichern:** Änderungen im Pop-up und in den Einstellungen gelten erst mit "Speichern"; beim Schliessen mit ungespeicherten Änderungen fragt das Panel "Änderungen verwerfen?"

### Einrichtungsassistent

Nach einer frischen Installation öffnet sich einmal ein Fenster in der Mitte des Panels (so gross wie die Einstellungen; auf dem Handy als Vollbild) und führt durch die Grundeinstellungen. Angewendet wird erst im letzten Schritt mit "Fertigstellen"; schliesst du zwischendurch, bleiben Schritt und Auswahl erhalten, und der nächste Start macht dort weiter. Nach "Fertigstellen" öffnet die Lernseite "Mehr erfahren" (siehe unten).

- **Schritte:** (oben ein Balken je Schritt, jeder ein Knopf zum direkten Springen; vorwärts nur bei gültiger Seite) Willkommen, Integrationen (abwählen, was du nicht brauchst), Gerätetypen, Geräte (nach Integration gruppiert, aufklappbar, ein Schalter je Gruppe oder Gerät), Meldungen (mit einem Info-Zeichen hinter jeder Option, das sie in einfachen Worten erklärt, und einem zweiten Ring-Schalter "Online-Status beobachten" je Integration und Gerät), Labels (nur wenn ein Gerät ein Label aus Home Assistant trägt: ein Label wählen und Überwachung, Zeiten, Batterie-Schwelle und Meldungen für alle seine Geräte einstellen), Backup, Ruhezeit und System (erst mit gewähltem Push-Ziel; die Meldung bei Backup-Fehler, die Ruhezeit und die Meldung bei hoher Auslastung von CPU, RAM und Festplatte mit aktuellem Wert, Grenze und Mindestdauer) und eine Zusammenfassung.
- **Meldungen:** das Push-Ziel wählen (Notify-Gruppe oder -Dienst), ein Schalter je Art (ausgefallene Geräte mit Rückkehr, niedrige Batterie, neue Geräte, voll geladen, Updates) und je Zeile die jetzigen Werte, mit den Standardwerten vorausgefüllt und gleich anpassbar: "Melden nach" (Minuten), "Batterie schwach unter" (%), "Neue Geräte sammeln" (Minuten), "Voll ab" (%), Uhrzeit der Update-Meldung. Ein Pfeil an einer Zeile öffnet die Integrationen dieser Art: bei ausgefallenen Geräten, niedriger Batterie und neuen Geräten schaltest du einzelne aus, bei "Voll geladen" (standardmässig aus, Best Practice) einzelne ein. Ausgefallene Geräte, niedrige Batterie und "Voll geladen" lassen sich noch einmal bis zu den einzelnen Geräten aufklappen, je ein Schalter; bei "Updates" listet der Pfeil die Integrationen mit Updates und darunter die einzelnen Updates. In den Einstellungen steht dieselbe Wahl pro Integration als Liste über den einzelnen Einträgen (Reiter Updates) und als Reiter "Updates" im Detail jeder Integration. Ein Knopf sendet eine Testmeldung. Falsche Werte (ausserhalb des Bereichs, "Melden nach" kürzer als das eingestellte "Ausgefallen nach", das der Assistent nicht anbietet) sperren "Weiter" mit einem Hinweis.
- **Überspringen:** "Jetzt nicht" schliesst das Fenster und merkt sich deinen Stand ("Entwurf verwerfen" auf der Willkommensseite beginnt neu); "Nicht mehr zeigen" beendet es für immer. Ab Schritt 1 fragt das Kreuz, welches von beiden du willst. Solange der Assistent nie beendet wurde, zeigt der Launcher zuoberst in der Gruppe "Device Panel" die Kachel "Einrichtung" und am Launcher-Knopf einen orangen Punkt (nicht einstellbar, weg nach "Fertigstellen" oder "Nicht mehr zeigen").
- **Später wieder:** Einstellungen › Panel › Allgemein › "Einrichtungsassistent" startet ihn neu. Die Felder zeigen den jetzigen Stand, nichts wird zurückgesetzt. Wird er nicht beendet, kommen Kachel und Punkt zurück. Nur für Administratoren; der Zustand gilt für die ganze Installation, bestehende Installationen gelten als abgeschlossen (kein Fenster, keine Kachel).

### Mehr erfahren

Eine Lernseite mit kurzen Artikeln zu ausgefallenen Geräten (mit Pausen), Batterie-Warnungen, System (Auslastung und Dienste), Backup, Ansicht und Liste, Magic Push, Routinen, Dashboard-Karten und dem App-Launcher, je etwa zwei Minuten. Die wichtigsten Themen (Ausfälle, Batterie, System, Backup, Ansicht) stehen vorn.

- **Aufbau:** neun Kacheln mit einer kleinen Skizze der Funktion (ein ausgefallenes und ein pausiertes Gerät, eine Batterie mit Schwelle, die Auslastung mit Diensten, eine Sicherung mit Vorschau, Suche und Filter-Chips, eine Meldung mit Push-Aktionen, eine Routine, der Ring der Verfügbarkeit, der Launcher). Ein Tipp öffnet den Artikel: "Wozu?", die Schritte als Zeitleiste, ein Hinweis "Gut zu wissen" und die Skizze grösser mit erfundenen Beispieldaten (am Desktop rechts neben dem Text, am Handy oben). Oben wechselt eine Reiterleiste das Thema (am Handy in drei Zeilen zu drei, sie scrollt dort mit dem Text weg), unten führen "Zurück" und "Weiter" durch die Themen, am Ende steht "Fertig". Das Kreuz, Esc oder ein Tipp neben das Fenster schliessen; am Handy ist das Fenster ein Vollbild.
- **Nach dem Assistenten:** Die Seite öffnet oben mit "Einrichtung abgeschlossen" und einem grünen Haken, darunter die Kacheln. Der Assistent gilt mit "Fertigstellen" als beendet, auch wenn du die Themen nicht ansiehst oder das Fenster gleich schliesst.
- **Später wieder:** Einstellungen › Panel › Allgemein, ganz unten, direkt unter dem Einrichtungsassistenten: "Mehr erfahren" › "Themen ansehen". Die Einstellungen bleiben dabei offen, auch mit ungespeicherten Änderungen.
- **Nichts gespeichert:** Die Lernseite hat keine Einstellung und keinen Zustand; sie gehört deshalb auch nicht zur Sicherung.
- **Im Browser:** dieselbe Seite als [interaktive Tour](https://diegofuego871.github.io/ha-device-panel/docs/tour/), ohne Installation (Deutsch oder Englisch, hell oder dunkel). Sie zeigt nur erfundene Daten. Sie hat einen Artikel mehr als das Panel, eine Vorschau des Einrichtungsassistenten (an dritter Stelle). Die Links `#bat`, `#rt` und so weiter öffnen ein einzelnes Thema.

### Sichern und wiederherstellen

Unter "Panel" › "Allgemein" (unter "Startseite", nur Administratoren) lassen sich alle Einstellungen in eine Datei sichern und später wiederherstellen, zum Beispiel nach einer Neuinstallation oder um sie in ein anderes Home Assistant zu übernehmen.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/backup-restore.png" alt="Vorschau: was sich ändert, was bleibt, was übersprungen wird, mit Hinweisen zu fehlenden Push-Zielen und Geräten" width="480"></p>

- **Was hineinkommt:** du wählst die Teile: Meldungen und Überwachung, Panel und Anzeige, Einstellungen pro Gerät, KI-Einschätzung und, standardmässig aus, Routinen, Magic Push und die persönlichen Einstellungen der Benutzer (Ansicht, App-Launcher, Favoriten, Routinen-Sterne jedes Benutzers; Zuordnung über die Benutzer-ID, unbekannte Benutzer werden übersprungen, die Datei enthält dann Daten aller Benutzer). Die beiden Update-Einstellungen des Panels (Vorabversionen, automatisch installieren) gehören zu "Meldungen und Überwachung". Keine Zugangsdaten und keine Tokens, mit einer Ausnahme: die Ping-URLs der HealthCheck-Dienste gehören zum Teil "Meldungen und Überwachung" (die URL eines solchen Dienstes ist sein Schlüssel; halte die Datei privat). "Kopieren" und "Text einfügen" sind der Weg für die App auf dem Handy, wo das Speichern einer Datei nicht immer geht.
- **Zuerst die Vorschau:** vor "Übernehmen" wird nichts geschrieben. Die Vorschau zählt, was sich ändert, gleich bleibt oder nicht übernommen wird, je Teil, mit Beispielen.
- **Was fehlt, wird genannt:** unbekannte Einstellungen, Werte ausserhalb des Bereichs, Geräte, die es hier nicht gibt, und Routinen oder Meldungen mit fehlender Entität werden mit Grund übersprungen; ein Push-Ziel oder eine Integration, die es nicht mehr gibt, werden mit Hinweis übernommen.
- **Details:** die drei Kacheln der Vorschau (werden geändert, unverändert, nicht übernommen) und die Bereichszeilen öffnen ein Fenster mit der vollen Liste: jede Änderung alt → neu (Geräte mit Namen), die unveränderten Werte und jeder übersprungene Eintrag mit Grund; unbekannte Geräte mit Name, ID und Betroffenem. "Bericht kopieren" legt die Liste in die Zwischenablage. Routinen und Magic-Push-Meldungen zeigen dort, was sie tun (Entität und Aktion bzw. Bedingung und Push-Ziel), nicht nur den Namen aus der Datei.
- **Rückgängig:** der Zustand vorher wird festgehalten (auf Wunsch auch als Datei gesichert); "Rückgängig" holt ihn genau zurück.

</details>

## KI-Einschätzung (optional)

Standardmässig aus. Auf Knopfdruck fragt das Panel eine KI-Aufgabe von Home Assistant nach einer Vermutung zur Ursache, auf Grundlage von Fakten zum Gerät, seinem Bereich, Hub und ähnlichen Geräten. Die Funktion lässt sich erst einschalten, wenn in Home Assistant unter "KI-Vorschläge" eine KI-Aufgabe gewählt ist (der Link dorthin steht in den Einstellungen). Es werden keine Schlüssel, Zugangsdaten oder IDs gesendet. KI-Aufgaben gibt es erst in neueren Versionen von Home Assistant (siehe "Gut zu wissen").

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/ai.png" alt="Geräte-Pop-up mit der KI-Einschätzung" width="480"></p>

<details>
<summary><b>Mehr zur KI-Einschätzung</b></summary>

- **Profi-Modus:** der Prompt ist anpassbar, mit Gruppen von Fakten wie `{facts_area}` und `{facts_hub}`, und eine Vorschau zeigt den genauen Text
- **Wenn es scheitert:** das Pop-up zeigt die Meldung der KI-Aufgabe, und das Protokoll hält den Grund fest, so lassen sich Kontingent, Schlüssel oder Modell als Ursache finden; eine leere Antwort bekommt einen zweiten Versuch, und eine vorübergehende Überlastung des Anbieters (zum Beispiel "503, high demand") wird zweimal wiederholt, bevor ein Fehler erscheint
- **Entfernen:** ein Knopf neben "Neu erstellen" nimmt die Einschätzung weg (Popup und Speicher), eine neue ist einen Tipp entfernt
- **Rückfragen:** unter der Einschätzung lässt sich die KI weiter fragen, mit vorgeschlagenen Fragen als Pillen (die KI schlägt sie selbst vor, passend zum Gerät und zu ihrer letzten Antwort) und einem Textfeld für eigene; die Antworten erscheinen als Gespräch, höchstens drei je Einschätzung
- **Gedächtnis:** die letzte Einschätzung jedes Geräts bleibt gespeichert und erscheint beim Öffnen wieder; die nächste bekommt sie mit, so sagt die KI, was sich geändert hat. Lange Fakten werden auf eine feste Grösse gekürzt.
- **Fakten:** neben dem Gerät selbst sieht die KI die letzten Ausfälle mit Tageszeit, den Empfang der letzten 24 Stunden und 7 Tage und bei Bluetooth die Empfänger, die das Gerät gehört haben (ohne Adressen); sie weiss auch, ob ein Gerät geladen wird (Staubsauger-Roboter, Handy) oder mit Batterien läuft, und spricht dann über Ladegewohnheiten statt über Batterie-Laufzeit
- **Ohne KI:** das Panel nennt die vermutete gemeinsame Ursache von Sammelausfällen und rechnet die Batterie-Prognose selbst

</details>

## Entitäten für Automationen

Die Integration legt ein eigenes Dienst-Gerät **"Device Panel"** mit Entitäten an, damit du die Zahlen in Automationen und Dashboards nutzen kannst. Sie werden alle 30 Sekunden aus derselben Liste wie im Panel berechnet und nur bei einer Änderung in den Verlauf geschrieben.

<details>
<summary><b>Die Entitäten im Detail</b></summary>

- **Sensoren (Zähler):** Geräte aktiv, ausgeblendet, ausgefallen, mit Warnung, mit Batterie, mit schwacher Batterie, am Laden, mit schwachem Empfang, neu (letzte 3 Tage) und mit Update. Jeder Sensor trägt die Namen der Geräte im Attribut `names` (höchstens 20, `more` zählt den Rest). Eine Warnung zählt wie im Panel (instabil, Batterie niedrig, schwacher Empfang oder keine Daten; ein Ausfall zählt als Ausfall, nicht als Warnung). Deaktivierte und nicht überwachte Geräte zählen nicht.
- **Verfügbarkeit:** der Sensor **"Verfügbarkeit"** (Prozent der Geräte, die gerade online sind) mit den Zahlen der Dashboard-Karten als Attribute (Durchschnitt 24 Std., stabil, instabil, ausgefallen, ohne Daten, ohne Online-Status, pausiert, Warnungen, Unterbrüche, Puls der letzten 24 Std., der längste Ausfall und bis zu vier ausgefallene Geräte). Puls und Liste kommen nicht in den Verlauf.
- **Binäre Sensoren:** **Ausfall** (an, wenn mindestens ein Gerät ausgefallen ist) und **Problem** (an bei einem Fehler im Log oder wenn ein Teil der Integration nicht läuft, siehe Status-App).
- **Schalter:** **Routinen pausiert** (immer; dasselbe wie "Alle Routinen pausieren" im Panel, Attribut `paused_until`) und, wenn du im Assistenten einer Routine "Als Schalter und Knopf in Home Assistant" anhakst, je Routine ein Schalter, der sie ein- und ausschaltet (Attribute `next_run`, `last_run`, `last_result`, `failed`), und ein Knopf, der sie jetzt ausführt (auch bei Pause oder ausgeschalteter Routine); beide verschwinden mit der Routine oder wenn die Option ausgeschaltet wird. Schalter und Knöpfe folgen den Rechten von Home Assistant: Auch Benutzer ohne Administratorrechte können sie bedienen, das Panel dagegen ist Administratoren vorbehalten. Wer das nicht will, blendet die Entität aus oder deaktiviert sie
- **Fehlerzähler:** der Sensor **"Fehler (24 Stunden)"** zählt die Einträge der Stufe "error" im Panel-Log der letzten 24 Stunden, mit `last`, `last_category` und `last_at` als Attributen (nur das Gebiet und die Zeit; Titel und Text stehen im Panel, weil Attribute für alle Benutzer sichtbar sind). Als Fehler zählt (Einträge der Stufe "error", Warnungen zählen nicht): eine Routine, die endgültig fehlgeschlagen ist (nach den Wiederholungen, auch beim Zurückschalten und beim Ausführen von Hand), ein Push, der nicht zugestellt werden konnte (Versand fehlgeschlagen, Ziel fehlt oder ungültig), eine fehlgeschlagene oder nicht unterstützte Lade-Live-Meldung und ein fehlgeschlagener Neustart eines von der Status-App überwachten Teils. Der Knopf **"Fehler quittieren"** setzt den Zähler auf null: Er merkt sich den Zeitpunkt des Drückens (auch über Neustarts), danach zählen nur neuere Fehler. Das Log bleibt unberührt, es wird nichts behoben oder neu gestartet, und keine Meldung wird gesendet oder zurückgenommen. **"Problem"** (binärer Sensor) ist an, solange der Zähler über null liegt oder ein Teil der Status-App ein Problem hat; Quittieren kann ihn also ausschalten.
- Entitäten, die du nicht brauchst, deaktivierst du wie gewohnt in Home Assistant. Das eigene Dienst-Gerät erscheint nicht in der Geräteliste des Panels.

</details>

## Dashboard-Karten

Die Integration bringt drei Karten für jedes Dashboard von Home Assistant mit. Sie erscheinen im Dialog "Karte hinzufügen" (Suche "Device Panel") mit Vorschau, einrichten musst du nichts:

- **Device Panel: Verfügbarkeit:** der Ring mit dem Anteil der Geräte, die gerade online sind, der Durchschnitt der letzten 24 Stunden und die Zeilen stabil, instabil, ausgefallen und ohne Online-Status.
- **Device Panel: Gerade ausgefallen:** wie viele Geräte ausgefallen sind, der längste Ausfall, bis zu vier Geräte mit ihrer Dauer, die pausierten Geräte und die Warnungen.
- **Device Panel: Übersicht:** beides zusammen mit dem Ausfall-Puls der letzten 24 Stunden.

Die Karten sehen aus wie die Kacheln des Panels, folgen dem hellen oder dunklen Design von Home Assistant (und wechseln mit) und lesen nur den Sensor **"Verfügbarkeit"** (Zustand: Prozent jetzt online; Attribute mit den Zahlen, dem Puls und den ausgefallenen Geräten). Sie brauchen keine Administratorrechte, wer das Dashboard sieht, sieht also die Zahlen. Der Ausfall-Puls hat den Messpunkt des Panels (er folgt deiner Einstellung "Animationen" und "Bewegung reduzieren" deines Systems). Nur Administratoren erhalten den Pfeil, ein Tipp auf eine Kachel öffnet das Panel, und nur sie sehen den Knopf "Pausieren" an jedem ausgefallenen Gerät: er öffnet das Fenster des Panels und pausiert über den Dienst `device_panel.pause_monitoring` (ein Administrator-Dienst; Felder `device_id`, `mode` = `online` oder `date`, `until`), den du auch in Automationen nutzen kannst. Im Editor kannst du den Sensor wählen; ohne Wahl findet ihn die Karte selbst.

<details>
<summary><b>Die Karte fehlt unter "Karte hinzufügen"</b></summary>

Der Dialog kennt nur Module, die mit der Seite geladen wurden. 1. Home Assistant neu starten (ein Neuladen der Integration reicht nicht). 2. `/device_panel/panel/card.js` im Browser öffnen: es muss Quelltext erscheinen. 3. Browser hart neu laden (Strg+Shift+R); in der App: Einstellungen › Fehlerbehebung › "Frontend-Cache zurücksetzen", dann die App ganz schliessen. 4. Die Karte als YAML einfügen (`type: custom:device-panel-card`): "Das Custom-Element existiert nicht" heisst, das Modul wurde nicht geladen. 5. Notfalls unter Einstellungen › Dashboards › Ressourcen `/device_panel/panel/card.js` als JavaScript-Modul eintragen.

</details>

## Auf dem Handy

Dasselbe Panel als Karten, mit denselben Pop-ups, Fenstern und Assistenten im Vollbild.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/overview-mobile.png" alt="Handy: Karten" width="250"> <img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/popup-mobile.png" alt="Handy: Pop-up" width="250"> <img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/de/battery-mobile.png" alt="Handy: Batterie-Verlauf" width="250"></p>

## Gut zu wissen

<details>
<summary><b>Gut zu wissen</b></summary>

- **So wird "ausgefallen" erkannt:** ein Gerät ist online, solange mindestens eine seiner Entitäten, die als Lebenszeichen zählen, verfügbar ist; ausgefallen ist es, wenn alle länger als "Ausgefallen nach" `unavailable` sind (nicht `unknown`). Ein Verbindungssensor (`binary_sensor`, Geräteklasse `connectivity`) zählt allein und hat Vorrang (`off` heisst auch getrennt). Sonst zählen die aktivierten, sichtbaren Entitäten ohne Kategorie (versteckte und Diagnose-Entitäten nur, wenn es nichts anderes gibt). Im Geräte-Popup, Reiter "Entitäten", zeigt die Marke "Lebenszeichen", welche zählen. Ein Tipp auf die Marke schliesst eine Entität aus (zum Beispiel einen selbst angehängten Template-Helfer, der immer verfügbar ist und das Gerät nie ausfallen liesse); ein weiterer Tipp zählt sie wieder mit. Eine Chip-Zeile unter dem Suchfeld ("Lebenszeichen", "Ausgeschlossen", "Übrige", je mit Anzahl; ein Chip ohne Entitäten entfällt) filtert die Liste, sobald mindestens eine Entität nicht als Lebenszeichen zählt; ein Tipp auf einen Chip filtert, ein zweiter zeigt wieder alles. Die Wahl gilt nach "Speichern", gehört zur Sicherung und die letzte Entität lässt sich nicht ausschliessen: Wären alle ausgeschlossen, erscheint sofort ein Hinweis, und "Speichern" öffnet ein Fenster, dass sich so nicht speichern lässt (sonst gäbe es keinen Status). Das Protokoll nennt bei jedem Ausfall und jeder Rückkehr, welche Entitäten als Lebenszeichen zählten und in welchem Zustand sie waren (zum Beispiel `sensor.x=unavailable`): immer in Kurzform (höchstens 3 Entitäten), bei eingeschaltetem Debug-Modus vollständig mit den von dir ausgeschlossenen. Einen Verbindungssensor, den du nicht willst, schaltest du mit "Verbindungssensor zählt" ab (global, pro Integration, pro Label, pro Gerät); dann zählen die übrigen Entitäten, und mindestens eine andere Entität muss übrig bleiben. Alternative: ein Template-`binary_sensor` mit Geräteklasse `connectivity` am Gerät sagt direkt, ob das Gerät online ist.
- Ein Gerät gilt nach 2 Minuten ohne Lebenszeichen als ausgefallen (einstellbar, pro Integration, pro Label und pro Gerät).
- Ein Empfang gilt als schwach unter -80 dBm oder LQI 61. Die Warnschwelle lässt sich pro Verbindungsart, allgemein, pro Integration, pro Label und pro Gerät einstellen oder abschalten.
- Ein Ausfall dauert, bis Home Assistant das Gerät wieder online sieht, auch über Neustarts. "Mindestens" (≥) heisst: Der Beginn ist nicht bekannt.
- Das Verfügbarkeitsprotokoll umfasst standardmässig 12 Monate (einstellbar, 7 bis 365 Tage) in einer eigenen Datei, nicht im Recorder. Was vor dem Update schon gelöscht war (älter als 31 Tage), lässt sich nicht nachfüllen; der Recorder behält standardmässig nur zehn Tage. Zeit, in der Home Assistant nicht lief, zählt als "keine Daten".
- Ausgeblendete Geräte, Integrationen und Gerätetypen werden weder gezeigt noch überwacht. Jeder Filter-Chip (Bereich, Integration, Label und die übrigen) lässt sich im Dialog "Ansicht" ausblenden und umordnen.
- Batterie-Warnung von 1 bis 50 % (Standard 15 %), pro Integration, pro Label und pro Gerät. Ein unglaubwürdig schneller Abfall (zum Beispiel 76 % auf 2 % in wenigen Minuten, ein Messfehler mancher Sensoren) wird gehalten, bis eine spätere Meldung ihn bestätigt; schnell leere Akkus wie ein Staubsauger gelten sofort. Es ist nichts einzustellen.
- Gerätetyp und Verbindungsart werden automatisch erkannt. Du kannst beides pro Integration oder pro Label korrigieren; ein von Hand am Gerät gesetzter Wert geht vor. Der Typ gilt nur im Panel, nicht in Home Assistant.
- Uhrzeiten und Tage folgen deinem Profil in Home Assistant: Zeitformat (12 oder 24 Stunden) und Zeitzone (die des Browsers oder die von Home Assistant). Routinen und Zeitfenster rechnen immer in der Zeitzone von Home Assistant.
- Auf älteren Versionen von Home Assistant (ab 2024.12) fehlen einzelne Funktionen: die KI-Einschätzung braucht KI-Aufgaben (ab 2025.7), und fehlgeschlagene Backups erkennt das Panel dort nur über die Sensoren des Backups.
- Der Empfangsverlauf kommt aus dem Recorder oder, bei ZHA, Bluetooth, Thread und nicht aufgezeichneten Sensoren, vom Panel selbst.
- Bluetooth-Geräte zeigen den Live-Empfang von Bluetooth (bester Empfänger), nicht den Wert ihres eigenen Empfangs-Sensors. Den Weg "Verbunden über" zeichnet das Panel ab dem Update auf; frühere Wege lassen sich nicht nachträglich herstellen.
- Jede Einstellung zeigt, woher sie stammt: Standard, Integration, Label oder Gerät.
- Nichts Sicherheitsrelevantes (Tokens, Schlüssel) wird je im Panel angezeigt. Die einzige Ausnahme sind die Ping-URLs der HealthCheck-Dienste, die nur Administratoren zu sehen bekommen.
- Alle Printscreens in diesem Handbuch zeigen erfundene Daten.

</details>
