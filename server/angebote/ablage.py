"""Angebotslisten und Einstellungen speichern. Jede Person sieht nur ihre eigenen Listen."""

from uuid import UUID

from psycopg.types.json import Jsonb

from server.kern.tuer import firmen_verbindung

UEBERSICHT = ("id, name, typ, quelle, mail_betreff, eingegangen_am, zusammenfassung, fehler, length(daten) AS groesse, "
              "(SELECT count(*) FROM angebot_zuordnungen z WHERE z.liste_id = angebot_listen.id) AS passende")


def speichere(konto: dict, name: str, typ: str, daten: bytes, quelle: str, fahrzeuge: list[dict], zusammenfassung: dict,
              fehler: str = "", mail_kennung: str = "", mail_betreff: str = "", eingegangen_am=None) -> UUID | None:
    """Legt eine Liste an. Gibt None zurück, wenn dieselbe Liste aus derselben Mail schon da ist."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute(
            "INSERT INTO angebot_listen (firma_id, konto_id, name, typ, daten, quelle, mail_kennung, mail_betreff, eingegangen_am, "
            "fahrzeuge, zusammenfassung, fehler) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, COALESCE(%s, now()), %s, %s, %s) "
            "ON CONFLICT (konto_id, mail_kennung, name) DO NOTHING RETURNING id",
            (konto["firma_id"], konto["id"], name[:200], typ[:100], daten, quelle, mail_kennung[:300], mail_betreff[:300], eingegangen_am,
             Jsonb(fahrzeuge), Jsonb(zusammenfassung), fehler[:300])).fetchone()
    return zeile["id"] if zeile else None


def schon_da(konto: dict, mail_kennung: str, name: str) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("SELECT 1 FROM angebot_listen WHERE konto_id = %s AND mail_kennung = %s AND name = %s",
                                  (konto["id"], mail_kennung, name)).fetchone() is not None


def liste(konto: dict, hoechstens: int = 50) -> list[dict]:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(f"SELECT {UEBERSICHT} FROM angebot_listen WHERE konto_id = %s ORDER BY eingegangen_am DESC LIMIT %s",
                                  (konto["id"], hoechstens)).fetchall()


def hole(konto: dict, listen_id: UUID) -> dict | None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(f"SELECT {UEBERSICHT}, daten, fahrzeuge FROM angebot_listen WHERE id = %s AND konto_id = %s",
                                  (listen_id, konto["id"])).fetchone()


def loesche(konto: dict, listen_id: UUID) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("DELETE FROM angebot_listen WHERE id = %s AND konto_id = %s RETURNING id",
                                  (listen_id, konto["id"])).fetchone() is not None


EINSTELLUNGEN = {"listen_von": "", "zuletzt_abgerufen_am": None, "haendler_adresse": "", "haendler_ansicht": "",
                 "haendler_gelesen_am": None, "crm_bcc": "", "unterschrift": ""}


def einstellungen(konto: dict) -> dict:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute(f"SELECT {', '.join(EINSTELLUNGEN)} FROM angebot_einstellungen WHERE konto_id = %s",
                                   (konto["id"],)).fetchone()
    return zeile or dict(EINSTELLUNGEN)


def setze_einstellungen(konto: dict, listen_von: str | None = None, abgerufen: bool = False, **weitere: str) -> None:
    """listen_von und die weiteren Textfelder (haendler_adresse, haendler_ansicht, crm_bcc): None lässt sie, wie sie sind."""
    felder = {"listen_von": listen_von, **{k: v for k, v in weitere.items() if k in EINSTELLUNGEN and k != "listen_von"}}
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("INSERT INTO angebot_einstellungen (konto_id, firma_id) VALUES (%s, %s) ON CONFLICT (konto_id) DO NOTHING",
                           (konto["id"], konto["firma_id"]))
        for feld, wert in felder.items():
            if wert is not None:
                verbindung.execute(f"UPDATE angebot_einstellungen SET {feld} = %s WHERE konto_id = %s", (wert, konto["id"]))
        if abgerufen:
            verbindung.execute("UPDATE angebot_einstellungen SET zuletzt_abgerufen_am = now() WHERE konto_id = %s", (konto["id"],))


def ersetze_haendler(konto: dict, haendler: list[dict]) -> None:
    """Der neue Stand der Händler. Wer nicht mehr in der Ansicht steht, fällt weg."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        for h in haendler:
            verbindung.execute(
                "INSERT INTO angebot_haendler (firma_id, konto_id, schluessel, name, marken, max_km, max_jahre, emails, ansprechpartner, felder) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (konto_id, schluessel) DO UPDATE SET name = EXCLUDED.name, "
                "marken = EXCLUDED.marken, max_km = EXCLUDED.max_km, max_jahre = EXCLUDED.max_jahre, emails = EXCLUDED.emails, "
                "ansprechpartner = EXCLUDED.ansprechpartner, felder = EXCLUDED.felder, gelesen_am = now()",
                (konto["firma_id"], konto["id"], h["schluessel"][:1000], h["name"], h["marken"], h["max_km"], h["max_jahre"],
                 h["emails"], h.get("ansprechpartner", "")[:200], Jsonb(h["felder"])))
        verbindung.execute("DELETE FROM angebot_haendler WHERE konto_id = %s AND NOT (schluessel = ANY(%s))",
                           (konto["id"], [h["schluessel"][:1000] for h in haendler]))
        verbindung.execute("UPDATE angebot_einstellungen SET haendler_gelesen_am = now() WHERE konto_id = %s", (konto["id"],))


def haendler(konto: dict) -> list[dict]:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("SELECT id, name, marken, max_km, max_jahre, emails, ansprechpartner, felder, gelesen_am FROM angebot_haendler "
                                  "WHERE konto_id = %s ORDER BY name", (konto["id"],)).fetchall()


def begriffe(konto: dict) -> list[str]:
    """Namen und Begriffe aus den Angeboten, die Obtru hören und sagen können muss: Marken und Modelle der Listen der
    letzten 30 Tage, Händler und ihre Ansprechpartner."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        listen = verbindung.execute("SELECT zusammenfassung FROM angebot_listen WHERE konto_id = %s "
                                    "AND eingegangen_am > now() - interval '30 days'", (konto["id"],)).fetchall()
        haendler_ = verbindung.execute("SELECT name, ansprechpartner FROM angebot_haendler WHERE konto_id = %s ORDER BY name",
                                       (konto["id"],)).fetchall()
    marken = [m for l in listen for m in (l["zusammenfassung"].get("marken") or {})]
    modelle = [m for l in listen for m in (l["zusammenfassung"].get("modelle") or {})]
    personen = [h["ansprechpartner"] for h in haendler_ if h["ansprechpartner"]]
    return list(dict.fromkeys([*marken, *modelle, *[h["name"] for h in haendler_], *personen]))
