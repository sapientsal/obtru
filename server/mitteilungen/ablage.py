"""Abos, Einstellungen und gemeldete Mitteilungen speichern. Jede Person sieht nur ihre eigenen."""

from server.kern.tuer import firmen_verbindung

ARTEN = ("briefing", "braucht_dich", "antworten", "fehler")
AUFHEBEN_TAGE = 30


def speichere_abo(konto: dict, endpunkt: str, p256dh: str, auth: str, geraet: str) -> None:
    """Ein Gerät meldet sich an. Meldet sich dasselbe Gerät erneut, gilt das neue Abo."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("DELETE FROM push_abos WHERE endpunkt = %s", (endpunkt,))
        verbindung.execute("INSERT INTO push_abos (firma_id, konto_id, endpunkt, p256dh, auth, geraet) VALUES (%s, %s, %s, %s, %s, %s)",
                           (konto["firma_id"], konto["id"], endpunkt, p256dh, auth, geraet[:200]))


def loesche_abo(konto: dict, endpunkt: str) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("DELETE FROM push_abos WHERE konto_id = %s AND endpunkt = %s RETURNING id",
                                  (konto["id"], endpunkt)).fetchone() is not None


def abos(konto: dict) -> list[dict]:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("SELECT id, endpunkt, p256dh, auth, geraet, erstellt_am, zuletzt_am FROM push_abos WHERE konto_id = %s "
                                  "ORDER BY erstellt_am", (konto["id"],)).fetchall()


def abo_erreicht(konto: dict, abo_id) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE push_abos SET zuletzt_am = now() WHERE id = %s", (abo_id,))


def abo_weg(konto: dict, abo_id) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("DELETE FROM push_abos WHERE id = %s", (abo_id,))


def einstellungen(konto: dict) -> dict:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute("SELECT aus, ruhe_ab, ruhe_bis FROM mitteilung_einstellungen WHERE konto_id = %s", (konto["id"],)).fetchone()
    return dict(zeile) if zeile else {"aus": [], "ruhe_ab": 21, "ruhe_bis": 7}


def setze_einstellungen(konto: dict, aus: list[str], ruhe_ab: int, ruhe_bis: int) -> dict:
    aus = sorted({art for art in aus if art in ARTEN})
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "INSERT INTO mitteilung_einstellungen (konto_id, firma_id, aus, ruhe_ab, ruhe_bis) VALUES (%s, %s, %s, %s, %s) "
            "ON CONFLICT (konto_id) DO UPDATE SET aus = EXCLUDED.aus, ruhe_ab = EXCLUDED.ruhe_ab, ruhe_bis = EXCLUDED.ruhe_bis",
            (konto["id"], konto["firma_id"], aus, ruhe_ab, ruhe_bis))
    return {"aus": aus, "ruhe_ab": ruhe_ab, "ruhe_bis": ruhe_bis}


def halte_fest(konto: dict, art: str, titel: str, text: str, ziel: str, schluessel: str, status: str) -> bool:
    """Merkt die Mitteilung. False, wenn es zu diesem Schlüssel schon eine gab (dann wird nichts gesendet)."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("DELETE FROM mitteilungen WHERE konto_id = %s AND erstellt_am < now() - make_interval(days => %s)",
                           (konto["id"], AUFHEBEN_TAGE))
        return verbindung.execute(
            "INSERT INTO mitteilungen (firma_id, konto_id, art, titel, text, ziel, schluessel, status) VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (konto_id, schluessel) DO NOTHING RETURNING id",
            (konto["firma_id"], konto["id"], art, titel[:120], text[:400], ziel[:40], schluessel[:200], status)).fetchone() is not None


def gesendet_seit(konto: dict, minuten: int) -> int:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("SELECT count(*) AS n FROM mitteilungen WHERE konto_id = %s AND status = 'gesendet' AND art <> 'probe' "
                                  "AND erstellt_am > now() - make_interval(mins => %s)", (konto["id"], minuten)).fetchone()["n"]


def letzte(konto: dict, hoechstens: int = 20) -> list[dict]:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("SELECT id, art, titel, text, ziel, status, erstellt_am FROM mitteilungen WHERE konto_id = %s "
                                  "ORDER BY erstellt_am DESC LIMIT %s", (konto["id"], hoechstens)).fetchall()
