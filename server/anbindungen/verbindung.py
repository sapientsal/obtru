"""Die Verbindung einer Person zu einem fremden Dienst. Zugangsmarken liegen nur verschlüsselt in der Datenbank."""

import json

from server.kern.tuer import firmen_verbindung, oeffne, verschliesse


def speichere(konto: dict, adapter: str, name: str, email: str, marken: dict) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "INSERT INTO verbindungen (firma_id, konto_id, adapter, name, email, marken) VALUES (%s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (konto_id, adapter) DO UPDATE SET name = EXCLUDED.name, email = EXCLUDED.email, marken = EXCLUDED.marken, "
            "status = 'verbunden', fehler = '', verbunden_am = now()",
            (konto["firma_id"], konto["id"], adapter, name[:120], email[:200], verschliesse(json.dumps(marken))))


def marken(konto: dict, adapter: str) -> dict | None:
    """Die entschlüsselten Zugangsmarken, oder None, wenn nichts verbunden ist."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute("SELECT marken FROM verbindungen WHERE konto_id = %s AND adapter = %s", (konto["id"], adapter)).fetchone()
    return json.loads(oeffne(zeile["marken"])) if zeile else None


def setze_marken(konto: dict, adapter: str, neue: dict) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE verbindungen SET marken = %s WHERE konto_id = %s AND adapter = %s",
                           (verschliesse(json.dumps(neue)), konto["id"], adapter))


def melde(konto: dict, adapter: str, fehler: str = "", abgerufen: bool = False) -> None:
    """Hält fest, ob die Verbindung arbeitet. Mit abgerufen wird der Zeitpunkt des letzten Abrufs gesetzt."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "UPDATE verbindungen SET status = %s, fehler = %s, "
            "zuletzt_abgerufen_am = CASE WHEN %s THEN now() ELSE zuletzt_abgerufen_am END WHERE konto_id = %s AND adapter = %s",
            ("fehler" if fehler else "verbunden", fehler[:300], abgerufen, konto["id"], adapter))


def stand(konto: dict) -> dict[str, dict]:
    """Die eigenen Verbindungen, ohne Marken: adapter -> name, email, status, fehler, Zeitpunkte."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeilen = verbindung.execute(
            "SELECT adapter, name, email, status, fehler, verbunden_am, zuletzt_abgerufen_am, postfach FROM verbindungen WHERE konto_id = %s",
            (konto["id"],)).fetchall()
    return {zeile.pop("adapter"): zeile for zeile in zeilen}


def setze_postfach(konto: dict, adapter: str, an: bool) -> bool:
    """Ob Obtru das ganze Postfach dieser Verbindung lesen darf. Das entscheidet die Person selbst."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("UPDATE verbindungen SET postfach = %s WHERE konto_id = %s AND adapter = %s", (an, konto["id"], adapter)).rowcount == 1


def trenne(konto: dict, adapter: str) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("DELETE FROM verbindungen WHERE konto_id = %s AND adapter = %s RETURNING id",
                                  (konto["id"], adapter)).fetchone() is not None
