"""Die Läufe der Agenten speichern und lesen. Jede Person sieht nur ihre eigenen."""

from uuid import UUID

from server.kern.tuer import firmen_verbindung

SPALTEN = ("id, agent, aufgabe, status, schritt, fortschritt, gesamt, ergebnis, fehler, plan_id, begonnen_am, geaendert_am, "
           "beendet_am")
AUFHEBEN_TAGE = 30
VERGESSEN_MINUTEN = 60          # ein Lauf, der so lange nichts gemeldet hat, ist abgebrochen (etwa durch einen Neustart)


def beginne(konto: dict, agent: str, aufgabe: str, plan_id: UUID | None = None) -> UUID:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "INSERT INTO agent_laeufe (firma_id, konto_id, agent, aufgabe, plan_id) VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (konto["firma_id"], konto["id"], agent, aufgabe[:200], plan_id)).fetchone()["id"]


def schritt(konto: dict, lauf_id: UUID, text: str, fortschritt: int | None = None, gesamt: int | None = None) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE agent_laeufe SET schritt = %s, fortschritt = %s, gesamt = %s, geaendert_am = now() "
                           "WHERE id = %s AND status = 'laeuft'", (text[:300], fortschritt, gesamt, lauf_id))


def beende(konto: dict, lauf_id: UUID, ergebnis: str = "", fehler: str = "", vergessen: bool = False) -> None:
    """vergessen: Der Lauf hat nichts bewirkt (etwa stündlich nachgeschaut, nichts Neues). Dann bleibt er nicht stehen."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        if vergessen and not fehler:
            verbindung.execute("DELETE FROM agent_laeufe WHERE id = %s", (lauf_id,))
            return
        verbindung.execute("UPDATE agent_laeufe SET status = %s, ergebnis = %s, fehler = %s, schritt = '', beendet_am = now(), "
                           "geaendert_am = now() WHERE id = %s",
                           ("fehler" if fehler else "fertig", ergebnis[:500], fehler[:500], lauf_id))


def laeufe(konto: dict, hoechstens: int = 60) -> list[dict]:
    """Die letzten Läufe, neueste zuerst. Räumt dabei Altes auf und schließt Läufe, die nicht mehr leben."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("DELETE FROM agent_laeufe WHERE konto_id = %s AND begonnen_am < now() - make_interval(days => %s)",
                           (konto["id"], AUFHEBEN_TAGE))
        verbindung.execute("UPDATE agent_laeufe SET status = 'fehler', fehler = 'Unterbrochen (etwa durch einen Neustart)', "
                           "beendet_am = now() WHERE konto_id = %s AND status = 'laeuft' "
                           "AND geaendert_am < now() - make_interval(mins => %s)", (konto["id"], VERGESSEN_MINUTEN))
        return verbindung.execute(f"SELECT {SPALTEN} FROM agent_laeufe WHERE konto_id = %s ORDER BY begonnen_am DESC LIMIT %s",
                                  (konto["id"], hoechstens)).fetchall()
