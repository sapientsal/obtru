"""Rückmeldungen aus der Testphase ablegen und holen (Entscheidung 047).

Die Person sieht und löscht nur ihre eigenen. Die Entwicklung liest über den Admin-Zugang alle; das ist der einzige Weg,
auf dem Gesprächsausschnitte eine Firma verlassen, und er gilt nur für Konten, die in der Testphase sind.
"""

import json
from uuid import UUID

from server.kern.tuer import firmen_verbindung, system_verbindung

HOECHSTENS = 300        # je Person; die ältesten fallen weg
STATUS = ("neu", "gesehen", "erledigt")


def in_testphase(konto: dict) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("SELECT 1 FROM rueckmeldung_testphase WHERE konto_id = %s", (konto["id"],)).fetchone() is not None


def setze_testphase(email: str = "", firma: str = "", an: bool = True) -> list[str]:
    """Nimmt ein Konto (nach Mail-Adresse) oder alle Konten einer Firma (nach Namen) in die Testphase oder heraus.
    Gibt die betroffenen Mail-Adressen zurück. Nur für den Admin-Zugang."""
    with system_verbindung() as verbindung:
        if email:
            konten = verbindung.execute("SELECT id, firma_id, email FROM konten WHERE email = %s", (email.strip().lower(),)).fetchall()
        else:
            konten = verbindung.execute("SELECT k.id, k.firma_id, k.email FROM konten k JOIN firmen f ON f.id = k.firma_id WHERE f.name = %s", (firma.strip(),)).fetchall()
        for konto in konten:
            if an:
                verbindung.execute("INSERT INTO rueckmeldung_testphase (firma_id, konto_id) VALUES (%s, %s) ON CONFLICT (konto_id) DO NOTHING",
                                   (konto["firma_id"], konto["id"]))
            else:
                verbindung.execute("DELETE FROM rueckmeldung_testphase WHERE konto_id = %s", (konto["id"],))
    return [konto["email"] for konto in konten]


def tester(email: str) -> dict | None:
    """Das Konto zu einer Mail-Adresse, wenn es in der Testphase ist: {id, firma_id, name}. Sonst None. Nur für den Admin-Zugang."""
    with system_verbindung() as verbindung:
        return verbindung.execute("SELECT k.id, k.firma_id, k.name, k.rolle FROM konten k JOIN rueckmeldung_testphase t ON t.konto_id = k.id WHERE k.email = %s",
                                  (email.strip().lower(),)).fetchone()


def tester_liste() -> list[dict]:
    """Wer in der Testphase ist: Name, Firma, Mail-Adresse. Nur für den Admin-Zugang."""
    with system_verbindung() as verbindung:
        return verbindung.execute("SELECT k.email, k.name AS person, f.name AS firma FROM rueckmeldung_testphase t JOIN konten k ON k.id = t.konto_id "
                                  "JOIN firmen f ON f.id = k.firma_id ORDER BY f.name, k.name").fetchall()


def speichere(konto: dict, text: str, ausschnitt: dict) -> UUID:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute("INSERT INTO rueckmeldungen (firma_id, konto_id, text, ausschnitt) VALUES (%s, %s, %s, %s) RETURNING id",
                                   (konto["firma_id"], konto["id"], " ".join(text.split())[:1000] or "?", json.dumps(ausschnitt, ensure_ascii=False, default=str))).fetchone()
        verbindung.execute("DELETE FROM rueckmeldungen WHERE konto_id = %s AND id NOT IN (SELECT id FROM rueckmeldungen WHERE konto_id = %s "
                           "ORDER BY erstellt_am DESC LIMIT %s)", (konto["id"], konto["id"], HOECHSTENS))
    return zeile["id"]


def liste(konto: dict) -> list[dict]:
    """Die eigenen Rückmeldungen der Person, neueste zuerst."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("SELECT id, text, status, notiz, erstellt_am FROM rueckmeldungen WHERE konto_id = %s ORDER BY erstellt_am DESC LIMIT 100",
                                  (konto["id"],)).fetchall()


def loesche(konto: dict, nummer: UUID) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("DELETE FROM rueckmeldungen WHERE konto_id = %s AND id = %s", (konto["id"], nummer)).rowcount > 0


def alle(status: str = "") -> list[dict]:
    """Alle Rückmeldungen aller Firmen mit ihrem Ausschnitt, neueste zuerst. Nur für den Admin-Zugang."""
    with system_verbindung() as verbindung:
        return verbindung.execute(
            "SELECT r.id, r.text, r.ausschnitt, r.status, r.notiz, r.erstellt_am, k.name AS person, f.name AS firma FROM rueckmeldungen r "
            "JOIN konten k ON k.id = r.konto_id JOIN firmen f ON f.id = r.firma_id WHERE %s = '' OR r.status = %s ORDER BY r.erstellt_am DESC LIMIT 300",
            (status, status)).fetchall()


def setze_status(nummer: UUID, status: str, notiz: str = "") -> bool:
    """Die Entwicklung hält fest, was aus einer Rückmeldung wurde. Die Person sieht Status und Notiz in ihrer Liste."""
    if status not in STATUS:
        raise ValueError("Diesen Status gibt es nicht")
    with system_verbindung() as verbindung:
        return verbindung.execute("UPDATE rueckmeldungen SET status = %s, notiz = %s WHERE id = %s", (status, " ".join(notiz.split())[:500], nummer)).rowcount > 0
