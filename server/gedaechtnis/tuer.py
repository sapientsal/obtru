"""Die Tür des Gedächtnisses."""

from server.gedaechtnis import ablage, kennenlernen, lernen
from server.gedaechtnis.ablage import als_text
from server.gedaechtnis.hintergrund import starte_lernen
from server.gedaechtnis.kennenlernen import EROEFFNUNG
from server.gedaechtnis.wege import router

__all__ = ["EROEFFNUNG", "als_text", "halte_fuer_firma_fest", "kennenlern_auftrag", "router", "starte_lernen", "ueberblick", "wartet_text"]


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
