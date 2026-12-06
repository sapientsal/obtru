"""Die Läufe der Agenten speichern und lesen. Jede Person sieht nur ihre eigenen."""

from uuid import UUID

from psycopg.types.json import Jsonb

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


def beende(konto: dict, lauf_id: UUID, ergebnis: str = "", fehler: str = "", vergessen: bool = False, gestoppt: bool = False) -> None:
    """vergessen: Der Lauf hat nichts bewirkt (etwa stündlich nachgeschaut, nichts Neues). Dann bleibt er nicht stehen.
    gestoppt: Die Person hat den Lauf angehalten. Das ist kein Fehler."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        if vergessen and not fehler:
            verbindung.execute("DELETE FROM agent_laeufe WHERE id = %s", (lauf_id,))
            return
        verbindung.execute("UPDATE agent_laeufe SET status = %s, ergebnis = %s, fehler = %s, schritt = '', beendet_am = now(), "
                           "geaendert_am = now() WHERE id = %s",
                           ("gestoppt" if gestoppt else "fehler" if fehler else "fertig", ergebnis[:500],
                            "" if gestoppt else fehler[:500], lauf_id))


def heute(konto: dict) -> dict[str, dict]:
    """Je Agent, wie viele Läufe heute (deutsche Zeit) fertig wurden und wie viele scheiterten."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeilen = verbindung.execute(
            "SELECT agent, count(*) FILTER (WHERE status = 'fertig') AS fertig, count(*) FILTER (WHERE status = 'fehler') AS fehler "
            "FROM agent_laeufe WHERE konto_id = %s AND beendet_am >= date_trunc('day', now() AT TIME ZONE 'Europe/Berlin') "
            "AT TIME ZONE 'Europe/Berlin' GROUP BY agent", (konto["id"],)).fetchall()
    return {z["agent"]: {"fertig": z["fertig"], "fehler": z["fehler"]} for z in zeilen}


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


def lege_plan_an(konto: dict, auftrag: str, schritte: list[dict]) -> UUID:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "INSERT INTO agent_plaene (firma_id, konto_id, auftrag, schritte) VALUES (%s, %s, %s, %s) RETURNING id",
            (konto["firma_id"], konto["id"], auftrag[:2000], Jsonb(schritte))).fetchone()["id"]


def setze_plan(konto: dict, plan_id: UUID, schritte: list[dict], status: str = "laeuft") -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE agent_plaene SET schritte = %s, status = %s, geaendert_am = now(), "
                           "beendet_am = CASE WHEN %s <> 'laeuft' THEN now() END WHERE id = %s",
                           (Jsonb(schritte), status, status, plan_id))


def plaene(konto: dict, hoechstens: int = 5) -> list[dict]:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE agent_plaene SET status = 'fehler', beendet_am = now() WHERE konto_id = %s AND status = 'laeuft' "
                           "AND geaendert_am < now() - make_interval(mins => %s)", (konto["id"], VERGESSEN_MINUTEN))
        verbindung.execute("DELETE FROM agent_plaene WHERE konto_id = %s AND erstellt_am < now() - make_interval(days => %s)",
                           (konto["id"], AUFHEBEN_TAGE))
        return verbindung.execute("SELECT id, auftrag, status, schritte, erstellt_am, beendet_am FROM agent_plaene "
                                  "WHERE konto_id = %s ORDER BY erstellt_am DESC LIMIT %s", (konto["id"], hoechstens)).fetchall()
