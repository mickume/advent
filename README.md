# advent

Ein LLM-Agent, der das tägliche Bilderrätsel im
[Berggassen-Adventskalender](https://berggasse.de/123101.html) löst: vier Bilder, ein verbindender Begriff.
Er liefert das Lösungswort und für jedes Bild die Herleitung mit einer geschätzten Wahrscheinlichkeit.

Diese Seite beschreibt Architektur und Funktionsweise. Programmierkenntnisse werden nicht vorausgesetzt,
die Fachbegriffe werden beim ersten Auftreten erklärt und danach unverändert verwendet.

## Architektur im Überblick

Das System besteht aus fünf Teilen:

| Baustein | Was es ist | Wo es liegt |
|---|---|---|
| LLM | das Modell, das Text und Bilder verarbeitet (hier Claude) | extern, über Claude Code |
| Skill | Prompt mit dem Lösungsverfahren, aufgerufen als `/advent` | `.claude/skills/advent/SKILL.md` |
| Subagent | isolierte LLM-Instanz für die Analyse eines einzelnen Bildes | `.claude/agents/bild-analyst.md` |
| Tool | deterministisches Script für den Download | `tools/fetch_day.py` |
| Wissensbasis | Regeln und Lessons Learned als Textdateien | `wissen/` |

Bis auf das Script ist alles davon natürlichsprachlicher Text. Das Verhalten des Agenten wird also überwiegend
durch Prompts festgelegt und nicht durch Code.

```mermaid
flowchart TD
    A["/advent 6"] --> S["Skill wird in den Context geladen"]
    S --> B["Tool Call: fetch_day.py<br/>4 Bilder, Hinweiszeile, Fotoquellen"]
    B --> C1["Subagent<br/>Bild 1"]
    B --> C2["Subagent<br/>Bild 2"]
    B --> C3["Subagent<br/>Bild 3"]
    B --> C4["Subagent<br/>Bild 4"]
    C1 --> D["Main Agent:<br/>Kandidaten bilden"]
    C2 --> D
    C3 --> D
    C4 --> D
    W[("Wissensbasis")] --> D
    D --> E["Prüfung je Bild,<br/>Gegenprüfung, Web Search"]
    E --> F["tage/06/loesung.md"]
    F --> G["Feedback: bestätigt<br/>oder korrigiert"]
    G --> W
```

## Grundlagen

### LLM und Context Window

Ein Large Language Model (LLM) erzeugt Text, indem es aus dem bisher vorliegenden Text – dem Context – die
wahrscheinlichste Fortsetzung berechnet. Der Context ist der gesamte Input eines Durchlaufs: Anweisungen,
Dateiinhalte, Bilder, bisheriger Gesprächsverlauf. Er ist in der Größe begrenzt (Context Window).

Daraus folgen drei Eigenschaften, die die Architektur bestimmen:

- **Kein Gedächtnis zwischen Sessions.** Die Gewichte des Modells sind fix; es wird durch die Benutzung nicht
  trainiert. Was das Modell über dieses Rätsel wissen soll, muss bei jedem Lauf im Context stehen.
- **Alles im Context beeinflusst den Output.** Ein LLM kann Informationen nicht „ausblenden“. Wer es vor Anchoring
  schützen will, muss ihm die Information vorenthalten.
- **Der Output ist nicht deterministisch.** Derselbe Input kann zu unterschiedlichen Ergebnissen führen, und das
  Modell kann falsche Aussagen plausibel formulieren (Hallucination).

### Agent und Tool Use

Ein LLM allein produziert nur Text. Ein Agent ist ein LLM in einer Schleife (Agent Loop) mit Zugriff auf Tools:
Das Modell gibt statt einer Antwort einen strukturierten Tool Call aus, etwa „führe dieses Script aus“ oder
„lies diese Datei“. Die Laufzeitumgebung – hier [Claude Code](https://claude.com/claude-code) – führt den Call aus
und schreibt das Ergebnis zurück in den Context. Das Modell entscheidet dann über den nächsten Schritt. Die
Schleife endet, wenn das Modell die Aufgabe für erledigt hält.

Der Agent in diesem Projekt verwendet fünf Tools: Dateien lesen (auch Bilder), Dateien schreiben,
Shell-Kommandos ausführen, Web Search und das Starten von Subagents.

## Die Bausteine im Einzelnen

### Skill

Ein Skill ist ein wiederverwendbarer Prompt in einer Markdown-Datei. Er besteht aus einem kurzen Header
(Name, Beschreibung) und dem eigentlichen Verfahren. Beim Aufruf `/advent 6` lädt Claude Code den Text von
[`SKILL.md`](.claude/skills/advent/SKILL.md) in den Context; der Agent arbeitet ihn dann ab.

Der Skill legt das Lösungsverfahren fest, unter anderem:

- die Reihenfolge der Schritte und welche Tools wann verwendet werden,
- dass mindestens drei Kandidaten gebildet werden, bevor einer bevorzugt wird,
- die Kriterien, nach denen ein Bezug als stark, mittel oder schwach gilt,
- eine Gegenprüfung, in der der Agent seinen Favoriten zu widerlegen versucht,
- das Format der Ergebnisdatei.

Ein Skill ist eine Anweisung an ein LLM und kein Programm: Er wird interpretiert, nicht exakt ausgeführt.
Präzise Formulierungen und konkrete Kriterien erhöhen die Zuverlässigkeit, erzwingen sie aber nicht.

### Subagents

Ein Subagent ist eine eigene Agent-Instanz, die der Main Agent per Tool Call startet. Entscheidend ist die
Isolation: Der Subagent hat ein eigenes, leeres Context Window. Er sieht nur seinen System Prompt und den
Auftrag, den der Main Agent ihm mitgibt. Zurück an den Main Agent geht ausschließlich sein Abschlussbericht.

Definiert ist er in [`bild-analyst.md`](.claude/agents/bild-analyst.md): Der Header beschränkt ihn auf die Tools
Read und Web Search, der Rest der Datei ist sein System Prompt.

Für jedes der vier Bilder wird ein Subagent gestartet, alle vier laufen parallel. Jeder bekommt nur den Pfad zu
seinem Bild, die Hinweiszeile und die Fotoquellen. Das hat zwei Gründe:

- **Kein Anchoring.** Ein Modell, das alle vier Bilder zugleich sieht, legt sich früh auf eine Hypothese fest
  und interpretiert die übrigen Bilder in deren Richtung. Die Subagents sollen deshalb keine Lösung raten,
  sondern beschreiben, identifizieren und ein breites Wortfeld liefern: Einzelteile, Tätigkeiten, Komposita,
  Eigennamen, Redewendungen, Symbolik.
- **Kleiner Context beim Main Agent.** Die Detailarbeit an einem Bild (einschließlich Web Search zur
  Identifikation) bleibt im Context des Subagents. Der Main Agent erhält nur vier kompakte Berichte.

### Tool: `fetch_day.py`

Der Download ist als herkömmliches Python-Script umgesetzt. Es lädt die Tagesseite, extrahiert Hinweiszeile
(z.B. „nicht leicht“) und Fotoquellen, speichert die vier Bilder und schreibt die Metadaten nach
`tage/TT/meta.json`. Ist das Türchen noch nicht geöffnet, bricht es mit einem definierten Exit Code ab.

Die Aufteilung folgt einer einfachen Regel: Was sich exakt spezifizieren lässt, wird als Code umgesetzt, weil
Code deterministisch und prüfbar ist. Das LLM wird nur dort eingesetzt, wo Interpretation nötig ist.

### Wissensbasis

Weil das LLM zwischen Sessions nichts behält, liegt das projektspezifische Wissen in zwei Dateien, die der
Skill zu Beginn jedes Laufs in den Context lädt:

- [`wissen/anleitung.md`](wissen/anleitung.md): die offiziellen Regeln, vor allem die sieben Verknüpfungsarten
  a–g des Rätselstellers (direkt sichtbar, Wortbestandteil, gemeinsame Ergänzung, Assoziation, Synonym,
  Marken- oder Spitzname, Sprichwort).
- [`wissen/erfahrungen.md`](wissen/erfahrungen.md): die Lessons Learned, die bestätigten Lösungen mit ihren
  Herleitungen und eine Auswertung der Auflösung des Vorjahres.

Das „Lernen“ des Systems ist damit In-Context Learning: Es wird kein Modell trainiert. Stattdessen wächst der
Text, den das Modell vor jeder Aufgabe liest. Bestätigte Lösungen wirken als Few-Shot Examples für den Stil
des Rätselstellers, die Lessons Learned als zusätzliche Regeln.

Ein Beispiel für den Feedback Loop: Am 4.12. erklärte der Agent das Trump-Bild über eine recherchierte
Schlagzeile. Gemeint war die Redewendung „geistige Armut“. Daraus wurde die Regel, für ein unerklärtes Bild
zuerst feste Wendungen mit dem Kandidaten durchzuprobieren und erst danach zu recherchieren. Diese Regel steht
seitdem in `erfahrungen.md` und gilt für alle folgenden Tage.

Die Wissensbasis ist versioniert (Git). Jede Änderung am Verfahren oder an den Regeln ist damit nachvollziehbar
und rückgängig zu machen.

## Ablauf eines Laufs

1. **Fetch.** Tool Call auf `fetch_day.py`; Ergebnis sind vier Bilder und `meta.json`.
2. **Blinde Bildanalyse.** Vier Subagents parallel, je ein Bild, je ein Bericht.
3. **Kandidaten bilden.** Der Main Agent sucht Überschneidungen zwischen den Wortfeldern. Zwei Bilder reichen
   für einen Kandidaten; das Lösungswort muss nicht in allen vier Wortfeldern vorkommen.
4. **Prüfung je Bild.** Für jeden Kandidaten wird je Bild die Herleitung als Kette notiert, mit Verknüpfungsart
   und Anzahl der „Ecken“: Flugzeug → Flügel ist direkt (0), Zeugnis → Armutszeugnis eine Ecke,
   Trump → Zuschreibung → geistige Armut zwei Ecken. Mehr als zwei Ecken gelten als Warnsignal.
5. **Gegenprüfung.** Gibt es ein Wort, das mehr Bilder mit weniger Ecken erklärt? Stimmen die
   Tatsachenbehauptungen? Bei Bedarf Web Search.
6. **Output.** `tage/TT/loesung.md`.
7. **Feedback.** Ein Mensch bestätigt oder korrigiert; die Wissensbasis wird ergänzt.

## Output

Jede Lösungsdatei (Beispiel: [`tage/05/loesung.md`](tage/05/loesung.md)) enthält:

- das Lösungswort mit geschätzter Wahrscheinlichkeit,
- je Bild: Motiv, Herleitung, Verknüpfungsart, Anzahl der Ecken, Wahrscheinlichkeit für diesen Bezug,
- den Weg zum Lösungswort (welche Bilder den Kandidaten geliefert, welche ihn bestätigt haben),
- einen abgabefertigen Text,
- verworfene Kandidaten und offene Punkte.

### Legende zur Bildtabelle

**Art** – die Verknüpfungsart nach der Anleitung des Rätselstellers
(ausführlich in [`wissen/anleitung.md`](wissen/anleitung.md)):

| Art | Bedeutung | Beispiel |
|---|---|---|
| a | Das Wort ist als Gegenstand oder Tätigkeit direkt im Bild zu sehen | jemand schleift einen Stein → „Schleifen“ |
| b | Das Wort ist Bestandteil der Bezeichnung dessen, was zu sehen ist | Autoreifen → „Reifen“ |
| c | Das Gezeigte lässt sich durch das Lösungswort sinnvoll ergänzen | Fuß, Hand, Feuer, Wasser → „-ball“ |
| d | Der Begriff ist leicht mit dem Bild in Verbindung zu bringen, ohne sichtbar zu sein | Golfplatz → „Ball“ |
| e | Synonym, umgangssprachliche oder sprichwörtliche Bezeichnung | schwarzer Kittel → „Wildschwein“ (Schwarzkittel) |
| f | Über die allgemeine Bezeichnung, eine Marke oder einen Spitznamen | Papiertaschentuch → „Tempo“ |
| g | Über Gleichnis, Sprichwort oder Bibelzitat | Goldzahn → „Morgen“ (Morgenstund hat Gold im Mund) |

**Ecken** – die Zahl der Gedankenschritte zwischen dem Gezeigten und dem Lösungswort
(ausführlich in [`wissen/erfahrungen.md`](wissen/erfahrungen.md)):

| Ecken | Bedeutung | Beispiel |
|---|---|---|
| 0 | Das Motiv enthält das Wort direkt | Flugzeug → Flügel |
| 1 | Motiv → Kompositum oder naheliegende Assoziation | Zeugnis → Armutszeugnis |
| 2 | Motiv → Zwischenbegriff oder Zuschreibung → feste Wendung | Trump → geistige Armut |

Die Art beschreibt die Sorte der Verknüpfung, die Ecken ihre Länge. Je mehr Ecken, desto niedriger die
Wahrscheinlichkeit für den Bezug; mehr als zwei Ecken bei einem Bild sind ein Warnsignal.

## Grenzen

- **Die Wahrscheinlichkeiten sind nicht kalibriert.** Es sind Selbsteinschätzungen des Modells nach den im Skill
  vorgegebenen Richtwerten, keine statistisch ermittelten Werte. Sie taugen als Rangfolge („welcher Bezug ist der
  schwächste?“), nicht als exakte Größe.
- **Hallucination.** Das Modell kann ein Motiv falsch identifizieren oder einen Bezug konstruieren und beides
  überzeugend begründen. Gegenprüfung und Web Search senken das Risiko, beseitigen es aber nicht.
- **Keine Reverse Image Search.** Die Identifikation eines Motivs stützt sich auf die Bilderkennung des Modells,
  die Fotoquellen und textbasierte Web Search.
- **Kein Lernen ohne Feedback.** Was nicht in der Wissensbasis steht, existiert für den nächsten Lauf nicht.
- **Bisher nicht systematisch evaluiert.** Die Rätsel des Vorjahres samt Auflösung wären als Testdatensatz
  geeignet; dieser Test steht noch aus.
- **Human in the Loop.** Der Agent liefert einen Vorschlag. Prüfung und Abgabe liegen beim Menschen.

## Benutzung

In Claude Code, im Verzeichnis dieses Repositories:

```
/advent 6
```

Ohne Argument wird der heutige Tag verwendet. Ist das Türchen noch nicht geöffnet, meldet der Agent das und
bricht ab.

Nur Bilder und Metadaten abrufen:

```
.venv/bin/python tools/fetch_day.py 6
```

Voraussetzungen: Python 3.9 oder neuer und Netzzugriff auf `berggasse.de`. Die Abhängigkeiten stehen in
`requirements.txt` und werden mit [uv](https://docs.astral.sh/uv/) in ein Virtual Environment installiert:

```
uv venv
uv pip install -r requirements.txt
```

Pillow erzeugt die 2x2-Übersicht der Bilder, certifi liefert aktuelle CA-Zertifikate für den Abruf. Das Skript
läuft auch ohne beide; dann entfällt die Übersicht, und es gilt das CA-Bündel des Systems.

## Dateien

| Pfad | Inhalt |
|---|---|
| `.claude/skills/advent/SKILL.md` | Skill: Lösungsverfahren für den Main Agent |
| `.claude/agents/bild-analyst.md` | Subagent-Definition: System Prompt und erlaubte Tools |
| `tools/fetch_day.py` | Fetch-Script für Bilder, Hinweiszeile und Fotoquellen |
| `wissen/anleitung.md` | Regeln und Verknüpfungsarten |
| `wissen/erfahrungen.md` | Lessons Learned und bestätigte Lösungen |
| `tage/TT/meta.json` | Metadaten des Tages |
| `tage/TT/loesung.md` | Lösung mit Herleitung je Bild |

Die Rätselbilder selbst sind fremde Fotos und werden nicht eingecheckt.
