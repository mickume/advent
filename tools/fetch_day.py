#!/usr/bin/env python3
"""Lädt ein Tagesrätsel des Berggassen-Adventskalenders herunter.

Aufruf:  python3 tools/fetch_day.py [TAG] [--jahr 26] [--ziel tage]

Legt unter <ziel>/<TT>/ ab:
  bild_a.jpg … bild_d.jpg   die vier Rätselbilder
  uebersicht.png            2x2-Übersicht (nur wenn Pillow installiert ist)
  meta.json                 Hinweiszeile, Fotoquellen, Bildpositionen

Exit-Code 2, wenn das Türchen noch nicht geöffnet ist (Seite liefert 404).
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import http.client
import json
import re
import ssl
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASIS = "https://berggasse.de/advent{jahr}/"
POSITIONEN = ["oben links", "oben rechts", "unten links", "unten rechts"]
AGENT = "advent-raetsel-abruf/1.0"


VERSUCHE = 5


def tls_kontext() -> ssl.SSLContext:
    """CA-Bündel von certifi, falls installiert – das des Systems ist teils veraltet."""
    try:
        import certifi
    except ImportError:
        return ssl.create_default_context()
    return ssl.create_default_context(cafile=certifi.where())


def hole(url: str) -> bytes:
    anfrage = urllib.request.Request(url, headers={"User-Agent": AGENT})
    kontext = tls_kontext()
    for versuch in range(1, VERSUCHE + 1):
        try:
            with urllib.request.urlopen(anfrage, timeout=30, context=kontext) as antwort:
                return antwort.read()
        except http.client.IncompleteRead:
            # Der Server bricht Bilder gelegentlich mittendrin ab.
            if versuch == VERSUCHE:
                raise
            time.sleep(1)
    raise AssertionError("unerreichbar")


def text_aus_html(fragment: str) -> str:
    ohne_tags = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", html.unescape(ohne_tags)).strip()


def parse_tagesseite(roh: bytes) -> dict:
    seite = roh.decode("windows-1252", errors="replace")
    rumpf = re.split(r"(?i)<body[^>]*>", seite, maxsplit=1)[-1]

    bilder = re.findall(r'(?i)<img[^>]+src="([^"]+)"', rumpf)

    # Hinweiszeile: alles vor dem ersten Bild, z.B. "5.12. - teilweise nicht ganz leicht"
    vor_bildern = re.split(r"(?i)<img", rumpf, maxsplit=1)[0]
    hinweis = text_aus_html(vor_bildern)

    # Fotoquellen: "Fotos: a, b, c, d © www.berggasse.de"
    quellen: list[str] = []
    treffer = re.search(r"(?is)Fotos?:(.*?)(?:&copy|©|<a\s)", rumpf)
    if treffer:
        quellen = [q.strip() for q in text_aus_html(treffer.group(1)).split(",") if q.strip()]

    return {"hinweis": hinweis, "fotoquellen": quellen, "bilder": bilder}


def uebersicht(pfade: list[Path], ziel: Path) -> bool:
    try:
        from PIL import Image
    except ImportError:
        return False
    einzel = [Image.open(p).convert("RGB") for p in pfade]
    b, h = einzel[0].size
    blatt = Image.new("RGB", (2 * b, 2 * h), "white")
    for i, bild in enumerate(einzel):
        blatt.paste(bild.resize((b, h)), ((i % 2) * b, (i // 2) * h))
    blatt.save(ziel)
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("tag", nargs="?", type=int, default=dt.date.today().day, help="Tag im Dezember (1-24)")
    ap.add_argument("--jahr", default="26", help="zweistelliges Jahr, z.B. 26 oder 25")
    ap.add_argument("--ziel", default="tage", help="Zielordner (Standard: tage)")
    args = ap.parse_args()

    if not 1 <= args.tag <= 24:
        print(f"Tag {args.tag} liegt nicht zwischen 1 und 24.", file=sys.stderr)
        return 1

    tt = f"{args.tag:02d}"
    basis = BASIS.format(jahr=args.jahr)
    seiten_url = f"{basis}1{tt}.html"

    try:
        roh = hole(seiten_url)
    except urllib.error.HTTPError as fehler:
        if fehler.code == 404:
            print(f"Türchen {args.tag} ist noch nicht geöffnet ({seiten_url} -> 404).", file=sys.stderr)
            return 2
        raise

    daten = parse_tagesseite(roh)
    if len(daten["bilder"]) != 4:
        print(f"Erwartet 4 Bilder, gefunden {len(daten['bilder'])}: {daten['bilder']}", file=sys.stderr)
        return 1

    ordner = Path(args.ziel) / tt
    ordner.mkdir(parents=True, exist_ok=True)

    pfade, eintraege = [], []
    for buchstabe, quelle, position in zip("abcd", daten["bilder"], POSITIONEN):
        pfad = ordner / f"bild_{buchstabe}.jpg"
        pfad.write_bytes(hole(basis + quelle))
        pfade.append(pfad)
        eintraege.append({"id": buchstabe, "position": position, "datei": pfad.name, "url": basis + quelle})

    hat_uebersicht = uebersicht(pfade, ordner / "uebersicht.png")

    meta = {
        "tag": args.tag,
        "jahr": f"20{args.jahr}",
        "seite": seiten_url,
        "hinweis": daten["hinweis"],
        "fotoquellen": daten["fotoquellen"],
        "fotoquellen_anmerkung": "Reihenfolge der Quellen entspricht nicht zuverlässig der Reihenfolge der Bilder.",
        "bilder": eintraege,
        "uebersicht": "uebersicht.png" if hat_uebersicht else None,
        "abgerufen": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    }
    (ordner / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
