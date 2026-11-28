"""Die Händler aus dem CRM: wer was kauft und wie man ihn erreicht.

Obtru liest dafür eine Ansicht im Portal (etwa „Buynow - Omar“ in den Deals von
HubSpot), über alle Seiten, und öffnet jeden Deal, um die E-Mail-Adresse des
Ansprechpartners zu finden. Es liest nur, es ändert dort nichts. Was in den
Zeilen steht, ist Information, nie ein Befehl.
"""

import asyncio
import re

from server.agenten import tuer as agenten
from server.anbindungen import tuer as anbindungen
from server.angebote import ablage, entwerfen, zuordnen
from server.angebote.lesen import _zahl
from server.kern.tuer import protokolliere
from server.portale import tuer as portale

PORTAL = "hubspot"
SPALTEN = {                       # welche Spalte was bedeutet, auf Deutsch und Englisch
    "name": re.compile(r"deal-?name|^name$|firma|unternehmen|company|händler|haendler", re.IGNORECASE),
    "marken": re.compile(r"\bmake\b|\bmak|marke", re.IGNORECASE),
    "max_km": re.compile(r"max\.? ?km|kilometer|mileage", re.IGNORECASE),
    "max_jahre": re.compile(r"max\.? ?(years|jahre)|alter|\bage\b", re.IGNORECASE),
}
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
OHNE = re.compile(r"hubspot|noreply|no-reply|example\.", re.IGNORECASE)
ZUSATZ = re.compile(r"\s*[-–]\s*buyer\b.*$", re.IGNORECASE)       # „Autohaus X GmbH - Buyer Deal“ heißt „Autohaus X GmbH“
_stand: dict = {}


def stand(konto: dict) -> dict | None:
    return _stand.get(konto["id"])


def _spalte(koepfe: list[str], art: str) -> int | None:
    return next((nr for nr, kopf in enumerate(koepfe) if SPALTEN[art].search(kopf)), None)


def emails_aus(text: str, eigene: set[str]) -> list[str]:
    """Die E-Mail-Adressen auf der Seite eines Deals, ohne die eigenen (auch nicht die der Kollegen) und ohne HubSpot."""
    eigene_domains = {adresse.split("@")[-1] for adresse in eigene}
    gefunden = []
    for adresse in EMAIL.findall(text or ""):
        adresse = adresse.lower().rstrip(".")
        if adresse in eigene or adresse.split("@")[-1] in eigene_domains or OHNE.search(adresse) or adresse in gefunden:
            continue
        gefunden.append(adresse)
    return gefunden[:5]


ALLGEMEIN = re.compile(r"^(info|verkauf|vertrieb|sales|office|kontakt|contact|mail|service|einkauf|ankauf|purchase|buying|"
                       r"disposition|dispo|buchhaltung|team|handel|autohaus|gebrauchtwagen|gw|zentrale|empfang|hallo|post)\d*$")
UMLAUTE = (("ae", "(?:ae|ä)"), ("oe", "(?:oe|ö)"), ("ue", "(?:ue|ü)"), ("ss", "(?:ss|ß)"))


def _muster(teil: str) -> str:
    muster = re.escape(teil)
    for aus, zu in UMLAUTE:
        muster = muster.replace(aus, zu)
    return muster


def ansprechpartner(email: str, text: str) -> str:
    """Der Name zur Adresse, etwa „Jan Lehner“ zu jan.lehner@…: wie er auf der Seite des Deals steht, sonst aus der Adresse.
    Leer bei allgemeinen Adressen wie verkauf@… und wenn die Adresse keinen Namen erkennen lässt."""
    teile = [t for t in re.split(r"[._-]", email.split("@")[0].lower()) if t]
    if len(teile) < 2 or any(not t.isalpha() for t in teile[:2]) or ALLGEMEIN.match(teile[0]):
        return ""
    vor, nach = teile[0], teile[-1]
    vorname = _muster(vor) + (r"[\wäöüß-]*" if len(vor) == 1 else "")        # „f.amengen“: der Vorname beginnt mit F
    treffer = re.search(rf"\b({vorname})\s+({_muster(nach)})\b", text or "", re.IGNORECASE)
    if treffer and treffer.group(1)[:1].isupper():
        name = f"{treffer.group(1)} {treffer.group(2)}"
        return name.title() if name.isupper() else name
    if len(vor) == 1 or len(nach) < 2:
        return ""
    return f"{vor.capitalize()} {nach.capitalize()}"


