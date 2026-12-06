"""Merkt sich, welcher Lauf für wen an welchem Tag schon geschehen ist."""

from datetime import date

from server.kern.tuer import firmen_verbindung

HAENGT_NACH_MINUTEN = 30


def beginne(konto: dict, art: str, stichtag: date) -> bool:
    """Trägt den Lauf ein. Gibt False zurück, wenn er heute schon lief oder gerade läuft.

    Ein Lauf, der seit langem als laufend eingetragen ist (der Server wurde mittendrin neu gestartet),
    darf noch einmal beginnen.
    """
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "INSERT INTO auftragslaeufe (firma_id, konto_id, art, stichtag) VALUES (%s, %s, %s, %s) "
            "ON CONFLICT (konto_id, art, stichtag) DO UPDATE SET begonnen_am = now() "
            "WHERE auftragslaeufe.status = 'laeuft' AND auftragslaeufe.begonnen_am < now() - make_interval(mins => %s) "
            "RETURNING id",
            (konto["firma_id"], konto["id"], art, stichtag, HAENGT_NACH_MINUTEN),
        ).fetchone() is not None


def beende(konto: dict, art: str, stichtag: date, fehler: str = "") -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "UPDATE auftragslaeufe SET status = %s, fehler = %s, beendet_am = now() WHERE konto_id = %s AND art = %s AND stichtag = %s",
            ("fehler" if fehler else "fertig", fehler[:300], konto["id"], art, stichtag))


def stand(konto: dict, art: str, stichtag: date) -> str | None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute(
            "SELECT status FROM auftragslaeufe WHERE konto_id = %s AND art = %s AND stichtag = %s",
            (konto["id"], art, stichtag)).fetchone()
    return zeile["status"] if zeile else None
