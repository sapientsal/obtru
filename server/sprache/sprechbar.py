"""Text sprechbar machen, bevor er zur Stimme geht.

1. Nur ganze Stücke: Der Text des Gesprächskopfs kommt Wort für Wort. Zur Stimme geht er erst, wenn ein Satz (oder
   beim allerersten Stück ein längerer Satzteil) fertig ist. So zerfällt nie eine Zahl wie „27.800“ in zwei Teile,
   und die Stimme hat genug Zusammenhang für die Betonung.
2. Ausschreiben: Beträge, Zahlen, Daten, Uhrzeiten, Einheiten und Abkürzungen so, wie man sie sagt. Die Stimme
   muss nichts mehr raten.
3. Aussprache: Wörter, die die Stimme sonst falsch sagt (BYD, 2trde …), aus dem Aussprache-Gedächtnis der Firma.

Angezeigt wird weiter der ursprüngliche Text. Die Karte merkt sich je Stück, wie lang es vorher und nachher war,
damit der Text im Bild mit der Stimme mitläuft.
"""

import re
from collections.abc import AsyncIterator

from server.sprache import zahlwort

SATZENDE = re.compile(r"[.!?…:](?=\s)")
KOMMA = re.compile(r"[,;–](?=\s)")
ERSTES_MINDESTENS = 24
ABKUERZUNGEN = {
    "z. B.": "zum Beispiel", "z.B.": "zum Beispiel", "bzw.": "beziehungsweise", "ca.": "circa", "inkl.": "inklusive",
    "zzgl.": "zuzüglich", "ggf.": "gegebenenfalls", "usw.": "und so weiter", "u. a.": "unter anderem", "Nr.": "Nummer",
    "Tel.": "Telefon", "MwSt.": "Mehrwertsteuer", "evtl.": "eventuell", "d. h.": "das heißt",
}
EINHEITEN = {"km/h": "Stundenkilometer", "km": "Kilometer", "kW": "Kilowatt", "kWh": "Kilowattstunden", "PS": "PS", "%": "Prozent",
             "€": "Euro", "EUR": "Euro", "$": "Dollar", "Stk.": "Stück", "Std.": "Stunden", "Min.": "Minuten", "kg": "Kilo"}
ZAHL = r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?"
WEIBLICH = re.compile(r"(e|ung|heit|keit|ion|ei|schaft|tät|ik|in|mail|nachricht|antwort|zahl|nummer|firma|uhr)$", re.IGNORECASE)
VOR_DATUM = re.compile(r"\b(am|vom|zum|ab dem|bis zum|seit dem)\s+$", re.IGNORECASE)


def _wert(roh: str) -> str:
    """„27.800“ → siebenundzwanzigtausendachthundert, „1,5“ → eins Komma fünf."""
    ganz, _, nach = roh.replace(".", "").partition(",")
    wort = zahlwort.zahl(int(ganz))
    return f"{wort} Komma {zahlwort.ziffern(nach)}" if nach else wort


def _betrag(treffer: re.Match) -> str:
    ganz, _, cent = treffer.group("zahl").replace(".", "").partition(",")
    waehrung = EINHEITEN[treffer.group("waehrung")]
    gesagt = f"{zahlwort.zahl(int(ganz))} {waehrung}"
    return gesagt + (f" {zahlwort.zahl(int(cent[:2].ljust(2, '0')))}" if cent and int(cent) else "")


def _datum(treffer: re.Match, text: str) -> str:
    tag, monat, jahr = int(treffer.group("tag")), int(treffer.group("monat")), treffer.group("jahr")
    if not (1 <= tag <= 31 and 1 <= monat <= 12):
        return treffer.group(0)
    gebeugt = VOR_DATUM.search(text[:treffer.start()]) is not None
    gesagt = f"{zahlwort.ordnungszahl(tag, gebeugt)} {zahlwort.monat(monat)}"
    if jahr:
        gesagt += " " + zahlwort.jahr(int(jahr) if len(jahr) == 4 else 2000 + int(jahr))
    return gesagt


def _uhrzeit(treffer: re.Match) -> str:
    stunde, minute = int(treffer.group("stunde")), int(treffer.group("minute"))
    if stunde > 24 or minute > 59:
        return treffer.group(0)
    return f"{zahlwort.zahl(stunde)} Uhr" + (f" {zahlwort.zahl(minute)}" if minute else "")


