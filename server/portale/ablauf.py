"""Verbinden, fragen, abmelden: was rund um ein Portal geschieht.

Die Anmeldung liegt verschlüsselt bei den Verbindungen der Person. Jede
Frage läuft im Hintergrund in einem eigenen Browser. Was sie zeigt, steht
danach unter Heute. Das letzte Bildschirmfoto bleibt nur im Speicher.
"""

import asyncio
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from server.anbindungen import tuer as anbindungen
from server.kern.tuer import berechne_kosten, buche_verbrauch, protokolliere
from server.portale import ablage, anmelden, browser, lesen, pin, stand
from server.portale.live import Live
from server.portale.browser import PortalFehler


@dataclass(frozen=True)
class Portal:
    id: str
    adapter: str
    name: str
    beispiel: str        # eine Beispiel-Adresse für die Login-Seite, nur als Hilfe beim Eintragen


PORTALE = {
    "accountable": Portal("accountable", "portal_accountable", "Accountable", "https://…accountable…/login"),
    "crm": Portal("crm", "portal_crm", "CRM", "https://crm.eure-firma.de/login"),
}
BILDER_HOECHSTENS = 20
_bilder: OrderedDict[UUID, bytes] = OrderedDict()
_live: dict[tuple, Live] = {}               # das laufende oder letzte Einloggen mit Live-Ansicht, je Person und Portal
_fehlbilder: dict[tuple, bytes] = {}         # wie die Login-Seite nach einem gescheiterten Versuch aussah, je Person und Portal
_laufend: set[asyncio.Task] = set()


def heute() -> date:
    return datetime.now(ZoneInfo("Europe/Berlin")).date()


def pruefe_adresse(adresse: str) -> str:
    adresse = adresse.strip()
    if not adresse.startswith("https://") or browser.bereich(adresse).count(".") < 1:
        raise ValueError("Bitte die vollständige Adresse der Login-Seite eintragen, sie beginnt mit https://")
    return adresse[:500]


ARTEN = ("passwort", "name_pin")


def starte_anmeldung(konto: dict, portal: Portal, adresse: str, benutzer: str, passwort: str, art: str = "passwort") -> Live:
    """Startet das Einloggen im Hintergrund mit Live-Ansicht. Den Stand zeigt live(konto, portal)."""
    adresse = pruefe_adresse(adresse)
    if not benutzer.strip() or not passwort:
        raise ValueError("E-Mail-Adresse und Passwort fehlen")
    alt = _live.get((konto["id"], portal.id))
    if alt is not None:
        alt.abbruch.set()
    ansicht = _live[(konto["id"], portal.id)] = Live()

    async def im_hintergrund() -> None:
        try:
            await verbinde(konto, portal, adresse, benutzer, passwort, ansicht, art)
            ansicht.zustand, ansicht.meldung = "fertig", f"Angemeldet. Frag mich jetzt etwas aus {portal.name}."
        except (PortalFehler, ValueError) as fehler:
            ansicht.zustand, ansicht.meldung = "fehler", str(fehler)
        except Exception:
            ansicht.zustand, ansicht.meldung = "fehler", f"Beim Anmelden bei {portal.name} ging etwas schief."

    aufgabe = asyncio.get_running_loop().create_task(im_hintergrund())
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)
    return ansicht


def live(konto: dict, portal: Portal) -> Live | None:
    return _live.get((konto["id"], portal.id))


async def verbinde(konto: dict, portal: Portal, adresse: str, benutzer: str, passwort: str, ansicht: Live | None = None,
                   art: str = "passwort") -> None:
    """Meldet sich an und merkt sich die Anmeldung. Passwort oder PIN werden danach vergessen.

    art: "passwort" (E-Mail und Passwort) oder "name_pin" (einen Namen auf der Login-Seite antippen, dann die PIN).
    """
    adresse = pruefe_adresse(adresse)
    if art not in ARTEN:
        raise ValueError("Diese Art der Anmeldung kennt Obtru nicht")
    if not benutzer.strip() or not passwort:
        raise ValueError("Name und PIN fehlen" if art == "name_pin" else "E-Mail-Adresse und Passwort fehlen")
    _fehlbilder.pop((konto["id"], portal.id), None)
    try:
        melde_an = pin.melde_an if art == "name_pin" else anmelden.melde_an
        ergebnis = await melde_an(adresse, benutzer.strip(), passwort, ansicht)
    except PortalFehler as fehler:
        if fehler.bild:
            _fehlbilder[(konto["id"], portal.id)] = fehler.bild
        await asyncio.to_thread(protokolliere, konto["firma_id"], "portale", "anmeldung_gescheitert", konto["id"],
                                einzelheiten={"portal": portal.id, "meldung": str(fehler)})
        raise
    bereiche = set(ergebnis["bereiche"])
    start = ergebnis["nach_dem_login"] if browser.erlaubt_in(ergebnis["nach_dem_login"], bereiche) else adresse
    await asyncio.to_thread(anbindungen.speichere_verbindung, konto, portal.adapter, portal.name, benutzer.strip(),
                            {"anmelde_adresse": adresse, "adresse": start, "zustand": ergebnis["zustand"], "bereiche": sorted(bereiche),
                             "art": art})
    await asyncio.to_thread(protokolliere, konto["firma_id"], "portale", "angemeldet", konto["id"], einzelheiten={"portal": portal.id})


