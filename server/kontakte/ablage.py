"""Karten und ihre Fakten speichern und lesen. Jede Person sieht nur ihre eigenen Karten.

Fakten haben Zeit wie das Gedächtnis: Ändern löst ab (die alte Fassung bleibt als „früher“), Beenden heißt
„gilt nicht mehr“, Vergessen löscht samt früheren Fassungen. Ein Fakt aus einer Mail ist ein Vorschlag und
gilt erst nach dem Ja der Person (Entscheidung 037).
"""

import re
from uuid import UUID

from server.kern.tuer import firmen_verbindung

ARTEN = {"vorliebe": "Mag und mag nicht", "vereinbart": "Vereinbart", "offen": "Offen", "info": "Gut zu wissen"}
KARTEN_SPALTEN = "id, art, name, gehoert_zu, rolle, kurz, emails, erstellt_am, zuletzt_am"
FAKT_SPALTEN = "id, karte_id, art, text, quelle, status, gilt_seit, galt_bis, abgeloest_durch, erstellt_am"
HOECHSTENS_KARTEN = 2000
ZUSATZ = re.compile(r"\b(gmbh|mbh|ag|kg|ohg|e\.?\s?k\.?|co|&|und|herr|frau|dr|autohaus)\b\.?", re.IGNORECASE)


def schluessel(name: str) -> str:
    """Wie ein Name verglichen wird: ohne Rechtsform, Anrede und Satzzeichen, klein."""
    return " ".join(re.sub(r"[^\wäöüß ]", " ", ZUSATZ.sub(" ", name.lower())).split())


def karten(konto: dict, suche: str = "", hoechstens: int = 100) -> list[dict]:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeilen = verbindung.execute(
            f"SELECT {KARTEN_SPALTEN}, (SELECT count(*) FROM kontakt_fakten f WHERE f.karte_id = k.id AND f.galt_bis IS NULL "
            "AND f.status = 'vorschlag') AS vorschlaege FROM kontakt_karten k WHERE konto_id = %s ORDER BY zuletzt_am DESC LIMIT %s",
            (konto["id"], HOECHSTENS_KARTEN)).fetchall()
    if suche.strip():
        teil = schluessel(suche)
        zeilen = [k for k in zeilen if teil in schluessel(k["name"]) or teil in schluessel(k["gehoert_zu"]) or any(teil in e for e in k["emails"])]
    return zeilen[:hoechstens]


def finde(konto: dict, name: str = "", email: str = "") -> dict | None:
    """Die Karte zu einem Namen (auch ungefähr: „König“ findet „Autohaus König GmbH“) oder einer Adresse. Nur bei Eindeutigkeit."""
    alle = karten(konto, hoechstens=HOECHSTENS_KARTEN)
    if email:
        treffer = [k for k in alle if email.lower() in k["emails"]]
        if treffer:
            return treffer[0]
    gesucht = schluessel(name)
    if not gesucht:
        return None
    genau = [k for k in alle if schluessel(k["name"]) == gesucht]
    if len(genau) == 1:
        return genau[0]
    teil = [k for k in alle if gesucht in schluessel(k["name"]).split() or schluessel(k["name"]) in gesucht.split()
            or (len(gesucht) >= 4 and gesucht in schluessel(k["name"]))]
    return teil[0] if len(teil) == 1 else None


def lege_karte_an(konto: dict, name: str, art: str = "person", rolle: str = "", gehoert_zu: str = "", kurz: str = "",
                  emails: list[str] | None = None) -> dict:
    """Legt eine Karte an oder gibt die vorhandene zurück (gleicher Name) und ergänzt dabei, was fehlt."""
    name = " ".join(name.split())[:160]
    if not name:
        raise ValueError("Eine Karte braucht einen Namen")
    adressen = sorted({e.strip().lower() for e in emails or [] if "@" in e})
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "INSERT INTO kontakt_karten (firma_id, konto_id, art, name, gehoert_zu, rolle, kurz, emails) VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (konto_id, name) DO UPDATE SET emails = ARRAY(SELECT DISTINCT unnest(kontakt_karten.emails || EXCLUDED.emails)), "
            "rolle = CASE WHEN kontakt_karten.rolle = '' THEN EXCLUDED.rolle ELSE kontakt_karten.rolle END, "
            "gehoert_zu = CASE WHEN kontakt_karten.gehoert_zu = '' THEN EXCLUDED.gehoert_zu ELSE kontakt_karten.gehoert_zu END, "
            "kurz = CASE WHEN EXCLUDED.kurz <> '' THEN EXCLUDED.kurz ELSE kontakt_karten.kurz END, zuletzt_am = now() "
            f"RETURNING {KARTEN_SPALTEN}",
            (konto["firma_id"], konto["id"], art if art in ("person", "firma") else "person", name, gehoert_zu[:160], rolle[:60], kurz[:300],
             adressen)).fetchone()


