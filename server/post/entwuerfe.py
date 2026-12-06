"""Mail-Entwürfe speichern, ändern und abschließen. Einen Entwurf sieht nur die Person, für die er entstand."""

import re
from uuid import UUID

from psycopg.types.json import Jsonb

from server.kern.tuer import firmen_verbindung
from server.post import dateien

EMAIL = re.compile(r"[^@\s,;<>]+@[^@\s,;<>]+\.[A-Za-z]{2,}")
PLATZHALTER = "[Bitte ergänzen"
MAX_TEXT = 8000
_SPALTEN = ("id, status, anlass, bezug_mail_id, bezug_fremd_id, an, an_name, betreff, text, entwurf_ki, offene_punkte, "
            "freigabe_id, fehler, erstellt_am, gesendet_am, im_blick, vorgang_id, verbindung_id, senden_am")


def gueltige_adressen(adressen: list[str]) -> list[str]:
    """Nur echte Mail-Adressen, klein geschrieben, ohne Doppelte."""
    gesehen: list[str] = []
    for adresse in adressen:
        adresse = str(adresse).strip().lower()
        if EMAIL.fullmatch(adresse) and adresse not in gesehen:
            gesehen.append(adresse)
    return gesehen[:20]


def lege_an(konto: dict, anlass: str, bezug: dict | None, an: list[str], an_name: str, im_blick: bool = False,
            verbindung_id: UUID | None = None) -> UUID:
    """Legt einen Entwurf an, der gerade geschrieben wird. bezug ist die Mail, auf die geantwortet wird; dann geht die Antwort
    aus deren Postfach hinaus. verbindung_id: aus welchem Postfach eine neue Mail gehen soll."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "INSERT INTO post_entwuerfe (firma_id, konto_id, anlass, bezug_mail_id, bezug_fremd_id, an, an_name, im_blick, verbindung_id) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
            (konto["firma_id"], konto["id"], anlass.strip()[:600], bezug["id"] if bezug else None,
             bezug["fremd_id"] if bezug else "", Jsonb(gueltige_adressen(an)), an_name.strip()[:120], im_blick,
             (bezug or {}).get("verbindung_id") or verbindung_id)).fetchone()["id"]


def setze_postfach(konto: dict, entwurf_id: UUID, verbindung_id: UUID) -> bool:
    """Wählt das Postfach, aus dem eine neue Mail hinausgeht. Bei einer Antwort steht es fest: das der ursprünglichen Mail."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("UPDATE post_entwuerfe SET verbindung_id = %s WHERE id = %s AND konto_id = %s AND bezug_fremd_id = '' "
                                  "AND status IN ('wird_geschrieben', 'offen', 'fehler')", (verbindung_id, entwurf_id, konto["id"])).rowcount == 1


def hole(konto: dict, entwurf_id: UUID) -> dict | None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(f"SELECT {_SPALTEN} FROM post_entwuerfe WHERE id = %s AND konto_id = %s",
                                  (entwurf_id, konto["id"])).fetchone()


def liste(konto: dict) -> list[dict]:
    """Was noch nicht abgeschlossen ist: in Arbeit, wartend auf das Ja, oder beim Senden gescheitert."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            f"SELECT {_SPALTEN} FROM post_entwuerfe WHERE konto_id = %s AND status IN ('wird_geschrieben', 'offen', 'fehler') "
            "ORDER BY erstellt_am", (konto["id"],)).fetchall()


def ist_fertig(konto: dict, entwurf_id: UUID, betreff: str, text: str, offene_punkte: list[str]) -> bool:
    """Der Arbeitskopf ist fertig: Text eintragen, ab jetzt wartet der Entwurf auf das Ja."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "UPDATE post_entwuerfe SET status = 'offen', betreff = %s, text = %s, entwurf_ki = %s, offene_punkte = %s "
            "WHERE id = %s AND konto_id = %s AND status = 'wird_geschrieben' RETURNING id",
            (betreff[:300], text[:MAX_TEXT], text[:MAX_TEXT], Jsonb([str(p)[:200] for p in offene_punkte[:5]]), entwurf_id, konto["id"]),
        ).fetchone() is not None


def gehoert_zu(konto: dict, entwurf_id: UUID, vorgang_id: UUID) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE post_entwuerfe SET vorgang_id = %s WHERE id = %s AND konto_id = %s", (vorgang_id, entwurf_id, konto["id"]))


def setze_freigabe(konto: dict, entwurf_id: UUID, freigabe_id: UUID) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE post_entwuerfe SET freigabe_id = %s WHERE id = %s AND konto_id = %s", (freigabe_id, entwurf_id, konto["id"]))


