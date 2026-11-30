"""Funde des Signal-Finders speichern, zusammenführen und lesen. Jede Person sieht nur ihre eigenen.

Derselbe Fund (gleiche Domain oder gleicher Name) aus mehreren Quellen wird ein Eintrag mit mehreren Quellen.
Die Stufe rechnet das Programm aus den geprüften Quellen: belegt (zwei verschiedene Seiten), einfach (eine), vermutet.
"""

import re
from datetime import date
from urllib.parse import urlsplit
from uuid import UUID

from psycopg.types.json import Jsonb

from server.kern.tuer import firmen_verbindung, system_verbindung

SPALTEN = ("id, auftrag_id, art, schluessel, name, ort, website, signal, warum_jetzt, datum, quellen, stufe, status, erstellt_am, zentrale, "
           "zentrale_geprueft, gespraechseinstieg, kontakt_stand, kontakt_geprueft_am, auf_liste_seit, wiedervorlage, anruf_stand, frist, frist_was")
KONTAKT_SPALTEN = ("id, fund_id, name, rolle, abteilung, telefon, telefon_geprueft, email, email_stufe, name_geprueft, quelle_url, zitat, handy, "
                   "handy_stand, handy_am")
SCHLUSS_TAGE = 90                     # Funde mit „kein Interesse“ oder Sperre: so lange nach dem letzten Anruf
AUFBEWAHREN_TAGE = 30                 # Funde ohne Kontakt werden danach gelöscht (Entscheidung 041)
HOECHSTENS_QUELLEN = 6
_ZUSATZ = re.compile(r"\b(gmbh|mbh|ag|se|kg|ohg|ug|e\.?\s?v\.?|co|&|und|stadt|gemeinde|landkreis)\b\.?", re.IGNORECASE)


def bereich(adresse: str) -> str:
    """Der Bereich einer Adresse ohne „www.“, etwa „stadtwerke-x.de“. Auch für eine bloße Domain."""
    rechner = urlsplit(adresse if "//" in adresse else f"//{adresse}").hostname or ""
    return rechner.lower().removeprefix("www.")


def schluessel(art: str, name: str, website: str = "") -> str:
    """Woran derselbe Fund wiedererkannt wird: bei Firmen die Domain, sonst der Name ohne Rechtsform und Satzzeichen."""
    if art == "firma" and (domain := bereich(website)):
        return domain[:200]
    ohne_klammern = re.sub(r"\([^)]*\)", " ", name.lower())            # „Stadtwerke X (mit Telekom)“ ist dieselbe Firma wie „Stadtwerke X“
    return (" ".join(re.sub(r"[^\wäöüß ]", " ", _ZUSATZ.sub(" ", ohne_klammern)).split()) or name.lower().strip())[:200]


def stufe(quellen: list[dict]) -> str:
    seiten = {bereich(q["url"]) for q in quellen if q.get("geprueft")}
    return "belegt" if len(seiten) >= 2 else "einfach" if seiten else "vermutet"


def speichere(konto: dict, auftrag_id: UUID, fund: dict) -> bool:
    """Legt einen Fund an oder ergänzt den vorhandenen um neue Quellen. True, wenn er neu ist."""
    kennung = schluessel(fund["art"], fund["name"], fund.get("website", ""))
    if kennung in gesperrte_schluessel(konto):
        return False                                   # steht auf der Sperrliste dieser Firma: wird gar nicht erst gespeichert
    quellen = fund["quellen"][:HOECHSTENS_QUELLEN]
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        # Zwei Suchstellen können denselben Fund gleichzeitig melden: erst anlegen versuchen, sonst den vorhandenen ergänzen.
        if verbindung.execute(
                "INSERT INTO lead_funde (firma_id, konto_id, auftrag_id, art, schluessel, name, ort, website, signal, warum_jetzt, datum, quellen, stufe, "
                "frist, frist_was) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (auftrag_id, art, schluessel) DO NOTHING RETURNING id",
                (konto["firma_id"], konto["id"], auftrag_id, fund["art"], kennung, fund["name"][:200], fund.get("ort", "")[:120],
                 bereich(fund.get("website", ""))[:200], fund.get("signal", "")[:200], fund["warum_jetzt"][:500], fund.get("datum"),
                 Jsonb(quellen), stufe(quellen), fund.get("frist"), fund.get("frist_was", "")[:200])).fetchone():
            return True
        da = verbindung.execute("SELECT id, quellen, datum FROM lead_funde WHERE auftrag_id = %s AND art = %s AND schluessel = %s AND konto_id = %s "
                                "FOR UPDATE", (auftrag_id, fund["art"], kennung, konto["id"])).fetchone()
        if da is None:
            return False
        bekannt = {q["url"] for q in da["quellen"]}
        quellen = [*da["quellen"], *(q for q in quellen if q["url"] not in bekannt)][:HOECHSTENS_QUELLEN]
        neuestes = max((d for d in (da["datum"], fund.get("datum")) if d), default=None)
        verbindung.execute("UPDATE lead_funde SET quellen = %s, stufe = %s, datum = %s WHERE id = %s", (Jsonb(quellen), stufe(quellen), neuestes, da["id"]))
        return False


def gesperrte_schluessel(konto: dict) -> set[str]:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return {z["schluessel"] for z in verbindung.execute("SELECT schluessel FROM lead_sperren").fetchall()}