def fakten(konto: dict, karte_id: UUID, frueher: bool = False) -> list[dict]:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            f"SELECT {FAKT_SPALTEN} FROM kontakt_fakten WHERE konto_id = %s AND karte_id = %s AND galt_bis IS {'NOT ' if frueher else ''}NULL "
            "ORDER BY gilt_seit", (konto["id"], karte_id)).fetchall()


def lege_fakt_an(konto: dict, karte_id: UUID, art: str, text: str, quelle: str = "", vorschlag: bool = False) -> UUID | None:
    """Ein neuer Fakt. Steht derselbe Text schon da, geschieht nichts."""
    text = " ".join(text.split())[:400]
    if not text or art not in ARTEN:
        return None
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        if verbindung.execute("SELECT 1 FROM kontakt_fakten WHERE karte_id = %s AND konto_id = %s AND galt_bis IS NULL AND lower(text) = lower(%s)",
                              (karte_id, konto["id"], text)).fetchone():
            return None
        verbindung.execute("UPDATE kontakt_karten SET zuletzt_am = now() WHERE id = %s AND konto_id = %s", (karte_id, konto["id"]))
        zeile = verbindung.execute(
            "INSERT INTO kontakt_fakten (firma_id, konto_id, karte_id, art, text, quelle, status) "
            "SELECT %s, %s, id, %s, %s, %s, %s FROM kontakt_karten WHERE id = %s AND konto_id = %s RETURNING id",
            (konto["firma_id"], konto["id"], art, text, quelle[:120], "vorschlag" if vorschlag else "gilt", karte_id, konto["id"])).fetchone()
    return zeile["id"] if zeile else None


def _eigener(verbindung, konto: dict, fakt_id: UUID) -> dict | None:
    return verbindung.execute(f"SELECT {FAKT_SPALTEN} FROM kontakt_fakten WHERE id = %s AND konto_id = %s FOR UPDATE",
                              (fakt_id, konto["id"])).fetchone()


def aendere_fakt(konto: dict, fakt_id: UUID, text: str, quelle: str = "") -> bool:
    """Eine neue Fassung löst die alte ab."""
    text = " ".join(text.split())[:400]
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        alt = _eigener(verbindung, konto, fakt_id)
        if alt is None or alt["galt_bis"] is not None or not text:
            return False
        if text == alt["text"]:
            return True
        neu = verbindung.execute(
            "INSERT INTO kontakt_fakten (firma_id, konto_id, karte_id, art, text, quelle, status) SELECT firma_id, konto_id, karte_id, art, %s, %s, "
            "'gilt' FROM kontakt_fakten WHERE id = %s RETURNING id", (text, quelle[:120] or alt["quelle"], fakt_id)).fetchone()["id"]
        verbindung.execute("UPDATE kontakt_fakten SET galt_bis = now(), abgeloest_durch = %s WHERE id = %s", (neu, fakt_id))
    return True


def beende_fakt(konto: dict, fakt_id: UUID) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        alt = _eigener(verbindung, konto, fakt_id)
        if alt is None or alt["galt_bis"] is not None:
            return False
        verbindung.execute("UPDATE kontakt_fakten SET galt_bis = now() WHERE id = %s", (fakt_id,))
    return True


def vergiss_fakt(konto: dict, fakt_id: UUID) -> bool:
    """Löscht den Fakt samt früheren Fassungen. Bei einem Vorschlag heißt das: nicht übernommen."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        if _eigener(verbindung, konto, fakt_id) is None:
            return False
        verbindung.execute("WITH RECURSIVE kette AS (SELECT id FROM kontakt_fakten WHERE id = %s UNION SELECT f.id FROM kontakt_fakten f "
                           "JOIN kette k ON f.abgeloest_durch = k.id) DELETE FROM kontakt_fakten WHERE id IN (SELECT id FROM kette)", (fakt_id,))
    return True


def bestaetige_vorschlag(konto: dict, fakt_id: UUID) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("UPDATE kontakt_fakten SET status = 'gilt', gilt_seit = now() WHERE id = %s AND konto_id = %s "
                                  "AND status = 'vorschlag' RETURNING id", (fakt_id, konto["id"])).fetchone() is not None


def vergiss_karte(konto: dict, karte_id: UUID) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("DELETE FROM kontakt_karten WHERE id = %s AND konto_id = %s RETURNING id",
                                  (karte_id, konto["id"])).fetchone() is not None
