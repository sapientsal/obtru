"""Belege aus dem Chrome der Person (Entscheidung 046): eine Seite als PDF oder Bild, auf ihren Wunsch gesichert.

Die Dateien gehören nur der Person, die sie sichern ließ. Sie bleiben 30 Tage und höchstens 200 Stück; Älteres räumt
das Auflisten weg. Der Inhalt geht an kein KI-Modell und in kein Protokoll.
"""

import re
from uuid import UUID

from server.kern.tuer import firmen_verbindung

AUFHEBEN_TAGE = 30
HOECHSTENS = 200
HOECHSTENS_BYTES = 12 * 1024 * 1024
ENDUNG = {"application/pdf": "pdf", "image/jpeg": "jpg", "image/png": "png"}


def dateiname(name: str, typ: str) -> str:
    """Ein Name, den jedes Betriebssystem annimmt, mit der passenden Endung."""
    rein = re.sub(r"[^\w .,()–-]+", " ", name, flags=re.UNICODE)
    return f"{' '.join(rein.split())[:120] or 'Beleg'}.{ENDUNG[typ]}"


def speichere(konto: dict, name: str, typ: str, inhalt: bytes, adresse: str = "", titel: str = "") -> UUID:
    if typ not in ENDUNG or not inhalt or len(inhalt) > HOECHSTENS_BYTES:
        raise ValueError("Diese Datei lässt sich nicht sichern")
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute(
            "INSERT INTO erweiterung_dateien (firma_id, konto_id, name, typ, inhalt, groesse, adresse, titel) VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
            "RETURNING id", (konto["firma_id"], konto["id"], dateiname(name, typ), typ, inhalt, len(inhalt), adresse[:500], titel[:200])).fetchone()
        verbindung.execute("DELETE FROM erweiterung_dateien WHERE konto_id = %s AND id NOT IN (SELECT id FROM erweiterung_dateien WHERE konto_id = %s "
                           "ORDER BY erstellt_am DESC LIMIT %s)", (konto["id"], konto["id"], HOECHSTENS))
    return zeile["id"]


def liste(konto: dict) -> list[dict]:
    """Die Belege der Person, neueste zuerst, ohne Inhalt. Räumt dabei weg, was älter als 30 Tage ist."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("DELETE FROM erweiterung_dateien WHERE konto_id = %s AND erstellt_am < now() - make_interval(days => %s)",
                           (konto["id"], AUFHEBEN_TAGE))
        return verbindung.execute("SELECT id, name, typ, groesse, adresse, titel, erstellt_am FROM erweiterung_dateien WHERE konto_id = %s "
                                  "ORDER BY erstellt_am DESC", (konto["id"],)).fetchall()


def hole(konto: dict, datei_id: UUID) -> dict | None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("SELECT id, name, typ, inhalt FROM erweiterung_dateien WHERE konto_id = %s AND id = %s", (konto["id"], datei_id)).fetchone()


def loesche(konto: dict, datei_id: UUID) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("DELETE FROM erweiterung_dateien WHERE konto_id = %s AND id = %s", (konto["id"], datei_id)).rowcount > 0