def aendere(konto: dict, entwurf_id: UUID, aenderungen: dict) -> bool:
    """Ändert an, betreff, text oder im_blick, solange der Entwurf nicht gesendet ist."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        entwurf = verbindung.execute(f"SELECT {_SPALTEN} FROM post_entwuerfe WHERE id = %s AND konto_id = %s AND status IN ('offen', 'fehler') "
                                     "FOR UPDATE", (entwurf_id, konto["id"])).fetchone()
        if entwurf is None:
            return False
        an = gueltige_adressen(aenderungen["an"]) if "an" in aenderungen else entwurf["an"]
        betreff = " ".join(str(aenderungen.get("betreff", entwurf["betreff"])).split())[:300]
        text = str(aenderungen.get("text", entwurf["text"])).strip()
        if not text or len(text) > MAX_TEXT:
            raise ValueError(f"Der Text braucht 1 bis {MAX_TEXT} Zeichen")
        im_blick = bool(aenderungen["im_blick"]) if "im_blick" in aenderungen else entwurf["im_blick"]
        verbindung.execute("UPDATE post_entwuerfe SET an = %s, betreff = %s, text = %s, im_blick = %s WHERE id = %s",
                           (Jsonb(an), betreff, text, im_blick, entwurf_id))
    return True


def bereit_zum_senden(entwurf: dict, angehaengt: list[dict] = ()) -> str:
    """Leer, wenn der Entwurf so hinausgehen darf. Sonst der Grund, warum nicht. angehaengt: die Dateien am Entwurf."""
    if not entwurf["an"]:
        return "Es fehlt die Adresse, an die die Mail gehen soll"
    if PLATZHALTER in entwurf["text"]:
        return "Im Text steht noch eine Stelle zum Ergänzen"
    if not entwurf["betreff"] and not entwurf["bezug_fremd_id"]:
        return "Es fehlt ein Betreff"
    return dateien.hindernis(list(angehaengt))


def schliesse_ab(konto: dict, entwurf_id: UUID, status: str, fehler: str = "") -> None:
    """Gesendet: der Text und die Dateien werden gelöscht. Verworfen: der Entwurf wird gelöscht. Fehler: er bleibt zum neuen Versuch."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        if status == "verworfen":
            verbindung.execute("DELETE FROM post_entwuerfe WHERE id = %s AND konto_id = %s", (entwurf_id, konto["id"]))
        elif status == "gesendet":
            verbindung.execute("DELETE FROM post_entwurf_anhaenge WHERE entwurf_id = %s AND konto_id = %s", (entwurf_id, konto["id"]))
            verbindung.execute("UPDATE post_entwuerfe SET status = 'gesendet', text = '', entwurf_ki = '', anlass = '', fehler = '', "
                               "gesendet_am = now() WHERE id = %s AND konto_id = %s", (entwurf_id, konto["id"]))
        else:
            verbindung.execute("UPDATE post_entwuerfe SET status = 'fehler', fehler = %s, senden_am = NULL WHERE id = %s AND konto_id = %s",
                               (fehler[:300], entwurf_id, konto["id"]))


def markiere_beantwortet(konto: dict, mail_id: UUID | None) -> None:
    if mail_id is None:
        return
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE post_mails SET antwort_offen = false WHERE id = %s AND konto_id = %s", (mail_id, konto["id"]))


def bezugsmail(konto: dict, mail_id: UUID) -> dict | None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "SELECT id, fremd_id, ordner, faden, betreff, von_name, von_email, an, zeit, zusammenfassung, anhaenge, nachricht_id, verbindung_id "
            "FROM post_mails WHERE id = %s AND konto_id = %s",
            (mail_id, konto["id"])).fetchone()


def kontakte(konto: dict, hoechstens: int = 60) -> list[dict]:
    """Menschen, mit denen die Person zuletzt geschrieben hat: Name und Adresse. Nur aus dem eigenen Postfach."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeilen = verbindung.execute(
            "SELECT von_name AS name, von_email AS email, max(zeit) AS zuletzt FROM post_mails WHERE konto_id = %s AND ordner = 'eingang' "
            "AND art = 'persoenlich' AND von_email <> '' GROUP BY von_name, von_email "
            "UNION ALL SELECT '' AS name, jsonb_array_elements_text(an) AS email, max(zeit) FROM post_mails WHERE konto_id = %s "
            "AND ordner = 'gesendet' GROUP BY 2 ORDER BY 3 DESC", (konto["id"], konto["id"])).fetchall()
    gesehen: dict[str, str] = {}
    for zeile in zeilen:
        if zeile["email"] not in gesehen or (zeile["name"] and not gesehen[zeile["email"]]):
            gesehen[zeile["email"]] = zeile["name"]
    return [{"name": name, "email": email} for email, name in list(gesehen.items())[:hoechstens]]