def melde_ab(konto: dict, portal: Portal) -> bool:
    """Löscht die gespeicherte Anmeldung und alles, was Obtru über das Portal gelernt hat."""
    getrennt = anbindungen.trenne_verbindung(konto, portal.adapter)
    ablage.vergiss_alles(konto, portal.id)
    if getrennt:
        protokolliere(konto["firma_id"], "portale", "abgemeldet", konto["id"], einzelheiten={"portal": portal.id})
    return getrennt


def verbunden(konto: dict) -> list[Portal]:
    stand = anbindungen.verbindungen(konto)
    return [portal for portal in PORTALE.values() if portal.adapter in stand]


def frage(konto: dict, portal: Portal, frage_: str, danach: Callable[[dict], None] | None = None) -> UUID:
    """Startet eine Frage im Hintergrund. danach(anfrage) wird gerufen, wenn sie fertig ist (auch bei Fehler)."""
    if anbindungen.verbindungs_marken(konto, portal.adapter) is None:
        raise LookupError(f"{portal.name} ist nicht verbunden")
    anfrage_id = ablage.lege_anfrage_an(konto, portal.id, frage_)
    aufgabe = asyncio.get_running_loop().create_task(_beantworte(konto, portal, anfrage_id, frage_, danach))
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)
    return anfrage_id


async def _beantworte(konto: dict, portal: Portal, anfrage_id: UUID, frage_: str, danach) -> None:
    sitzung = await asyncio.to_thread(anbindungen.verbindungs_marken, konto, portal.adapter)
    veraendert: list[str] = []

    def merke(adresse: str, titel: str, inhalt: str, ueberschriften: list[str]) -> None:
        if ablage.merke_seite(konto, portal.id, adresse, titel, inhalt, ablage.fingerabdruck(ueberschriften)):
            veraendert.append(titel or adresse)

    def vergiss(adresse: str) -> None:
        ablage.vergiss_seite(konto, portal.id, adresse)
        veraendert.append(adresse)

    staende = await asyncio.to_thread(ablage.staende, konto, portal.id)
    if staende:                                         # erst im zuletzt abgeholten Stand nachsehen: das geht in Sekunden
        await asyncio.to_thread(ablage.melde_schritt, konto, anfrage_id, "Schaue im letzten Stand nach …")
        try:
            schnell, kosten = await stand.beantworte(staende, frage_, konto["name"], portal.name, heute())
        except Exception:
            schnell, kosten = None, None
        if schnell is not None:
            await asyncio.to_thread(_schliesse, konto, portal, anfrage_id,
                                    {"antwort": f"{schnell['antwort']} (Stand {schnell['stand_von']} Uhr)", "quelle": schnell["quelle"]}, [kosten])
            return await _danach(konto, anfrage_id, danach)
    try:
        ergebnis = await lesen.beantworte(sitzung, frage_, konto["name"], portal.name, await asyncio.to_thread(ablage.karte, konto, portal.id),
                                          heute(), lambda text: ablage.melde_schritt(konto, anfrage_id, text), merke, vergiss)
    except PortalFehler as fehler:
        await asyncio.to_thread(_schliesse, konto, portal, anfrage_id, {"fehler": str(fehler)}, [])
    except Exception:
        await asyncio.to_thread(_schliesse, konto, portal, anfrage_id, {"fehler": f"Beim Lesen in {portal.name} ging etwas schief"}, [])
    else:
        if ergebnis["bild"]:
            _bilder[anfrage_id] = ergebnis["bild"]
            while len(_bilder) > BILDER_HOECHSTENS:
                _bilder.popitem(last=False)
        await asyncio.to_thread(anbindungen.setze_verbindungs_marken, konto, portal.adapter, {**sitzung, "zustand": ergebnis["zustand"]})
        hinweis = f" Übrigens: {portal.name} hat sich verändert, ich habe mich angepasst." if veraendert else ""
        await asyncio.to_thread(_schliesse, konto, portal, anfrage_id,
                                {"antwort": ergebnis["antwort"] + hinweis, "quelle": ergebnis["quelle"]}, ergebnis["verbrauch"])
    await _danach(konto, anfrage_id, danach)


async def _danach(konto: dict, anfrage_id: UUID, danach) -> None:
    if danach is not None:
        erledigt = next((a for a in await asyncio.to_thread(ablage.anfragen, konto) if a["id"] == anfrage_id), None)
        if erledigt:
            danach(erledigt)


def _schliesse(konto: dict, portal: Portal, anfrage_id: UUID, ergebnis: dict, verbrauch: list[dict]) -> None:
    ablage.schliesse_anfrage(konto, anfrage_id, **ergebnis)
    summe = sum(berechne_kosten({"denken": einzeln, "sprechen": {}})["summe"] for einzeln in verbrauch)
    anbindungen.melde_verbindung(konto, portal.adapter, fehler=ergebnis.get("fehler", "") if "neu sehen" in ergebnis.get("fehler", "") else "",
                                 abgerufen=True)
    protokolliere(konto["firma_id"], "portale", "gelesen" if "antwort" in ergebnis else "nicht_gelesen", konto["id"], kosten_mikro=summe,
                  einzelheiten={"portal": portal.id, "anfrage": str(anfrage_id), "quelle": ergebnis.get("quelle", ""),
                                "fehler": ergebnis.get("fehler", ""), "schritte": len(verbrauch)})
    if verbrauch:
        buche_verbrauch(konto["firma_id"], ki_aufrufe=len(verbrauch), kosten_mikro=summe)


def bild(anfrage_id: UUID) -> bytes | None:
    return _bilder.get(anfrage_id)


def fehlbild(konto: dict, portal: Portal) -> bytes | None:
    return _fehlbilder.get((konto["id"], portal.id))
