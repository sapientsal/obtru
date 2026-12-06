"""Fragen an Portale und die gelernten Seiten speichern. Jede Person sieht nur ihre eigenen."""

import hashlib
from uuid import UUID

from psycopg.types.json import Jsonb

from server.kern.tuer import firmen_verbindung

SEITEN_HOECHSTENS = 60


def lege_anfrage_an(konto: dict, portal: str, frage: str) -> UUID:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("INSERT INTO portal_anfragen (firma_id, konto_id, portal, frage) VALUES (%s, %s, %s, %s) RETURNING id",
                                  (konto["firma_id"], konto["id"], portal, frage.strip()[:600])).fetchone()["id"]


def melde_schritt(konto: dict, anfrage_id: UUID, schritt: str) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE portal_anfragen SET schritt = %s WHERE id = %s AND konto_id = %s AND status = 'laeuft'",
                           (schritt[:200], anfrage_id, konto["id"]))


def schliesse_anfrage(konto: dict, anfrage_id: UUID, antwort: str = "", quelle: str = "", fehler: str = "") -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "UPDATE portal_anfragen SET status = %s, antwort = %s, quelle = %s, fehler = %s, schritt = '', fertig_am = now() "
            "WHERE id = %s AND konto_id = %s", ("fehler" if fehler else "fertig", antwort[:2000], quelle[:500], fehler[:300], anfrage_id, konto["id"]))


def anfragen(konto: dict, hoechstens: int = 10) -> list[dict]:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "SELECT id, portal, frage, status, schritt, antwort, quelle, fehler, erstellt_am, fertig_am FROM portal_anfragen "
            "WHERE konto_id = %s ORDER BY erstellt_am DESC LIMIT %s", (konto["id"], hoechstens)).fetchall()


def haenge_ab(konto: dict) -> None:
    """Nach einem Neustart des Servers: Anfragen, die noch liefen, sind abgebrochen."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE portal_anfragen SET status = 'fehler', fehler = 'Abgebrochen', fertig_am = now() "
                           "WHERE konto_id = %s AND status = 'laeuft' AND erstellt_am < now() - interval '10 minutes'", (konto["id"],))


def fingerabdruck(ueberschriften: list[str]) -> str:
    return hashlib.sha256("\n".join(ueberschriften).encode()).hexdigest()[:16]


def merke_seite(konto: dict, portal: str, adresse: str, titel: str, inhalt: str, abdruck: str, weg: list[str] | None = None,
                wichtig: bool | None = None) -> bool:
    """Hält fest, was auf einer Seite steht. Gibt True zurück, wenn sie sich seit dem letzten Besuch verändert hat."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        alt = verbindung.execute("SELECT fingerabdruck FROM portal_seiten WHERE konto_id = %s AND portal = %s AND adresse = %s",
                                 (konto["id"], portal, adresse)).fetchone()
        veraendert = alt is not None and bool(alt["fingerabdruck"]) and alt["fingerabdruck"] != abdruck
        verbindung.execute(
            "INSERT INTO portal_seiten (firma_id, konto_id, portal, adresse, titel, inhalt, fingerabdruck, weg, wichtig) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (konto_id, portal, adresse) DO UPDATE SET titel = EXCLUDED.titel, "
            "inhalt = CASE WHEN EXCLUDED.inhalt <> '' THEN EXCLUDED.inhalt ELSE portal_seiten.inhalt END, "
            "fingerabdruck = EXCLUDED.fingerabdruck, gesehen_am = now(), "
            "weg = CASE WHEN %s THEN EXCLUDED.weg ELSE portal_seiten.weg END, "
            "wichtig = CASE WHEN %s THEN EXCLUDED.wichtig ELSE portal_seiten.wichtig END, "
            "veraendert_am = CASE WHEN %s THEN now() ELSE portal_seiten.veraendert_am END",
            (konto["firma_id"], konto["id"], portal, adresse[:500], titel[:200], inhalt[:300], abdruck, Jsonb((weg or [])[:6]), bool(wichtig),
             weg is not None, wichtig is not None, veraendert))
        verbindung.execute(
            "DELETE FROM portal_seiten WHERE konto_id = %s AND portal = %s AND id NOT IN (SELECT id FROM portal_seiten "
            "WHERE konto_id = %s AND portal = %s ORDER BY gesehen_am DESC LIMIT %s)", (konto["id"], portal, konto["id"], portal, SEITEN_HOECHSTENS))
    return veraendert


def vergiss_seite(konto: dict, portal: str, adresse: str) -> None:
    """Eine gelernte Seite gibt es nicht mehr (das Portal hat sich verändert)."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("DELETE FROM portal_seiten WHERE konto_id = %s AND portal = %s AND adresse = %s", (konto["id"], portal, adresse))


def karte(konto: dict, portal: str, nur_wichtige: bool = False) -> list[dict]:
    """Die gelernten Seiten eines Portals: Adresse, Titel, was dort steht, der Weg dorthin und ob sie wichtig ist."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "SELECT adresse, titel, inhalt, weg, wichtig FROM portal_seiten WHERE konto_id = %s AND portal = %s AND inhalt <> '' "
            f"{'AND wichtig ' if nur_wichtige else ''}ORDER BY wichtig DESC, gesehen_am DESC", (konto["id"], portal)).fetchall()


def speichere_stand(konto: dict, portal: str, adresse: str, titel: str, text: str) -> None:
    """Der Text einer Seite, wie Obtru ihn gerade im Hintergrund gelesen hat."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "INSERT INTO portal_staende (firma_id, konto_id, portal, adresse, titel, text) VALUES (%s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (konto_id, portal, adresse) DO UPDATE SET titel = EXCLUDED.titel, text = EXCLUDED.text, geholt_am = now()",
            (konto["firma_id"], konto["id"], portal, adresse[:500], titel[:200], text[:20000]))


def staende(konto: dict, portal: str, hoechstens_stunden: float = 3) -> list[dict]:
    """Die zuletzt geholten Seiten, nicht älter als hoechstens_stunden."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "SELECT adresse, titel, text, geholt_am FROM portal_staende WHERE konto_id = %s AND portal = %s "
            "AND geholt_am > now() - make_interval(secs => %s) ORDER BY geholt_am DESC LIMIT 12",
            (konto["id"], portal, hoechstens_stunden * 3600)).fetchall()


def vergiss_alles(konto: dict, portal: str) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("DELETE FROM portal_staende WHERE konto_id = %s AND portal = %s", (konto["id"], portal))
        verbindung.execute("DELETE FROM portal_seiten WHERE konto_id = %s AND portal = %s", (konto["id"], portal))
        verbindung.execute("DELETE FROM portal_anfragen WHERE konto_id = %s AND portal = %s", (konto["id"], portal))
