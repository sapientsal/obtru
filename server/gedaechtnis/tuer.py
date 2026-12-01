"""Die Tür des Gedächtnisses."""

from server.gedaechtnis import ablage, chronik, kennenlernen, lernen, pruefen
from server.gedaechtnis.hintergrund import starte_lernen
from server.gedaechtnis.kennenlernen import EROEFFNUNG
from server.gedaechtnis.lektionen import merke as merke_korrektur
from server.gedaechtnis.lektionen import nachts as werte_korrekturen_aus
from server.gedaechtnis.pruefen import briefing
from server.gedaechtnis.pruefsatz import setze_gespraechsauftrag
from server.gedaechtnis.wege import router

__all__ = ["EROEFFNUNG", "als_text", "briefing", "raeume_auf", "halte_fuer_firma_fest", "kennenlern_auftrag", "lektionen", "merke_korrektur", "router", "setze_gespraechsauftrag", "starte_lernen",
           "ueberblick", "wartet_text", "werte_korrekturen_aus"]


async def raeume_auf(konto: dict) -> dict:
    """Der nächtliche Lauf: das Gedächtnis prüfen (nur Vorschläge, nichts ändern) und am Monatsanfang die Chronik schreiben."""
    ergebnis = await pruefen.nachts(konto)
    return {**ergebnis, "chronik": await chronik.nachts(konto)}


def als_text(konto: dict) -> str:
    """Das Gedächtnis für den Gesprächskopf, dazu die Fragen, die Obtru heute zum Aufräumen stellt."""
    return "\n\n".join(teil for teil in (ablage.als_text(konto), pruefen.als_text(konto)) if teil)


def lektionen(konto: dict) -> list[str]:
    """Was Obtru aus den Korrekturen dieser Person gelernt hat, für alle, die für sie schreiben oder planen."""
    return [e["text"] for e in ablage.liste(konto)["ich"] if e["art"] == "lektion"]


def kennenlern_auftrag(konto: dict) -> str:
    """Die Zusatz-Anweisung für ein Kennenlern-Gespräch mit diesem Konto."""
    return kennenlernen.auftrag(konto["name"], ablage.liste(konto)["ich"])


def halte_fuer_firma_fest(konto: dict, art: str, text: str, herkunft: str, beschlossen: bool) -> bool:
    """Legt Firmenwissen an. Ist es beschlossen und gehört das Konto zur Leitung, gilt es sofort.

    Sonst bleibt es ein Vorschlag, den die Leitung bestätigt. Gibt zurück, ob ein Eintrag entstand.
    """
    nummer = ablage.lege_an(konto, "firma", art, text, herkunft, quelle=lernen.quelle_fuer(herkunft))
    if nummer is None:
        return False
    if beschlossen:
        ablage.entscheide(konto, nummer, True)      # tut nichts, wenn das Konto nicht zur Leitung gehört
    return True


def wartet_text(konto: dict) -> str:
    """Für den Gesprächskopf: Vorschläge für die Firma, über die dieses Konto entscheiden kann."""
    if not ablage.ist_leitung(konto):
        return ""
    return "\n".join(f"- Vorschlag für die Firma: {eintrag['text']}" for eintrag in ablage.liste(konto)["vorschlaege"][:10])


def ueberblick(konto: dict) -> list[dict]:
    """Für das Mitdenken: was dieses Konto im Gedächtnis sieht, mit Art und Datum. Vorschläge sind gekennzeichnet."""
    eintraege = ablage.liste(konto)
    return [{"bereich": e["bereich"], "art": e["art"], "text": e["text"], "seit": e["gilt_seit"].date().isoformat(),
             "zuletzt_bestaetigt": e["bestaetigt_am"].date().isoformat(), "nur_vorschlag": e["status"] == "vorschlag"}
            for e in eintraege["ich"] + eintraege["firma"] + (eintraege["vorschlaege"] if ablage.ist_leitung(konto) else [])]