def sprechbar(text: str, aussprache: dict[str, str] | None = None) -> str:
    """Schreibt einen Text so um, wie man ihn sagt. aussprache: Wort → wie es die Stimme sagen soll."""
    for wort, gesagt in (aussprache or {}).items():
        text = re.sub(rf"(?<![\w-]){re.escape(wort)}(?![\w-])", gesagt, text)
    for kurz, lang in ABKUERZUNGEN.items():
        text = text.replace(kurz, lang)
    text = re.sub(r"[*#_`]+", "", text)                                       # Auszeichnung aus Markdown
    text = re.sub(r"\bKW\s?(\d{1,2})\b", lambda t: f"Kalenderwoche {zahlwort.zahl(int(t.group(1)))}", text)
    text = re.sub(r"\bEZ\b", "Erstzulassung", text)
    text = re.sub(r"(?<!\d)(\+49|0)[\d /-]{6,}\d", lambda t: zahlwort.ziffern(t.group(0).replace("+49", "0")), text)  # Telefonnummern
    text = re.sub(rf"({ZAHL})\s?[–-]\s?({ZAHL})(?=\s|$|[^\w])", r"\1 bis \2", text)        # Spannen: 2023–2025
    text = re.sub(rf"(?P<zahl>{ZAHL})\s?(?P<waehrung>€|EUR|\$)", _betrag, text)
    text = re.sub(rf"(?P<waehrung>€|\$)\s?(?P<zahl>{ZAHL})", _betrag, text)
    text = re.sub(r"(?<![\d.])(?P<tag>\d{1,2})\.(?P<monat>\d{1,2})\.(?P<jahr>\d{4}|\d{2})?(?![\d])", lambda t: _datum(t, text), text)
    text = re.sub(r"(?<![\d:])(?P<stunde>\d{1,2}):(?P<minute>\d{2})(?:\s?Uhr)?(?![\d:])", _uhrzeit, text)
    text = re.sub(r"(\d)\s?[×x](?=\s)", r"\1", text)                          # „5× Corsa“ → „fünf Corsa“
    for einheit, wort in EINHEITEN.items():
        text = re.sub(rf"(?<=\d)\s?{re.escape(einheit)}(?![\w/])", f" {wort}", text)
    text = re.sub(r"\b(1[1-9]\d\d)\b", lambda t: zahlwort.jahr(int(t.group(1))), text)       # Jahre wie 1998
    text = re.sub(r"(?<![\w.,])1\s+(?=([A-ZÄÖÜ][\wäöüß]*))",                             # „1 Liste“ → „eine Liste“
                  lambda t: "eine " if WEIBLICH.search(t.group(1)) else "ein ", text)
    text = re.sub(rf"(?<![\w.]){ZAHL}(?![\w])", lambda t: _wert(t.group(0)), text)
    text = text.replace("&", " und ").replace(" + ", " plus ")
    return re.sub(r"\s{2,}", " ", text).strip()


class Karte:
    """Wie lang jedes Stück angezeigt und gesprochen ist. Daraus: Bis zu welchem angezeigten Buchstaben die Stimme ist."""

    def __init__(self) -> None:
        self.stuecke: list[tuple[int, int]] = []          # (Länge angezeigt, Länge gesprochen)

    def zurueck(self, gesprochen: int | None) -> int | None:
        if gesprochen is None:
            return None
        angezeigt = 0
        for laenge_text, laenge_sprache in self.stuecke:
            if gesprochen <= laenge_sprache:
                return angezeigt + round(laenge_text * gesprochen / max(laenge_sprache, 1))
            gesprochen -= laenge_sprache
            angezeigt += laenge_text
        return angezeigt


def _schneide(puffer: str, erstes: bool) -> int | None:
    treffer = SATZENDE.search(puffer)
    if treffer is None and erstes:
        treffer = next((t for t in KOMMA.finditer(puffer) if t.end() >= ERSTES_MINDESTENS), None)
    return treffer.end() if treffer else None


async def stuecke(text: AsyncIterator[str], karte: Karte, aussprache: dict[str, str] | None = None) -> AsyncIterator[str]:
    """Aus dem Wort-für-Wort-Text werden ganze, sprechbare Stücke (mit Leerzeichen am Ende, damit sie aneinanderpassen)."""
    puffer, erstes = "", True
    async for teil in text:
        puffer += teil
        while (ende := _schneide(puffer, erstes)) is not None:
            roh, puffer = puffer[:ende], puffer[ende:]
            if roh.strip():
                gesagt = sprechbar(roh, aussprache) + " "
                karte.stuecke.append((len(roh), len(gesagt)))
                erstes = False
                yield gesagt
    if puffer.strip():
        gesagt = sprechbar(puffer, aussprache) + " "
        karte.stuecke.append((len(puffer), len(gesagt)))
        yield gesagt
