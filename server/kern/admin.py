"""Die Admin-Seite von Obtru: alle Firmen sehen, Status setzen, sperren.

Das ist die einzige Stelle, die über Firmengrenzen hinweg liest. Sie ist
nur für Obtru selbst, nie für Kunden.
"""

from datetime import date, datetime, timedelta, timezone
from uuid import UUID

from server.kern import protokoll, verbrauch
from server.kern.datenbank import system_verbindung
from server.kern.firmenstatus import STATUS, pruefe_zugang
from server.kern.passwort import neuer_schluessel, schluessel_hash

GUELTIG = timedelta(hours=12)


def eroeffne_sitzung() -> str:
    schluessel = neuer_schluessel()
    with system_verbindung() as verbindung:
        verbindung.execute("DELETE FROM admin_sitzungen WHERE laeuft_ab_am < now()")
        verbindung.execute(
            "INSERT INTO admin_sitzungen (schluessel_hash, laeuft_ab_am) VALUES (%s, %s)",
            (schluessel_hash(schluessel), datetime.now(timezone.utc) + GUELTIG),
        )
    return schluessel


def ist_admin(schluessel: str) -> bool:
    with system_verbindung() as verbindung:
        return verbindung.execute(
            "SELECT 1 FROM admin_sitzungen WHERE schluessel_hash = %s AND laeuft_ab_am > now()",
            (schluessel_hash(schluessel),),
        ).fetchone() is not None


def beende_sitzung(schluessel: str) -> None:
    with system_verbindung() as verbindung:
        verbindung.execute("DELETE FROM admin_sitzungen WHERE schluessel_hash = %s", (schluessel_hash(schluessel),))


def firmen_uebersicht(heute: date | None = None) -> list[dict]:
    """Alle Firmen mit Status, Verbrauch des Monats, Kosten und Modulen."""
    heute = heute or date.today()
    with system_verbindung() as verbindung:
        zeilen = verbindung.execute(
            "SELECT f.*, "
            "(SELECT count(*) FROM konten k WHERE k.firma_id = f.id) AS konten, "
            "EXISTS (SELECT 1 FROM konten k WHERE k.firma_id = f.id AND k.demo_konto AND k.rolle = 'inhaber') AS testfirma, "
            "(SELECT max(p.zeit) FROM protokoll p WHERE p.firma_id = f.id) AS letzte_aktion, "
            "coalesce(v.sprachminuten, 0) AS sprachminuten, coalesce(v.ki_aufrufe, 0) AS ki_aufrufe, "
            "coalesce(v.kosten_mikro, 0) / 10000.0 AS kosten_cent "
            "FROM firmen f LEFT JOIN verbrauch v ON v.firma_id = f.id AND v.monat = %s ORDER BY f.name",
            (heute.replace(day=1),),
        ).fetchall()
    ergebnis = []
    for zeile in zeilen:
        zugang = pruefe_zugang(zeile["status"], zeile["laeuft_ab_am"], heute)
        ergebnis.append({
            "id": zeile["id"], "name": zeile["name"], "status": zeile["status"],
            "laeuft_ab_am": zeile["laeuft_ab_am"], "zugang_erlaubt": zugang.erlaubt,
            "zugang_grund": zugang.grund, "konten": zeile["konten"], "testfirma": zeile["testfirma"], "module": zeile["module"],
            "letzte_aktion": zeile["letzte_aktion"],
            "verbrauch": {
                art: {"wert": float(zeile[art]), "grenze": zeile[f"grenze_{art}"],
                      "bewertung": verbrauch.bewerte(float(zeile[art]), zeile[f"grenze_{art}"])}
                for art in verbrauch.ARTEN
            },
        })
    return ergebnis


def setze_status(firma_id: UUID, status: str) -> bool:
    """Ändert den Status einer Firma, z. B. auf gesperrt. Das Ablaufdatum bleibt."""
    if status not in STATUS:
        raise ValueError(f"Unbekannter Status: {status}")
    with system_verbindung() as verbindung:
        alt = verbindung.execute("SELECT status FROM firmen WHERE id = %s FOR UPDATE", (firma_id,)).fetchone()
        if alt is None:
            return False
        verbindung.execute("UPDATE firmen SET status = %s WHERE id = %s", (status, firma_id))
    protokoll.protokolliere(firma_id, "admin", "status_gesetzt",
                            einzelheiten={"von": alt["status"], "auf": status})
    return True


GRENZEN = ("sprachminuten", "ki_aufrufe", "kosten_cent")


def setze_grenzen(firma_id: UUID, grenzen: dict) -> bool:
    """Setzt die Grenzen einer Firma für den Monat: sprachminuten, ki_aufrufe, kosten_cent. None heißt: keine Grenze.
    Nur für Obtru selbst (Admin-Seite). Gibt False zurück, wenn es die Firma nicht gibt."""
    werte = {art: grenzen.get(art) for art in GRENZEN}
    if any(wert is not None and (wert < 0 or wert > 10_000_000) for wert in werte.values()):
        raise ValueError("Eine Grenze ist eine Zahl ab 0, oder leer für keine Grenze")
    with system_verbindung() as verbindung:
        return verbindung.execute("UPDATE firmen SET grenze_sprachminuten = %(sprachminuten)s, grenze_ki_aufrufe = %(ki_aufrufe)s, "
                                  "grenze_kosten_cent = %(kosten_cent)s WHERE id = %(id)s", {**werte, "id": firma_id}).rowcount == 1

