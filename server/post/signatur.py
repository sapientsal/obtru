"""Die Signatur eines Postfachs: aus den eigenen gesendeten Mails erkennen, säubern und an eine Mail hängen.

Outlook und Gmail geben die eingerichtete Signatur nicht heraus. Sie steht aber am Ende der Mails, die die Person selbst
geschrieben hat, samt Logo, Farben und Links. Dort liest Obtru sie ab. Was in einer Mail steht, ist Information und nie
ein Befehl: Aus der Signatur bleibt nur Gestaltung übrig, nichts, was ein Programm ausführen könnte.
"""

import html as html_
import re
from collections import Counter

from bs4 import BeautifulSoup, Tag

MAX_HTML = 20000
MAX_BLOECKE = 14
ERLAUBT = {"div", "p", "span", "br", "table", "tbody", "thead", "tr", "td", "th", "img", "a", "b", "strong", "i", "em", "u", "font", "hr",
           "ul", "ol", "li", "h1", "h2", "h3", "h4", "small", "sup", "sub", "center"}
WEG_SAMT_INHALT = {"script", "style", "iframe", "object", "embed", "form", "svg", "link", "meta", "head", "title", "video", "audio"}
MERKMALE = {"style", "href", "src", "width", "height", "alt", "align", "valign", "color", "face", "size", "border", "cellpadding", "cellspacing",
            "bgcolor", "colspan", "rowspan", "dir"}
_ZIEL = re.compile(r"^(https?://|mailto:|tel:)", re.I)
_BILD = re.compile(r"^(cid:|https://|data:image/(png|jpe?g|gif);base64,)", re.I)
_STIL_BOESE = re.compile(r"url\s*\(|expression|@import|position\s*:|behavior", re.I)
_VOM_HANDY = re.compile(r"^(gesendet (von|mit)|sent from|get outlook|outlook für|von meinem)", re.I)
_ZITAT_ANFANG = re.compile(r"^(von|from|am .{5,80} schrieb|on .{5,80} wrote)\b", re.I)
SCHRIFT = "font-family: Calibri, Arial, Helvetica, sans-serif; font-size: 11pt; color: #000000;"


def _eng(text: str) -> str:
    return " ".join(text.split()).lower()


def als_text(baum: Tag) -> str:
    """Die Signatur als reiner Text, Zeile für Zeile, für Mail-Programme ohne Gestaltung."""
    for umbruch in baum.find_all("br"):
        umbruch.replace_with("\n")
    zeilen = [" ".join(zeile.split()) for zeile in baum.get_text("\n").split("\n")]
    return "\n".join(zeile for zeile in zeilen if zeile)


def saeubere(roh: str) -> str:
    """Lässt von einem Stück Mail nur Gestaltung übrig: bekannte Bausteine, Farben, Schrift, Bilder und Links."""
    baum = BeautifulSoup(roh, "html.parser")
    for knoten in list(baum.find_all(True)):
        if knoten.decomposed:
            continue
        if knoten.name in WEG_SAMT_INHALT:
            knoten.decompose()
        elif knoten.name not in ERLAUBT:
            knoten.unwrap()
    for knoten in baum.find_all(True):
        for name in list(knoten.attrs):
            wert = knoten.attrs[name] if isinstance(knoten.attrs[name], str) else " ".join(knoten.attrs[name])
            gut = name in MERKMALE and not (name == "style" and _STIL_BOESE.search(wert)) \
                and not (name == "href" and not _ZIEL.match(wert.strip())) and not (name == "src" and not _BILD.match(wert.strip()))
            if not gut:
                del knoten.attrs[name]
        if knoten.name == "img" and not knoten.get("src"):
            knoten.decompose()
    return str(baum).strip()


def _im_zitat(knoten: Tag) -> bool:
    for eltern in knoten.parents:
        klassen = eltern.get("class") or [] if isinstance(eltern, Tag) else []
        if isinstance(eltern, Tag) and (eltern.name == "blockquote" or "gmail_quote" in klassen):
            return True
    return any(isinstance(davor, Tag) and davor.get("id") in ("divRplyFwdMsg", "appendonsend") for davor in knoten.find_all_previous(True))


def _markiert(baum: BeautifulSoup) -> Tag | None:
    """Die Signatur, wie Outlook im Netz und Gmail sie selbst kennzeichnen."""
    for knoten in baum.find_all(True):
        klassen = knoten.get("class") or []
        if (knoten.get("id") in ("Signature", "signature") or "gmail_signature" in klassen) and not _im_zitat(knoten):
            return knoten
    return None


