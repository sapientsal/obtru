"""Die Dateien an einem Entwurf: ausgefüllte Formulare, hochgeladene Dateien, Anhänge der ursprünglichen Mail.

Sie gehören zur Person, für die der Entwurf entstand, und werden nach dem
Senden gelöscht. Ein Formular, das eine Unterschrift braucht, hält das
Senden auf, bis die Person selbst unterschrieben hat.
"""

from uuid import UUID

from psycopg.types.json import Jsonb

from server.kern.tuer import firmen_verbindung

HOECHSTENS_BYTES = 3 * 1024 * 1024          # so viel nimmt Microsoft mit einer Mail in einem Zug mit
HOECHSTENS_DATEIEN = 10
_KURZ = ("id, entwurf_id, name, typ, herkunft, unterschrift_noetig, unterschrieben, unterschrift_feld, hinweis, formular, "
         "length(daten) AS groesse, erstellt_am")


def lege_an(konto: dict, entwurf_id: UUID, name: str, typ: str, daten: bytes, herkunft: str, *, original: bytes | None = None,
            formular: dict | None = None, unterschrift_feld: dict | None = None, noetig: bool | None = None, hinweis: str = "") -> UUID:
    """noetig: ob das Senden auf die Unterschrift wartet. Ohne Angabe: wenn es ein Unterschriftsfeld gibt."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        if not verbindung.execute("SELECT 1 FROM post_entwuerfe WHERE id = %s AND konto_id = %s", (entwurf_id, konto["id"])).fetchone():
            raise LookupError("Diesen Entwurf gibt es nicht")
        eigen = verbindung.execute("SELECT count(*) AS zahl FROM post_entwurf_anhaenge WHERE entwurf_id = %s AND konto_id = %s",
                                   (entwurf_id, konto["id"])).fetchone()["zahl"]
        if eigen >= HOECHSTENS_DATEIEN:
            raise ValueError(f"Mehr als {HOECHSTENS_DATEIEN} Dateien gehen an einer Mail nicht")
        return verbindung.execute(
            "INSERT INTO post_entwurf_anhaenge (firma_id, konto_id, entwurf_id, name, typ, daten, original, formular, herkunft, "
            "unterschrift_noetig, unterschrift_feld, hinweis) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
            (konto["firma_id"], konto["id"], entwurf_id, _name(name), typ or "application/octet-stream", daten, original,
             Jsonb(formular) if formular is not None else None, herkunft,
             unterschrift_feld is not None if noetig is None else noetig,
             Jsonb(unterschrift_feld) if unterschrift_feld else None, hinweis[:300])).fetchone()["id"]


def _name(name: str) -> str:
    name = " ".join(str(name).replace("/", "-").replace("\\", "-").split())[:200]
    return name or "Anhang"


def liste(konto: dict, entwurf_id: UUID) -> list[dict]:
    """Was an einem Entwurf hängt, ohne den Inhalt."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(f"SELECT {_KURZ} FROM post_entwurf_anhaenge WHERE entwurf_id = %s AND konto_id = %s ORDER BY erstellt_am",
                                  (entwurf_id, konto["id"])).fetchall()


def hole(konto: dict, entwurf_id: UUID, datei_id: UUID) -> dict | None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(f"SELECT {_KURZ}, daten, original FROM post_entwurf_anhaenge WHERE id = %s AND entwurf_id = %s "
                                  "AND konto_id = %s", (datei_id, entwurf_id, konto["id"])).fetchone()


def ersetze(konto: dict, datei_id: UUID, daten: bytes, *, unterschrieben: bool, formular: dict | None = None) -> None:
    """Neuer Inhalt: neu ausgefüllt (unterschrieben=False, die alte Unterschrift ist damit weg) oder unterschrieben."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE post_entwurf_anhaenge SET daten = %s, unterschrieben = %s, formular = COALESCE(%s, formular) "
                           "WHERE id = %s AND konto_id = %s",
                           (daten, unterschrieben, Jsonb(formular) if formular is not None else None, datei_id, konto["id"]))


def setze_noetig(konto: dict, entwurf_id: UUID, datei_id: UUID, noetig: bool) -> bool:
    """Die Person sagt, ob das Formular vor dem Senden unterschrieben sein muss."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("UPDATE post_entwurf_anhaenge SET unterschrift_noetig = %s WHERE id = %s AND entwurf_id = %s "
                                  "AND konto_id = %s RETURNING id", (noetig, datei_id, entwurf_id, konto["id"])).fetchone() is not None


def loesche(konto: dict, entwurf_id: UUID, datei_id: UUID) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("DELETE FROM post_entwurf_anhaenge WHERE id = %s AND entwurf_id = %s AND konto_id = %s RETURNING id",
                                  (datei_id, entwurf_id, konto["id"])).fetchone() is not None


def loesche_alle(konto: dict, entwurf_id: UUID) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("DELETE FROM post_entwurf_anhaenge WHERE entwurf_id = %s AND konto_id = %s", (entwurf_id, konto["id"]))


def zum_senden(konto: dict, entwurf_id: UUID) -> list[dict]:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("SELECT name, typ, daten FROM post_entwurf_anhaenge WHERE entwurf_id = %s AND konto_id = %s "
                                  "ORDER BY erstellt_am", (entwurf_id, konto["id"])).fetchall()


def hindernis(dateien: list[dict]) -> str:
    """Leer, wenn die Dateien so mit hinaus dürfen. Sonst der Grund, warum nicht."""
    for datei in dateien:
        if datei["unterschrift_noetig"] and not datei["unterschrieben"]:
            return f"„{datei['name']}“ braucht noch deine Unterschrift"
    if sum(datei["groesse"] for datei in dateien) > HOECHSTENS_BYTES:
        return "Die Anhänge sind zusammen größer als 3 MB. Entferne einen, dann geht die Mail hinaus"
    return ""
