"""Der Hörtest: Wie verständlich spricht Obtru? Gemessen statt geraten.

Obtru macht schwierige Sätze sprechbar (Zahlen, Beträge, Marken), lässt die Stimme sie sprechen und einen neutralen
Zuhörer mitschreiben. Verglichen wird, was gemeint war, mit dem, was ankam; Zahlen und Schreibweisen werden dafür auf
beiden Seiten gleich umgeformt, damit „27.800 €“ und „siebenundzwanzigtausendachthundert Euro“ als gleich gelten.
So lassen sich die Stimmenmodelle und jede Änderung an der Aussprache vergleichen.
"""

import asyncio
import re
from difflib import SequenceMatcher

from server.anbieter import tuer as anbieter
from server.sprache import aussprache
from server.sprache.sprechbar import sprechbar

SAETZE = [
    "In KW 48 kamen 495 BYD Seal U ab 27.800 €.",
    "Am 29.11. um 14:30 Uhr rufe ich Jan Lehner von Allcars an.",
    "Der Opel Corsa hat 18.000 km, EZ 2025, und kostet 11.300 €.",
    "2trde schickt diese Woche 15 Frontera, davon 7 als Edition.",
    "Die Marge liegt bei 4,5 % und der Plug-in-Hybrid hat 115 kW.",
    "Bitte leg mir die 23 Mails an die Händler zum Senden hin.",
]
HOECHSTENS = 10


def _woerter(text: str, woerter: dict[str, str]) -> list[str]:
    gleich = sprechbar(text, woerter).lower().replace("ß", "ss")
    return re.findall(r"[a-zäöü0-9]+", gleich)


def bewerte(gemeint: str, gehoert: str, woerter: dict[str, str]) -> dict:
    """Trefferquote (0–100) und die Wörter, die nicht ankamen."""
    soll, ist = _woerter(gemeint, woerter), _woerter(gehoert, woerter)
    treffer = round(SequenceMatcher(None, "".join(soll), "".join(ist)).ratio() * 100)
    fehlt = [w for w in dict.fromkeys(soll) if w not in ist and len(w) > 2]
    return {"treffer": treffer, "fehlt": fehlt[:8]}


async def pruefe(konto: dict, saetze: list[str] | None = None, modell: str | None = None) -> dict:
    woerter = await asyncio.to_thread(aussprache.woerterbuch, konto)
    ergebnisse = []
    for satz in [s.strip() for s in (saetze or SAETZE) if s.strip()][:HOECHSTENS]:
        gesprochen = sprechbar(satz, woerter)
        gehoert = await anbieter.sprich_und_hoere(gesprochen, modell=modell)
        ergebnisse.append({"satz": satz, "gesprochen": gesprochen, "gehoert": gehoert, **bewerte(satz, gehoert, woerter)})
    mittel = round(sum(e["treffer"] for e in ergebnisse) / len(ergebnisse)) if ergebnisse else 0
    return {"modell": modell or "standard", "mittel": mittel, "saetze": ergebnisse}
