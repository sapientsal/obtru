"""Erkennt im Gespräch, dass die Person sagt, etwas war falsch, und hält es mit dem Zusammenhang fest (Entscheidung 047).

Das erkennt das Programm an den Worten der Person, nicht die KI. Es gilt nur für Konten in der Testphase. Obtru lernt
daraus nichts von selbst: Die Entwicklung sieht den Fall, stellt ihn nach und korrigiert dann.
"""

import asyncio
import logging
import re

from server.agenten import tuer as agenten
from server.kern.tuer import protokolliere
from server.rueckmeldung import ablage

GEMEINT = re.compile(
    r"\bdas (war|ist) (jetzt )?(falsch|nicht richtig|quatsch|unsinn|blödsinn)\b|\bdas stimmt (so |doch )?nicht\b|\bfalsch verstanden\b|"
    r"\bnicht (richtig )?verstanden\b|\bdu hörst (mir )?nicht zu\b|\bfass dich kürzer\b|\bviel zu lang\b|"
    # zu viel reden, in allen Stellungen: „du redest zu viel“, „dass du zu viel sprichst“, „zu viel gelabert“
    r"\bzu viel (redest|sprichst|laberst|quatschst|geredet|gesprochen|gelabert|text)\b|\b(redest|sprichst|laberst|quatschst) (\w+ ){0,2}zu (viel|lang|lange)\b|"
    # nichts getan, obwohl angekündigt: „du machst nichts“, „es passiert nichts“, „schon wieder nichts“
    r"\bdu (machst|tust) (\w+ ){0,2}nichts\b|\b(es )?passiert (\w+ ){0,2}nichts\b|\bschon wieder (wurde )?(nichts|falsch)\b|\bnichts (wurde |wird )?(geöffnet|gemacht|passiert)\b|"
    r"\bdu (scrollst|klickst|öffnest|machst|antwortest) (\w+ ){0,2}nicht\b|\bwieso (scrollst|klickst|öffnest|machst|antwortest) du\b|"
    r"\bdas wollte ich nicht\b|\bdas habe? ich (so )?nicht (gesagt|gemeint)\b|\bdas meinte ich nicht\b|\bfalsch(e|en|es)? (an)?ge(klickt|drückt|öffnet|macht|schrieben|tippt)\b|"
    r"\b(an)?ge(klickt|drückt|öffnet) hast du (das )?falsch|\brückmeldung\b|\bfeedback\b|\b(als|ein) fehler\b|\bdas nervt\b|\bes heißt nicht\b|\bich meinte\b|"
    r"\bschau dir das (\w+ ){0,2}(später|genauer) (\w+ ){0,2}an\b|"
    # „notiere das Gespräch, damit ich diesen Fehler beheben kann“, „das hat nicht geklappt“, „du machst mich wahnsinnig“
    r"\b(diese[nr]?|den|der|einen|deine?n?) fehler\b|\b(hat|habe?n?) (\w+ ){0,3}nicht (geklappt|funktioniert)\b|\bwahnsinnig\b",
    re.IGNORECASE)
ANWEISUNG = ("Die Person testet dich gerade und sagt dir, wenn etwas falsch war (etwa „Das war falsch“, „Du redest zu viel“, „Ich meinte …“). "
             "Dann sag nur kurz „Notiert.“ und, wenn sie gleich sagt, was sie stattdessen wollte, tu das. Rechtfertige dich nicht, entschuldige dich "
             "nicht lang und erklär nicht, warum es passiert ist.")
VERLAUF_HOECHSTENS = 8
log = logging.getLogger(__name__)


def gemeint(satz: str) -> bool:
    """Ob die Person gerade sagt, dass etwas falsch war."""
    return bool(GEMEINT.search(satz))


def baue_ausschnitt(verlauf: list[dict], laeufe: list[dict]) -> dict:
    """Was die Entwicklung braucht, um den Fall nachzustellen: die letzten Sätze beider Seiten und was die Agenten zuletzt taten."""
    return {"gespraech": [{"wer": "person" if e["role"] == "user" else "obtru", "text": str(e["content"])[:600]} for e in verlauf[-VERLAUF_HOECHSTENS:]],
            "agenten": [{"agent": l["agent"], "aufgabe": l["aufgabe"][:300], "status": l["status"], "schritt": (l.get("schritt") or "")[:200],
                         "ergebnis": (l.get("ergebnis") or "")[:300], "fehler": (l.get("fehler") or "")[:200]} for l in laeufe[:6]]}


def als_text(konto: dict) -> str:
    """Für die Anweisung an den Gesprächskopf: nur in der Testphase."""
    return ANWEISUNG if ablage.in_testphase(konto) else ""


async def aus_gespraech(konto: dict, satz: str, verlauf: list[dict]) -> bool:
    """Hält eine Rückmeldung fest, wenn die Person eine gibt und in der Testphase ist. Stört das Gespräch nie."""
    if not gemeint(satz):
        return False
    try:
        if not await asyncio.to_thread(ablage.in_testphase, konto):
            return False
        laeufe = await asyncio.to_thread(agenten.letzte_laeufe, konto, 6)
        await asyncio.to_thread(ablage.speichere, konto, satz, baue_ausschnitt(verlauf, laeufe))
        await asyncio.to_thread(protokolliere, konto["firma_id"], "rueckmeldung", "notiert", konto["id"])
        return True
    except Exception:
        log.exception("Rückmeldung ließ sich nicht festhalten")
        return False
