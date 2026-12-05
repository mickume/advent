# advent

Werkzeuge und Agent zum Lösen des täglichen Bilderquartetts im
[Berggassen-Adventskalender](https://berggasse.de/123101.html): vier Bilder, ein verbindender Begriff.
Gesucht ist immer das Lösungswort **und** die Herleitung je Bild.

## Benutzung

In Claude Code:

```
/advent 6
```

Ohne Zahl wird der heutige Tag genommen. Das Ergebnis steht danach in `tage/06/loesung.md`.

Nur die Bilder und Hinweise abrufen:

```
python3 tools/fetch_day.py 6
```

Das Skript braucht Python 3.9+ und Netzzugriff auf `berggasse.de`. Für die 2x2-Übersicht wird Pillow verwendet;
ohne Pillow entfällt nur die Übersicht. Exit-Code 2 bedeutet, dass das Türchen noch nicht geöffnet ist.

## Aufbau

| Pfad | Inhalt |
|---|---|
| `tools/fetch_day.py` | lädt Tagesseite und Bilder, schreibt `meta.json` mit Hinweiszeile und Fotoquellen |
| `.claude/skills/advent/SKILL.md` | der Ablauf hinter `/advent`: abrufen, vier blinde Bildanalysen, Kandidaten, Prüfung, Gegenprüfung, Ergebnis |
| `.claude/agents/bild-analyst.md` | Subagent, der ein einzelnes Bild beschreibt und ein Wortfeld liefert |
| `wissen/anleitung.md` | Regeln und Verknüpfungsarten a–g aus der offiziellen Anleitung |
| `wissen/erfahrungen.md` | Ecken-Modell, Lehren und bestätigte Lösungen – wird nach jedem Tag ergänzt |
| `tage/TT/` | `meta.json` und `loesung.md` je Tag; die Bilder selbst werden nicht eingecheckt |

## Rückmeldung einpflegen

Wird eine Lösung bestätigt oder korrigiert, gehört das in `wissen/erfahrungen.md`.
Der Agent liest die Datei vor jedem neuen Tag.
