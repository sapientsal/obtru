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

SPALTEN = "id, auftrag_id, art, schluessel, name, ort, website, signal, warum_jetzt, datum, quellen, stufe, status, erstellt_am"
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
    return (" ".join(re.sub(r"[^\wäöüß ]", " ", _ZUSATZ.sub(" ", name.lower())).split()) or name.lower().strip())[:200]


def stufe(quellen: list[dict]) -> str:
    seiten = {bereich(q["url"]) for q in quellen if q.get("geprueft")}
    return "belegt" if len(seiten) >= 2 else "einfach" if seiten else "vermutet"


def speichere(konto: dict, auftrag_id: UUID, fund: dict) -> bool:
    """Legt einen Fund an oder ergänzt den vorhandenen um neue Quellen. True, wenn er neu ist."""
    kennung = schluessel(fund["art"], fund["name"], fund.get("website", ""))
    quellen = fund["quellen"][:HOECHSTENS_QUELLEN]
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        # Zwei Suchstellen können denselben Fund gleichzeitig melden: erst anlegen versuchen, sonst den vorhandenen ergänzen.
        if verbindung.execute(
                "INSERT INTO lead_funde (firma_id, konto_id, auftrag_id, art, schluessel, name, ort, website, signal, warum_jetzt, datum, quellen, stufe) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (auftrag_id, art, schluessel) DO NOTHING RETURNING id",
                (konto["firma_id"], konto["id"], auftrag_id, fund["art"], kennung, fund["name"][:200], fund.get("ort", "")[:120],
                 bereich(fund.get("website", ""))[:200], fund.get("signal", "")[:200], fund["warum_jetzt"][:500], fund.get("datum"),
                 Jsonb(quellen), stufe(quellen))).fetchone():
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


def liste(konto: dict, auftrag_id: UUID | None = None) -> list[dict]:
    """Die eigenen Funde, die Besten zuerst: belegt vor einfach vor vermutet, dann das Neueste."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            f"SELECT {SPALTEN} FROM lead_funde WHERE konto_id = %s AND status = 'neu' AND (%s::uuid IS NULL OR auftrag_id = %s) "
            "ORDER BY array_position(ARRAY['belegt', 'einfach', 'vermutet'], stufe), datum DESC NULLS LAST, erstellt_am LIMIT 300",
            (konto["id"], auftrag_id, auftrag_id)).fetchall()


def verwirf(konto: dict, fund_id: UUID) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("UPDATE lead_funde SET status = 'verworfen' WHERE id = %s AND konto_id = %s AND status = 'neu'",
                                  (fund_id, konto["id"])).rowcount == 1


def raeume_auf(heute: date | None = None) -> int:
    """Löscht in allen Firmen Funde, die älter als 30 Tage sind. Läuft nachts."""
    with system_verbindung() as verbindung:
        return verbindung.execute("DELETE FROM lead_funde WHERE erstellt_am < coalesce(%s::date, current_date) - make_interval(days => %s)",
                                  (heute, AUFBEWAHREN_TAGE)).rowcount