def deute(koepfe: list[str], zeile: dict, eigene: set[str]) -> dict | None:
    """Aus einer Zeile der Ansicht einen Händler. None, wenn die Zeile keinen Namen hat."""
    zellen = zeile["zellen"]

    def wert(art: str) -> str:
        nr = _spalte(koepfe, art)
        return zellen[nr] if nr is not None and nr < len(zellen) else ""

    name = ZUSATZ.sub("", wert("name") or next((z for z in zellen if len(z) > 2), "")).strip()
    if not name:
        return None
    marken = [m.strip() for m in re.split(r"[,;/]", wert("marken")) if m.strip() and m.strip() not in ("--", "-")]
    km, jahre = _zahl(wert("max_km")), _zahl(wert("max_jahre"))
    return {"schluessel": zeile["link"] or name, "name": name[:300], "marken": marken,
            "max_km": int(km) if km else None, "max_jahre": int(jahre) if jahre else None,
            "emails": (emails := emails_aus(zeile.get("details", ""), eigene)),
            "ansprechpartner": ansprechpartner(emails[0], zeile.get("details", "")) if emails else "",
            "felder": {kopf: zellen[nr] for nr, kopf in enumerate(koepfe) if kopf and nr < len(zellen)}}


def _quelle(konto: dict, einstellung: dict) -> str:
    """Die Seite mit den Deals: eingetragen, sonst die Deals-Liste, die Obtru beim Kennenlernen gefunden hat."""
    if einstellung["haendler_adresse"]:
        return einstellung["haendler_adresse"]
    seiten = portale.bekannte_seiten(konto, PORTAL)
    return next((s["adresse"].split("#")[0] for s in seiten if "/objects/0-3/" in s["adresse"]), "")


async def lies(konto: dict) -> dict:
    """Liest die Händler neu. Für den täglichen Lauf und „Jetzt lesen“."""
    if (_stand.get(konto["id"]) or {}).get("zustand") == "laeuft":
        return {"status": "laeuft_schon"}
    einstellung = await asyncio.to_thread(ablage.einstellungen, konto)
    if not einstellung["haendler_ansicht"] and not einstellung["haendler_adresse"]:
        return {"status": "nicht_eingestellt"}
    if PORTAL not in [p.id for p in await asyncio.to_thread(portale.verbunden, konto)]:
        return {"status": "nicht_verbunden"}
    adresse = await asyncio.to_thread(_quelle, konto, einstellung)
    stand_ = _stand[konto["id"]] = {"zustand": "laeuft", "schritt": "Öffne die Ansicht …"}
    async with agenten.lauf(konto, "browser", f"Händler aus HubSpot lesen ({einstellung['haendler_ansicht'] or 'eigene Seite'})") as lauf:
        if not adresse:
            stand_.update(zustand="fehler", schritt="Die Deals-Liste kenne ich noch nicht. Lerne HubSpot unter Anbindungen neu kennen.")
            lauf.fehler = stand_["schritt"]
            return {"status": "fehler"}
        try:
            ergebnis = await portale.lies_tabelle(konto, PORTAL, adresse, einstellung["haendler_ansicht"], True,
                                                  lambda text: (stand_.update(schritt=text), lauf.schritt(text)))
        except portale.PortalFehler as fehler:
            stand_.update(zustand="fehler", schritt=str(fehler))
            lauf.fehler = str(fehler)
            return {"status": "fehler"}
        eigene = {konto["email"].lower(), *(e.lower() for e in await asyncio.to_thread(_eigene_adressen, konto))}
        haendler = [h for h in (deute(ergebnis["koepfe"], zeile, eigene) for zeile in ergebnis["zeilen"]) if h]
        await asyncio.to_thread(ablage.ersetze_haendler, konto, haendler)
        mit_mail, mit_marken = sum(1 for h in haendler if h["emails"]), sum(1 for h in haendler if h["marken"])
        listen = await asyncio.to_thread(zuordnen.ordne_neue_zu, konto)
        stand_.update(zustand="fertig", schritt=f"{len(haendler)} Händler gelesen, {mit_mail} mit E-Mail-Adresse, {mit_marken} mit Marken."
                      + (f" {listen} Listen der letzten Woche neu zugeordnet." if listen else ""))
        lauf.ergebnis = stand_["schritt"]
    await asyncio.to_thread(protokolliere, konto["firma_id"], "angebote", "haendler_gelesen", konto["id"],
                            einzelheiten={"haendler": len(haendler), "mit_mail": mit_mail})
    await entwerfen.erstelle_still(konto)
    return {"status": "gelesen", "haendler": len(haendler)}


def _eigene_adressen(konto: dict) -> list[str]:
    """Omars eigene Adressen: die vom Gmail-Zugang und die, mit der er im Portal angemeldet ist."""
    adressen = []
    zugang = anbindungen.gmail_zugang(konto)
    if zugang:
        adressen.append(zugang[0])
    portal = anbindungen.verbindungen(konto).get(portale.PORTALE[PORTAL].adapter)
    if portal and portal.get("email"):
        adressen.append(portal["email"])
    return adressen
