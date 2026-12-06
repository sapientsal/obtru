"""Vorgänge speichern und lesen: gesendete Mails, auf die eine Antwort gebraucht wird."""

from datetime import date, datetime, timedelta
from uuid import UUID

from psycopg.types.json import Jsonb

from server.kern.tuer import firmen_verbindung

FRIST_TAGE = 3
HOECHSTENS = 2
_SPALTEN = ("id, status, faden, betreff, an, an_name, seit, frist_tage, faellig_am, versuche, hoechstens, entwurf_id, verlauf, "
            "erstellt_am, abgeschlossen_am")


def plus_werktage(tag: date, anzahl: int) -> date:
    """Ein Tag einige Werktage später. Samstag und Sonntag zählen nicht."""
    while anzahl > 0:
        tag += timedelta(days=1)
        if tag.weekday() < 5:
            anzahl -= 1
    return tag


def eintrag(text: str, wann: datetime | None = None) -> dict:
    return {"am": (wann or datetime.now()).date().isoformat(), "text": text}


def lege_an(konto: dict, faden: str, betreff: str, an: list[str], an_name: str, seit: datetime,
            frist_tage: int = FRIST_TAGE, hoechstens: int = HOECHSTENS) -> UUID | None:
    """Legt einen Vorgang an. Gibt None zurück, wenn derselbe Verlauf schon im Blick ist."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        if faden and verbindung.execute("SELECT 1 FROM post_vorgaenge WHERE konto_id = %s AND faden = %s AND status IN ('wartet', 'entwurf')",
                                        (konto["id"], faden)).fetchone():
            return None
        return verbindung.execute(
            "INSERT INTO post_vorgaenge (firma_id, konto_id, faden, betreff, an, an_name, seit, frist_tage, faellig_am, hoechstens, verlauf) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
            (konto["firma_id"], konto["id"], faden, betreff[:300], Jsonb(an[:20]), an_name[:120], seit, frist_tage,
             plus_werktage(seit.date(), frist_tage), hoechstens, Jsonb([eintrag("Mail gesendet", seit)]))).fetchone()["id"]


def liste(konto: dict, auch_abgeschlossene_tage: int = 7) -> list[dict]:
    """Laufende Vorgänge und solche, die in den letzten Tagen abgeschlossen wurden."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            f"SELECT {_SPALTEN} FROM post_vorgaenge WHERE konto_id = %s AND (status IN ('wartet', 'entwurf') "
            "OR abgeschlossen_am > now() - make_interval(days => %s)) ORDER BY (status IN ('wartet', 'entwurf')) DESC, faellig_am, erstellt_am",
            (konto["id"], auch_abgeschlossene_tage)).fetchall()


def laufende(konto: dict) -> list[dict]:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(f"SELECT {_SPALTEN} FROM post_vorgaenge WHERE konto_id = %s AND status IN ('wartet', 'entwurf') "
                                  "ORDER BY erstellt_am", (konto["id"],)).fetchall()


def hole(konto: dict, vorgang_id: UUID) -> dict | None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(f"SELECT {_SPALTEN} FROM post_vorgaenge WHERE id = %s AND konto_id = %s", (vorgang_id, konto["id"])).fetchone()


def setze(konto: dict, vorgang_id: UUID, notiz: str | None = None, **werte) -> None:
    """Ändert einzelne Felder und hängt, wenn gegeben, eine Zeile an den Verlauf an."""
    erlaubt = {"status", "faden", "seit", "faellig_am", "versuche", "entwurf_id", "abgeschlossen_am"}
    felder = {feld: wert for feld, wert in werte.items() if feld in erlaubt}
    teile = [f"{feld} = %s" for feld in felder]
    if notiz:
        teile.append("verlauf = verlauf || %s")
    if not teile:
        return
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(f"UPDATE post_vorgaenge SET {', '.join(teile)} WHERE id = %s AND konto_id = %s",
                           (*felder.values(), *([Jsonb([eintrag(notiz)])] if notiz else []), vorgang_id, konto["id"]))


def antwort_seit(konto: dict, faden: str, seit: datetime) -> dict | None:
    """Die erste eingegangene Mail im Verlauf nach einem Zeitpunkt, oder None."""
    if not faden:
        return None
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "SELECT von_name, von_email, zeit FROM post_mails WHERE konto_id = %s AND faden = %s AND ordner = 'eingang' AND zeit > %s "
            "ORDER BY zeit LIMIT 1", (konto["id"], faden, seit)).fetchone()


def letzte_eigene(konto: dict, faden: str) -> dict | None:
    """Die zuletzt gesendete eigene Mail im Verlauf. Auf sie bezieht sich das Nachfassen."""
    if not faden:
        return None
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "SELECT id, zeit FROM post_mails WHERE konto_id = %s AND faden = %s AND ordner = 'gesendet' ORDER BY zeit DESC LIMIT 1",
            (konto["id"], faden)).fetchone()


def finde_faden(konto: dict, betreff: str, an: list[str], seit: datetime) -> str:
    """Für eine neue Mail, deren Verlauf noch unbekannt war: die gesendete Mail mit gleichem Betreff und Empfänger."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute(
            "SELECT faden FROM post_mails WHERE konto_id = %s AND ordner = 'gesendet' AND betreff = %s AND an ?| %s "
            "AND zeit > %s - interval '10 minutes' AND faden <> '' ORDER BY zeit LIMIT 1",
            (konto["id"], betreff, an, seit)).fetchone()
    return zeile["faden"] if zeile else ""
