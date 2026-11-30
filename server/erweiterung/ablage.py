"""Gekoppelte Browser und wartende Aufträge der Chrome-Erweiterung speichern und lesen (Entscheidung 043)."""

from uuid import UUID

from server.kern.tuer import firmen_verbindung, neuer_schluessel, schluessel_hash, system_verbindung

WARTET_STUNDEN = 24                 # so lange wartet ein Auftrag auf einen offenen Chrome
HOECHSTENS_GERAETE = 5


def kopple(konto: dict, name: str = "Chrome") -> str:
    """Legt einen gekoppelten Browser an und gibt seinen Schlüssel zurück. Der steht danach nur noch als Prüfsumme hier."""
    schluessel = neuer_schluessel()
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("INSERT INTO erweiterung_geraete (firma_id, konto_id, name, schluessel_hash) VALUES (%s, %s, %s, %s)",
                           (konto["firma_id"], konto["id"], " ".join(name.split())[:80] or "Chrome", schluessel_hash(schluessel)))
        # die ältesten fallen weg, wenn jemand immer wieder neu koppelt
        verbindung.execute("DELETE FROM erweiterung_geraete WHERE konto_id = %s AND id NOT IN (SELECT id FROM erweiterung_geraete "
                           "WHERE konto_id = %s ORDER BY gekoppelt_am DESC LIMIT %s)", (konto["id"], konto["id"], HOECHSTENS_GERAETE))
    return schluessel


def geraet_zu(schluessel: str) -> dict | None:
    """Wem ein Schlüssel der Erweiterung gehört: {id, firma_id, konto_id}. Über Firmen hinweg, weil die Erweiterung sich nur damit ausweist."""
    with system_verbindung() as verbindung:
        return verbindung.execute("UPDATE erweiterung_geraete SET zuletzt_gesehen_am = now() WHERE schluessel_hash = %s "
                                  "RETURNING id, firma_id, konto_id", (schluessel_hash(schluessel),)).fetchone()


def geraete(konto: dict) -> list[dict]:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("SELECT id, name, gekoppelt_am, zuletzt_gesehen_am FROM erweiterung_geraete WHERE konto_id = %s "
                                  "ORDER BY gekoppelt_am DESC", (konto["id"],)).fetchall()


def trenne(konto: dict, geraet_id: UUID) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("DELETE FROM erweiterung_geraete WHERE id = %s AND konto_id = %s", (geraet_id, konto["id"])).rowcount == 1


def lege_auftrag_an(konto: dict, art: str, adresse: str) -> UUID:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("INSERT INTO erweiterung_auftraege (firma_id, konto_id, art, adresse) VALUES (%s, %s, %s, %s) RETURNING id",
                                  (konto["firma_id"], konto["id"], art, adresse)).fetchone()["id"]


def schliesse_ab(konto: dict, auftrag_id: UUID, fehler: str = "") -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE erweiterung_auftraege SET status = %s, fehler = %s, erledigt_am = now() WHERE id = %s AND konto_id = %s "
                           "AND status = 'wartet'", ("fehler" if fehler else "erledigt", fehler[:300], auftrag_id, konto["id"]))


def wartende(konto: dict) -> list[dict]:
    """Was noch auf einen offenen Chrome wartet, das Älteste zuerst. Zu alte Aufträge verfallen dabei."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE erweiterung_auftraege SET status = 'verfallen', erledigt_am = now() WHERE konto_id = %s AND status = 'wartet' "
                           "AND erstellt_am < now() - make_interval(hours => %s)", (konto["id"], WARTET_STUNDEN))
        return verbindung.execute("SELECT id, art, adresse, erstellt_am FROM erweiterung_auftraege WHERE konto_id = %s AND status = 'wartet' "
                                  "ORDER BY erstellt_am LIMIT 20", (konto["id"],)).fetchall()
