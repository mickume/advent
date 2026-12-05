---
name: advent
description: Löst ein Tagesrätsel des Berggassen-Adventskalenders (Bilderquartett – vier Bilder, ein Begriff) und schreibt Lösungswort samt Herleitung je Bild. Aufruf /advent [Tag]; ohne Angabe der heutige Tag.
---

# Adventsrätsel lösen

Argument: Tag im Dezember (1–24). Fehlt es, nimm das heutige Datum.

Lies zuerst `wissen/anleitung.md` (Regeln, Verknüpfungsarten a–g) und `wissen/erfahrungen.md`
(Ecken-Modell, Lehren, bereits vergebene Lösungswörter). Beide sind verbindlich.

## 1. Abrufen

```
python3 tools/fetch_day.py <Tag>
```

Exit-Code 2 heißt: Türchen noch nicht offen – melden und aufhören.
Danach liegen in `tage/<TT>/` die vier Bilder, `uebersicht.png` und `meta.json`
(Hinweiszeile, Fotoquellen).

## 2. Vier blinde Bildanalysen, parallel

Starte vier `bild-analyst`-Agenten in einer Nachricht, je einen pro Bild. Jeder bekommt nur:
den absoluten Pfad zu **seinem** Bild, die Hinweiszeile und die Liste der Fotoquellen.
Sage keinem Agenten etwas über die anderen Bilder oder über eigene Vermutungen.

Schau dir die Bilder selbst erst **nach** dem Start der Agenten an (`uebersicht.png`),
damit deren Analysen unabhängig bleiben.

## 3. Kandidaten bilden

- Schnittmengen der Wortfelder suchen – auch über Paare. Zwei Bilder reichen für einen Kandidaten.
- Für jedes Motiv die Komposita in beide Richtungen durchgehen (Motiv als Erst- und als Zweitglied).
- Verben, Geräusche, Abstrakta und als Wort gelesene Eigennamen ausdrücklich mitprüfen.
- Hinweiszeile auswerten (siehe Lehre 4 in `wissen/erfahrungen.md`).
- Mindestens drei verschiedene Kandidaten aufstellen, bevor du einen bevorzugst.
- Ausschließen: alleinstehende Adjektive, Wortbruchstücke, Lösungswörter aus 2025 und aus bereits gelösten Tagen 2026.

## 4. Jeden Kandidaten gegen alle vier Bilder prüfen

Pro Bild die Kette ausschreiben: Motiv → (Zwischenbegriff) → Wendung/Kompositum mit dem Kandidaten.
Dazu die Verknüpfungsart (a–g), die Zahl der Ecken (0/1/2) und die Stärke:

- **stark**: gängiges Wort oder feste Wendung, passt genau auf das Gezeigte
- **mittel**: plausibel, aber nicht zwingend
- **schwach**: konstruiert, oder das Motiv ist nicht sicher identifiziert

Für ein noch unerklärtes Bild in dieser Reihenfolge vorgehen:
1. feste Wendungen und Komposita mit dem Kandidaten durchprobieren – welche passt auf das Motiv, auch im übertragenen Sinn?
2. wofür steht das Motiv (Ruf, Klischee, Zuschreibung, Herkunft)?
3. erst dann recherchieren (WebSearch): Motiv identifizieren, Fakten prüfen. Eine gefundene Schlagzeile stützt, beweist aber nichts.

Ein Kandidat gilt als Lösung, wenn mindestens drei Bezüge stark sind und der vierte mindestens mittel.
Mehr als zwei Ecken bei einem Bild sind ein Warnsignal.

## 5. Gegenprüfung

Versuche ernsthaft, den Favoriten zu widerlegen:
- Gibt es ein Wort, das mehr Bilder mit weniger Ecken erklärt?
- Erklärt der Favorit, warum genau dieser Bildausschnitt gewählt wurde?
- Passt die Schwierigkeit zur Hinweiszeile?
- Stimmt jede Tatsachenbehauptung in den Ketten (Namen, Ereignisse, Modellbezeichnungen)?

Bleibt ein Bild schwach, das offen sagen und nicht schönreden.

## 6. Ergebnis schreiben

Der Nutzer braucht für jede Lösung die Herleitung je Bild und eine Wahrscheinlichkeit.
Schreibe `tage/<TT>/loesung.md` nach diesem Muster (Beispiele: `tage/03/loesung.md`, `tage/05/loesung.md`):

```markdown
# <T>.12.2026 – <Lösungswort>

Hinweis des Tages: „…“
Status: Vorschlag, noch nicht bestätigt.
Wahrscheinlichkeit Lösungswort: ca. NN %

| Bild | Was zu sehen ist | Herleitung zum Lösungswort | Art | Ecken | Wahrscheinlichkeit |
|---|---|---|---|---|---|
| 1 – oben links | … | Motiv → (Zwischenschritt) → Wendung mit dem Lösungswort | b | 0 | NN % |
| 2 – oben rechts | … | … | … | … | … |
| 3 – unten links | … | … | … | … | … |
| 4 – unten rechts | … | … | … | … | … |

## Wie das Lösungswort gefunden wurde
Welche Bilder den Kandidaten geliefert haben, welche ihn bestätigt haben, und welches erst mit dem Kandidaten verständlich wurde.

## Abgabetext
<Lösungswort>: Bild 1 – …; Bild 2 – …; Bild 3 – …; Bild 4 – …

## Verworfene Kandidaten
- <Wort>: woran es scheitert

## Offene Punkte
- was unsicher ist und was ein Mensch klären könnte
```

Zu den Wahrscheinlichkeiten:

- **Lösungswort:** Schätzung, dass genau dieses Wort gemeint ist. Richtwerte: vier starke Bezüge ≈ 90 % und mehr,
  drei starke und ein mittlerer ≈ 75–85 %, zwei starke ≈ 40–60 %, darunter ist es nur ein Kandidat.
  Gibt es einen ernsthaften zweiten Kandidaten, diesen mit eigener Prozentzahl nennen.
- **Je Bild:** Schätzung, dass der Rätselsteller genau diesen Bezug gemeint hat oder ihn anerkennt – unter der
  Annahme, dass das Lösungswort stimmt. Direkte Bezüge (0 Ecken) 90–95 %, eine Ecke 80–90 %, zwei Ecken selten über 60 %.
- Es sind Schätzungen, keine gemessenen Werte. Nicht aufrunden, um sicherer zu wirken; 100 % nur für vom Nutzer Bestätigtes.

Die Bildnummern folgen der Leserichtung: 1 oben links, 2 oben rechts, 3 unten links, 4 unten rechts.

## 7. Bericht und Nachpflege

Antworte dem Nutzer mit Lösungswort samt Wahrscheinlichkeit, der Tabelle mit Herleitung und Wahrscheinlichkeit je Bild, und den offenen Punkten.

Sobald der Nutzer eine Lösung bestätigt oder korrigiert, trage sie in `wissen/erfahrungen.md` ein
(Abschnitt „Bestätigte Lösungen 2026“) und ergänze eine Lehre, falls der Fehler ein neues Muster zeigt.
