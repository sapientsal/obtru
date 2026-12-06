"""Die Tür für Mails und Termine."""

from server.post.briefing import briefing
from server.anbindungen import tuer as anbindungen
from server.post import ablage, entwuerfe, faecher, gmailfach, google_termine, senden
from server.post.geplant import sende_faellige as sende_geplante
from server.post.google_termine import gleiche_ab as gleiche_google_ab
from server.post.google_termine import starte as starte_google_abgleich
from server.post.abruf import ADAPTER, rufe_ab, starte_abruf
from server.post.entwerfen import starte_aus_gespraech as starte_entwuerfe_aus_gespraech
from server.post.senden import sende as sende_entwurf
from server.post.suche import lage as postfach_lage
from server.post.suche import lies as lies_mail
from server.post.suche import ohne_lesen as postfach_ohne_lesen
from server.post.suche import suche as suche_mails
from server.post.ueberblick import als_text
from server.post.ueberblick import fuer as ueberblick
from server.post.wege import router

__all__ = ["briefing", "als_text", "entwirf", "lies_mail", "postfach_lage", "postfach_ohne_lesen", "suche_mails", "gleiche_google_ab", "kontakte", "starte_google_abgleich", "termine", "bei_trennen", "router", "rufe_ab", "sende_entwurf", "sende_geplante", "starte_abruf", "starte_entwuerfe_aus_gespraech",
           "ueberblick", "verbunden", "verwirf_entwuerfe"]


def bei_trennen(konto: dict, adapter: str, verbindung_id=None) -> None:
    """Wird ein Postfach getrennt (oder bei Gmail das Lesen ausgeschaltet), verschwindet alles, was daraus gelesen wurde.
    Offene Entwürfe, die aus diesem Postfach hinausgehen sollten, werden verworfen, samt ihrer Freigabe."""
    dienst = gmailfach.ADAPTER if adapter == "gmail_postfach" else adapter
    if dienst not in (ADAPTER, gmailfach.ADAPTER, google_termine.ADAPTER) or verbindung_id is None:
        return
    if dienst == google_termine.ADAPTER:
        ablage.ersetze_termine(konto, [], verbindung_id)
        ablage.ersetze_termine(konto, [])               # Älteres ohne Eintrag
        return
    fach = anbindungen.postfach(konto, verbindung_id)
    haupt = bool(fach) and fach["fach"] == ""
    for entwurf in entwuerfe.liste(konto):
        eigenes = faecher.fuer_entwurf(konto, entwurf)
        if eigenes is not None and eigenes["id"] == verbindung_id:
            senden.verwirf(konto, entwurf["id"])
    ablage.loesche_postfach(konto, verbindung_id, dienst, haupt)


def termine(konto: dict, von, tage: int = 1) -> list[dict]:
    """Die Termine aus dem verbundenen Kalender ab einem Tag (deutsche Zeit, ohne Zeitzone gespeichert)."""
    return ablage.termine(konto, von, tage)


def kontakte(konto: dict) -> list[dict]:
    """Menschen aus dem eigenen Postfach: Name und Adresse."""
    return entwuerfe.kontakte(konto)


def verbunden(konto: dict) -> bool:
    return bool(faecher.alle(konto))


def entwirf(konto: dict, anlass: str, mail_id=None, an: list[str] | None = None, an_name: str = "", art: str = "antwort"):
    """Lässt einen Entwurf schreiben, der danach unter „Heute“ auf das Ja wartet: eine Antwort auf mail_id oder eine neue
    Mail an die Adressen. Gibt die Nummer des Entwurfs zurück. Wirft LookupError, wenn es die Mail nicht mehr gibt. Braucht
    laufende Server-Arbeit. Gesendet wird hier nichts."""
    from server.post import entwerfen
    if art != "nachfassen":
        entwerfen.ersetze_bisherige(konto, mail_id, an or [], an_name)        # derselbe Empfänger noch einmal: der neue Entwurf ersetzt den alten
    nummer = entwerfen.bereite_vor(konto, anlass, mail_id, an, an_name, "nachfassen" if art == "nachfassen" else "antwort")
    entwerfen.starte_schreiben(konto, nummer)
    return nummer


def verwirf_entwuerfe(konto: dict, an_name: str = "") -> list[str]:
    """Verwirft auf Wunsch der Person Entwürfe an einen Empfänger (ohne Namen den einzigen, der da liegt). Gibt zurück, an wen sie gingen."""
    from server.post import entwerfen
    return entwerfen.verwirf_auf_wunsch(konto, an_name)