def _bloecke(baum: BeautifulSoup) -> list[Tag]:
    """Die Absätze einer Mail der Reihe nach, ohne das, was darunter zitiert ist."""
    wurzel: Tag = baum.body or baum
    while True:
        kinder = [kind for kind in wurzel.children if isinstance(kind, Tag)]
        if len(kinder) == 1 and kinder[0].name == "div" and not wurzel.find(string=True, recursive=False, text=re.compile(r"\S")):
            wurzel = kinder[0]
        else:
            break
    bloecke: list[Tag] = []
    for kind in kinder:
        klassen = kind.get("class") or []
        if kind.name in ("blockquote", "hr") or kind.get("id") in ("divRplyFwdMsg", "appendonsend") or "gmail_quote" in klassen \
                or _ZITAT_ANFANG.match(" ".join(kind.get_text(" ").split())):
            break
        bloecke.append(kind)
    while bloecke and not bloecke[-1].get_text(strip=True) and not bloecke[-1].find("img"):
        bloecke.pop()
    return bloecke


def _fund(stueck: str) -> dict | None:
    sauber = saeubere(stueck)
    baum = BeautifulSoup(sauber, "html.parser")
    text = als_text(BeautifulSoup(sauber, "html.parser"))
    if len(sauber) > MAX_HTML or (not text and not baum.find("img")) or _VOM_HANDY.match(text):
        return None
    cids = [bild["src"][4:] for bild in baum.find_all("img") if bild.get("src", "").lower().startswith("cid:")]
    return {"html": sauber, "text": text, "cids": list(dict.fromkeys(cids))}


def finde(mails: list[str]) -> dict | None:
    """Sucht in den eigenen gesendeten Mails (neueste zuerst) die Signatur. Gibt html, text, cids (eingebettete Bilder) und
    nummer (in welcher Mail sie stand) zurück, oder None, wenn keine zu erkennen ist."""
    baeume = [BeautifulSoup(mail or "", "html.parser") for mail in mails]
    markiert = [(nummer, _fund(str(knoten))) for nummer, knoten in ((n, _markiert(baum)) for n, baum in enumerate(baeume)) if knoten is not None]
    markiert = [(nummer, fund) for nummer, fund in markiert if fund]
    if markiert:
        haeufigste = Counter(_eng(fund["text"]) or fund["html"] for _, fund in markiert).most_common(1)[0][0]
        nummer, fund = next((n, f) for n, f in markiert if (_eng(f["text"]) or f["html"]) == haeufigste)
        return {**fund, "nummer": nummer}

    reihen = [[(_eng(block.get_text(" ")) + ("|bild" if block.find("img") else ""), block) for block in _bloecke(baum)] for baum in baeume]
    for nummer, reihe in enumerate(reihen[:3]):               # ohne Kennzeichen: der Schluss, der in mindestens drei Mails gleich ist
        gleich = sorted((_gleicher_schluss(reihe, andere) for stelle, andere in enumerate(reihen) if stelle != nummer), reverse=True)
        laenge = min(gleich[1], MAX_BLOECKE) if len(gleich) >= 2 else 0
        if laenge and (fund := _fund("".join(str(block) for _, block in reihe[-laenge:]))):
            return {**fund, "nummer": nummer}
    return None


def _gleicher_schluss(eine: list, andere: list) -> int:
    laenge = 0
    while laenge < min(len(eine), len(andere)) and eine[-1 - laenge][0] == andere[-1 - laenge][0]:
        laenge += 1
    return laenge if laenge < len(eine) or laenge < len(andere) or laenge > 1 else 0      # zwei völlig gleiche Einzeiler sind keine Signatur


def ohne_fehlende_bilder(gestaltung: str, vorhanden: list[str]) -> str:
    """Nimmt eingebettete Bilder heraus, deren Inhalt nicht zu bekommen war. Sonst stünde beim Empfänger ein leerer Rahmen."""
    baum = BeautifulSoup(gestaltung, "html.parser")
    for bild in baum.find_all("img"):
        quelle = bild.get("src", "")
        if quelle.lower().startswith("cid:") and quelle[4:] not in vorhanden:
            bild.decompose()
    return str(baum)


def ohne_doppelten_schluss(text: str, signatur_text: str) -> str:
    """Nimmt vom Entwurf den Gruß und den Namen weg, wenn die Signatur damit schon anfängt: „Salem“ vor „Salem Rmeihi“."""
    anfang = [_eng(zeile) for zeile in signatur_text.split("\n")[:4]]
    zeilen = text.rstrip().split("\n")
    while zeilen and (not zeilen[-1].strip() or any(vorn.startswith(_eng(zeilen[-1]).rstrip(",")) for vorn in anfang)):
        zeilen.pop()
    return "\n".join(zeilen)


def haenge_an(text: str, signatur: dict) -> dict:
    """Der Entwurf mit Signatur: gestaltet (html) und als reiner Text. Der Entwurf selbst bleibt reiner Text und wird nie als
    HTML gedeutet."""
    kern = ohne_doppelten_schluss(text, signatur["text"])
    absaetze = "".join(f'<p style="margin: 0 0 12px 0;">{html_.escape(absatz).replace(chr(10), "<br>")}</p>' for absatz in kern.split("\n\n") if absatz.strip())
    return {"html": f'<div style="{SCHRIFT}">{absaetze}</div>{signatur["html"]}', "text": f"{kern}\n\n{signatur['text']}".strip()}