def liste(konto: dict, auftrag_id: UUID | None = None) -> list[dict]:
    """Die eigenen Funde, die Besten zuerst: belegt vor einfach vor vermutet, dann das Neueste."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeilen = verbindung.execute(
            f"SELECT {SPALTEN} FROM lead_funde WHERE konto_id = %s AND status = 'neu' AND (%s::uuid IS NULL OR auftrag_id = %s) "
            "ORDER BY array_position(ARRAY['belegt', 'einfach', 'vermutet'], stufe), datum DESC NULLS LAST, erstellt_am LIMIT 300",
            (konto["id"], auftrag_id, auftrag_id)).fetchall()
        personen = verbindung.execute(f"SELECT {KONTAKT_SPALTEN} FROM lead_kontakte WHERE konto_id = %s ORDER BY name_geprueft DESC, erstellt_am",
                                      (konto["id"],)).fetchall()
    for zeile in zeilen:
        zeile["kontakte"] = [p for p in personen if p["fund_id"] == zeile["id"]]
    return zeilen


def hole(konto: dict, fund_id: UUID) -> dict | None:
    return next((f for f in liste(konto) if f["id"] == fund_id), None)


def setze_kontakt_stand(konto: dict, fund_ids: list[UUID], stand: str) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE lead_funde SET kontakt_stand = %s WHERE id = ANY(%s) AND konto_id = %s", (stand, fund_ids, konto["id"]))


def speichere_kontakt(konto: dict, fund_id: UUID, ergebnis: dict) -> str:
    """Ersetzt die Kontaktdaten eines Funds durch das neue Ergebnis der Recherche. Gibt den Stand zurück: gefunden oder nichts."""
    stand = "gefunden" if ergebnis["personen"] or ergebnis["zentrale"] else "nichts"
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        if verbindung.execute(
                "UPDATE lead_funde SET zentrale = %s, zentrale_geprueft = %s, gespraechseinstieg = %s, kontakt_stand = %s, kontakt_geprueft_am = now() "
                "WHERE id = %s AND konto_id = %s", (ergebnis["zentrale"], ergebnis["zentrale_geprueft"], ergebnis["gespraechseinstieg"], stand,
                                                    fund_id, konto["id"])).rowcount != 1:
            return "nichts"
        # Eine schon bezahlte Handynummer bleibt bei derselben Person, auch wenn die Kontaktdaten neu gesucht werden.
        handy = {z["name"]: z for z in verbindung.execute(
            "DELETE FROM lead_kontakte WHERE fund_id = %s AND konto_id = %s RETURNING name, handy, handy_stand, handy_am", (fund_id, konto["id"])).fetchall()}
        for p in ergebnis["personen"]:
            alt = handy.get(p["name"], {"handy": "", "handy_stand": "", "handy_am": None})
            verbindung.execute(
                "INSERT INTO lead_kontakte (firma_id, konto_id, fund_id, name, rolle, abteilung, telefon, telefon_geprueft, email, email_stufe, "
                "name_geprueft, quelle_url, zitat, handy, handy_stand, handy_am) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (konto["firma_id"], konto["id"], fund_id, p["name"], p["rolle"], p["abteilung"], p["telefon"], p["telefon_geprueft"], p["email"],
                 p["email_stufe"], p["name_geprueft"], p["quelle_url"], p["zitat"], alt["handy"], alt["handy_stand"], alt["handy_am"]))
    return stand


def halte_kontaktsuche_an() -> int:
    """Beim Start des Servers: Eine Kontakt-Recherche, die lief, endete mit dem Neustart."""
    with system_verbindung() as verbindung:
        return verbindung.execute("UPDATE lead_funde SET kontakt_stand = '' WHERE kontakt_stand = 'laeuft'").rowcount


def verwirf(konto: dict, fund_id: UUID) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("UPDATE lead_funde SET status = 'verworfen' WHERE id = %s AND konto_id = %s AND status = 'neu'",
                                  (fund_id, konto["id"])).rowcount == 1


def raeume_auf(heute: date | None = None) -> int:
    """Löscht in allen Firmen, was nicht mehr gebraucht wird. Läuft nachts.

    Funde ohne einen einzigen Anruf nach 30 Tagen. Funde, bei denen Schluss ist (kein Interesse, gesperrt), 90 Tage nach dem
    letzten Anruf. Die Sperrliste selbst bleibt, damit der Wunsch „nicht mehr anrufen“ weiter gilt.
    """
    with system_verbindung() as verbindung:
        ohne = verbindung.execute(
            "DELETE FROM lead_funde f WHERE f.erstellt_am < coalesce(%s::date, current_date) - make_interval(days => %s) "
            "AND NOT EXISTS (SELECT 1 FROM lead_anrufe a WHERE a.fund_id = f.id)", (heute, AUFBEWAHREN_TAGE)).rowcount
        schluss = verbindung.execute(
            "DELETE FROM lead_funde f WHERE f.anruf_stand IN ('kein_interesse', 'gesperrt') AND NOT EXISTS (SELECT 1 FROM lead_anrufe a "
            "WHERE a.fund_id = f.id AND a.erstellt_am > coalesce(%s::date, current_date) - make_interval(days => %s))", (heute, SCHLUSS_TAGE)).rowcount
    return ohne + schluss
