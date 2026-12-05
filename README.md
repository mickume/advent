# advent

Ein KI-Agent, der das tägliche Bilderrätsel im
[Berggassen-Adventskalender](https://berggasse.de/123101.html) löst: vier Bilder, ein verbindender Begriff.
Er liefert das Lösungswort und für jedes Bild die Herleitung mit einer geschätzten Wahrscheinlichkeit.

Diese Seite erklärt, wie der Agent aufgebaut ist. Programmierkenntnisse sind dafür nicht nötig.

## Die Kurzfassung

Der Agent arbeitet wie ein kleines Planungsbüro: Ein Projektleiter bekommt den Auftrag, holt die Unterlagen,
lässt vier Fachleute unabhängig voneinander je ein Bild begutachten, führt die Gutachten zusammen und prüft das
Ergebnis gegen. Dabei hält er sich an eine schriftliche Arbeitsanweisung und an ein Erfahrungsheft, das nach
jedem Tag ergänzt wird.

Fast alles davon ist gewöhnlicher Text in Dateien, die jeder lesen und ändern kann. Programmcode im engeren Sinn
ist nur das kleine Werkzeug, das die Bilder herunterlädt.

## Die Bausteine

### Das Sprachmodell

Im Kern arbeitet ein Sprachmodell (hier: Claude). Das ist ein Programm, das Text und Bilder versteht und Text
schreibt. Es bringt breites Allgemeinwissen mit, kennt aber weder dieses Rätsel noch dessen Eigenheiten.
Wichtig für alles Weitere: Das Modell merkt sich von einem Tag zum nächsten nichts. Jede Sitzung beginnt bei null.
Was es über das Rätsel wissen soll, muss in Dateien stehen, die es zu Beginn liest.

### Der Agent

Ein Sprachmodell allein kann nur antworten. Ein „Agent“ ist ein Sprachmodell, das zusätzlich Werkzeuge benutzen
darf: Dateien lesen und schreiben, Programme starten, im Internet suchen. Er entscheidet selbst, welchen Schritt
er als Nächstes macht, sieht sich das Ergebnis an und macht weiter, bis die Aufgabe erledigt ist.

### Der Skill: die Arbeitsanweisung

Ein „Skill“ ist eine Textdatei mit einer Schritt-für-Schritt-Anleitung für eine bestimmte Aufgabe –
vergleichbar mit einer Verfahrensanweisung oder einer Checkliste. Tippt man `/advent 6`, lädt der Agent die
Datei [`.claude/skills/advent/SKILL.md`](.claude/skills/advent/SKILL.md) und arbeitet sie ab.

Darin steht zum Beispiel, dass er mindestens drei verschiedene Lösungswörter prüfen muss, bevor er sich
festlegt, und in welcher Form das Ergebnis aufzuschreiben ist. Wer das Vorgehen ändern will, ändert diesen Text.

### Die Subagenten: unabhängige Gutachter

Ein „Subagent“ ist ein zweiter, eigenständiger Agent, den der Hauptagent für eine Teilaufgabe startet.
Er weiß nur, was man ihm mitgibt, erledigt seine Aufgabe und liefert einen Bericht zurück.

Hier gibt es einen Subagenten-Typ, den Bildanalysten. Seine Rollenbeschreibung steht in
[`.claude/agents/bild-analyst.md`](.claude/agents/bild-analyst.md). Für jedes der vier Bilder wird einer
gestartet, alle vier arbeiten gleichzeitig. Jeder sieht nur sein eigenes Bild.

Der Grund für diese Trennung: Wer alle vier Bilder zugleich sieht, legt sich schnell auf eine Idee fest und
deutet danach jedes Bild in diese Richtung. Die Bildanalysten sollen deshalb gar nicht raten, sondern nur
beschreiben und sammeln: Was ist zu sehen? Wer oder was ist das genau? Welche Wörter hängen daran –
Einzelteile, Tätigkeiten, zusammengesetzte Wörter, Redewendungen, Spitznamen?

### Das Werkzeug: der Abruf

[`tools/fetch_day.py`](tools/fetch_day.py) ist ein herkömmliches kleines Programm. Es lädt die vier Bilder
eines Tages herunter und liest von der Rätselseite die Hinweiszeile (z.B. „nicht leicht“) und die Fotoquellen ab.
Solche festen, immer gleichen Arbeitsschritte erledigt ein Programm zuverlässiger als ein Sprachmodell.
Das Modell kommt dort zum Einsatz, wo Urteilsvermögen gefragt ist.

### Die Wissensbasis: Regelwerk und Erfahrungsheft

Im Ordner `wissen/` liegen zwei Textdateien, die der Agent vor jedem Rätsel liest:

- [`wissen/anleitung.md`](wissen/anleitung.md) fasst die offiziellen Spielregeln zusammen, vor allem die sieben
  Arten, wie der Rätselsteller ein Bild mit dem Lösungswort verknüpft (direkt sichtbar, Teil eines
  zusammengesetzten Wortes, Redewendung, Markenname und so weiter).
- [`wissen/erfahrungen.md`](wissen/erfahrungen.md) ist das Erfahrungsheft. Darin stehen die bestätigten Lösungen
  der bisherigen Tage und die Lehren daraus.

So „lernt“ der Agent: nicht, indem das Sprachmodell verändert wird, sondern indem jemand nach jedem Tag
aufschreibt, was richtig war und wo er danebenlag. Ein Beispiel: Am 4.12. vermutete der Agent beim Trump-Bild
eine aktuelle Schlagzeile. Gemeint war die Redewendung „geistige Armut“. Seitdem steht im Erfahrungsheft:
erst feste Redewendungen durchprobieren, dann recherchieren.

## Der Ablauf an einem Tag

```mermaid
flowchart TD
    A["Aufruf: /advent 6"] --> B["Abruf-Programm lädt 4 Bilder,<br/>Hinweiszeile und Fotoquellen"]
    B --> C1["Bildanalyst<br/>Bild 1"]
    B --> C2["Bildanalyst<br/>Bild 2"]
    B --> C3["Bildanalyst<br/>Bild 3"]
    B --> C4["Bildanalyst<br/>Bild 4"]
    C1 --> D["Hauptagent sucht<br/>gemeinsame Wörter"]
    C2 --> D
    C3 --> D
    C4 --> D
    W[("Wissensbasis:<br/>Regeln und Erfahrungen")] --> D
    D --> E["Prüfung je Bild<br/>und Gegenprüfung"]
    E --> F["Ergebnis:<br/>tage/06/loesung.md"]
    F --> G["Mensch bestätigt<br/>oder korrigiert"]
    G --> W
```

1. **Abrufen.** Das Programm holt Bilder, Hinweiszeile und Fotoquellen.
2. **Vier Gutachten.** Jeder Bildanalyst beschreibt sein Bild und liefert eine lange Wortliste.
3. **Kandidaten suchen.** Der Hauptagent sucht Wörter, die in mehreren Listen vorkommen. Oft führen schon zwei
   Bilder zum Kandidaten.
4. **Prüfen.** Für jeden Kandidaten schreibt er je Bild die Herleitung als Kette auf und zählt die „Ecken“:
   Flugzeug → Flügel ist direkt, Trump → geistige Armut geht um zwei Ecken. Je mehr Ecken, desto unsicherer.
5. **Gegenprüfen.** Er versucht, seinen Favoriten zu widerlegen: Gibt es ein Wort, das mehr Bilder einfacher erklärt?
6. **Aufschreiben.** Das Ergebnis landet in `tage/TT/loesung.md`.
7. **Rückmeldung.** Ein Mensch bestätigt oder korrigiert; das Erfahrungsheft wird ergänzt.

## Was im Ergebnis steht

Jede Lösungsdatei (Beispiel: [`tage/05/loesung.md`](tage/05/loesung.md)) enthält:

- das Lösungswort mit einer geschätzten Wahrscheinlichkeit,
- je Bild: was zu sehen ist, die Herleitung zum Lösungswort und eine Wahrscheinlichkeit für diesen Bezug,
- wie der Agent auf das Wort gekommen ist,
- einen fertigen Text für die Abgabe,
- die verworfenen Kandidaten und die offenen Punkte.

## Was der Agent nicht kann

- **Die Prozentzahlen sind Schätzungen**, keine gemessenen Werte. Sie zeigen, wo der Agent selbst unsicher ist.
- **Er kann sich irren und dabei überzeugend klingen.** Besonders bei Bezügen um zwei Ecken und bei Motiven, die
  er nicht sicher erkennt. Deshalb weist jede Lösung ihre schwächste Stelle aus.
- **Er lernt nur, was aufgeschrieben wird.** Ohne Rückmeldung macht er denselben Fehler wieder.
- **Die Abgabe bleibt Handarbeit.** Der Agent schlägt vor; eingereicht wird von einem Menschen.

## Benutzung

In [Claude Code](https://claude.com/claude-code), im Ordner dieses Projekts:

```
/advent 6
```

Ohne Zahl wird der heutige Tag genommen. Ist das Türchen noch nicht geöffnet, meldet der Agent das und hört auf.

Nur Bilder und Hinweise abrufen, ohne zu lösen:

```
python3 tools/fetch_day.py 6
```

Voraussetzungen: Python 3.9 oder neuer und Netzzugriff auf `berggasse.de`. Für die Vier-Bilder-Übersicht wird
die Bibliothek Pillow verwendet; ohne sie entfällt nur die Übersicht.

## Dateien im Überblick

| Pfad | Inhalt |
|---|---|
| `.claude/skills/advent/SKILL.md` | Arbeitsanweisung für den Hauptagenten (`/advent`) |
| `.claude/agents/bild-analyst.md` | Rollenbeschreibung des Bildanalysten |
| `tools/fetch_day.py` | Abruf-Programm für Bilder, Hinweiszeile und Fotoquellen |
| `wissen/anleitung.md` | Spielregeln und Verknüpfungsarten |
| `wissen/erfahrungen.md` | Erfahrungsheft mit bestätigten Lösungen und Lehren |
| `tage/TT/meta.json` | abgerufene Angaben zum Tag |
| `tage/TT/loesung.md` | Lösung mit Herleitung je Bild |

Die Rätselbilder selbst sind fremde Fotos und werden nicht im Projekt gespeichert.
