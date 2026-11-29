"""Korrekturen festhalten: was die Person an Obtrus Arbeit geändert oder abgelehnt hat.

Die Module melden sie über die Tür (gedaechtnis.merke_korrektur), dort, wo sie geschehen. Lektionen
daraus leitet lektionen.py ab. Festgehalten wird nur das Nötige; nach AUFHEBEN_TAGE ist es weg.
"""

from server.kern.tuer import firmen_verbindung

AUFHEBEN_TAGE = 90
WAS = ("geaendert", "verworfen", "abgelehnt", "wunsch")


def halte_fest(konto: dict, bereich: str, was: str, vorher: str = "", nachher: str = "", worum: str = "") -> int:
    """Hält eine Korrektur fest. Gibt zurück, wie viele noch nicht ausgewertet sind."""
    if was not in WAS:
        raise ValueError(f"Unbekannte Korrektur: {was}")
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("DELETE FROM gedaechtnis_korrekturen WHERE konto_id = %s AND erstellt_am < now() - make_interval(days => %s)",
                           (konto["id"], AUFHEBEN_TAGE))
        verbindung.execute(
            "INSERT INTO gedaechtnis_korrekturen (firma_id, konto_id, bereich, was, vorher, nachher, worum) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (konto["firma_id"], konto["id"], bereich[:40], was, vorher.strip()[:4000], nachher.strip()[:4000], worum.strip()[:300]))
        return verbindung.execute("SELECT count(*) AS n FROM gedaechtnis_korrekturen WHERE konto_id = %s AND verarbeitet_am IS NULL",
                                  (konto["id"],)).fetchone()["n"]


def offene(konto: dict) -> list[dict]:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("SELECT id, bereich, was, vorher, nachher, worum, erstellt_am FROM gedaechtnis_korrekturen "
                                  "WHERE konto_id = %s AND verarbeitet_am IS NULL ORDER BY erstellt_am LIMIT 40", (konto["id"],)).fetchall()


def fruehere(konto: dict, hoechstens: int = 30) -> list[dict]:
    """Schon ausgewertete Korrekturen: Sie helfen, ein Muster zu erkennen, das erst mit einer neuen deutlich wird."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("SELECT bereich, was, worum, left(vorher, 600) AS vorher, left(nachher, 600) AS nachher, erstellt_am "
                                  "FROM gedaechtnis_korrekturen WHERE konto_id = %s AND verarbeitet_am IS NOT NULL "
                                  "ORDER BY erstellt_am DESC LIMIT %s", (konto["id"], hoechstens)).fetchall()


def ausgewertet(konto: dict, nummern: list) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE gedaechtnis_korrekturen SET verarbeitet_am = now() WHERE konto_id = %s AND id = ANY(%s)", (konto["id"], nummern))
