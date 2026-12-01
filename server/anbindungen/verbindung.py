"""Die Verbindung einer Person zu einem fremden Dienst. Zugangsmarken liegen nur verschlüsselt in der Datenbank.

Bei Postfächern (Outlook, Gmail) kann eine Person mehrere verbinden (Entscheidung 044). Das erste ist das Hauptpostfach
(fach leer); so finden es alle, die nur „das Outlook“ oder „das Gmail“ der Person kennen. Jedes weitere hat eine kurze
Kennung als fach. Wird das Hauptpostfach getrennt, rückt das älteste weitere nach.
"""

import json
import secrets
from uuid import UUID

from server.kern.tuer import firmen_verbindung, oeffne, verschliesse

POSTFACH_ADAPTER = ("outlook", "gmail")
HOECHSTENS_JE_DIENST = 5
_SICHT = "id, adapter, fach, bezeichnung, privat, name, email, status, fehler, verbunden_am, zuletzt_abgerufen_am, postfach"


class ZuViele(ValueError):
    """Mehr Postfächer je Dienst gibt es nicht."""


def speichere(konto: dict, adapter: str, name: str, email: str, marken: dict, fach: str = "", bezeichnung: str = "") -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "INSERT INTO verbindungen (firma_id, konto_id, adapter, fach, bezeichnung, name, email, marken) VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (konto_id, adapter, fach) DO UPDATE SET name = EXCLUDED.name, email = EXCLUDED.email, marken = EXCLUDED.marken, "
            "status = 'verbunden', fehler = '', verbunden_am = now()",
            (konto["firma_id"], konto["id"], adapter, fach, " ".join(bezeichnung.split())[:40], name[:120], email[:200], verschliesse(json.dumps(marken))))


def fach_fuer(konto: dict, adapter: str, email: str, weiteres: bool) -> str:
    """In welches Fach eine neue Anmeldung gehört. Ist diese Adresse schon verbunden, wird jene Verbindung erneuert. Sonst das
    Hauptpostfach, oder mit weiteres (und wenn es schon ein Hauptpostfach gibt) ein neues Fach. Wirft ZuViele an der Grenze."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        vorhanden = verbindung.execute("SELECT fach, lower(email) AS email FROM verbindungen WHERE konto_id = %s AND adapter = %s",
                                       (konto["id"], adapter)).fetchall()
    gleiche = next((v["fach"] for v in vorhanden if email and v["email"] == email.strip().lower()), None)
    if gleiche is not None:
        return gleiche
    if not weiteres or not any(v["fach"] == "" for v in vorhanden):
        return ""
    if len(vorhanden) >= HOECHSTENS_JE_DIENST:
        raise ZuViele(f"Mehr als {HOECHSTENS_JE_DIENST} Postfächer je Dienst gehen nicht")
    return secrets.token_hex(4)


def marken(konto: dict, adapter: str, fach: str = "") -> dict | None:
    """Die entschlüsselten Zugangsmarken, oder None, wenn nichts verbunden ist."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute("SELECT marken FROM verbindungen WHERE konto_id = %s AND adapter = %s AND fach = %s",
                                   (konto["id"], adapter, fach)).fetchone()
    return json.loads(oeffne(zeile["marken"])) if zeile else None


def setze_marken(konto: dict, adapter: str, neue: dict, fach: str = "") -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE verbindungen SET marken = %s WHERE konto_id = %s AND adapter = %s AND fach = %s",
                           (verschliesse(json.dumps(neue)), konto["id"], adapter, fach))


def melde(konto: dict, adapter: str, fehler: str = "", abgerufen: bool = False, fach: str = "") -> None:
    """Hält fest, ob die Verbindung arbeitet. Mit abgerufen wird der Zeitpunkt des letzten Abrufs gesetzt."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "UPDATE verbindungen SET status = %s, fehler = %s, "
            "zuletzt_abgerufen_am = CASE WHEN %s THEN now() ELSE zuletzt_abgerufen_am END WHERE konto_id = %s AND adapter = %s AND fach = %s",
            ("fehler" if fehler else "verbunden", fehler[:300], abgerufen, konto["id"], adapter, fach))


def stand(konto: dict) -> dict[str, dict]:
    """Die eigenen Verbindungen, ohne Marken: adapter -> name, email, status, fehler, Zeitpunkte. Bei Postfächern das Hauptpostfach."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeilen = verbindung.execute(f"SELECT {_SICHT} FROM verbindungen WHERE konto_id = %s AND fach = ''", (konto["id"],)).fetchall()
    return {zeile.pop("adapter"): zeile for zeile in zeilen}


def postfaecher(konto: dict) -> list[dict]:
    """Alle verbundenen Postfächer der Person (Outlook und Gmail), ohne Marken: je Dienst das Hauptpostfach zuerst, dann nach Alter."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(f"SELECT {_SICHT} FROM verbindungen WHERE konto_id = %s AND adapter = ANY(%s) "
                                  "ORDER BY adapter DESC, fach <> '', verbunden_am", (konto["id"], list(POSTFACH_ADAPTER))).fetchall()


def postfach(konto: dict, verbindung_id: UUID) -> dict | None:
    """Ein Postfach der Person nach seiner Nummer."""
    return next((fach for fach in postfaecher(konto) if fach["id"] == verbindung_id), None)


def benenne(konto: dict, verbindung_id: UUID, bezeichnung: str | None = None, privat: bool | None = None) -> bool:
    """Gibt einem Postfach seinen Namen und sagt, ob es privat ist. Das entscheidet die Person selbst."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "UPDATE verbindungen SET bezeichnung = coalesce(%s, bezeichnung), privat = coalesce(%s, privat) "
            "WHERE id = %s AND konto_id = %s AND adapter = ANY(%s)",
            (None if bezeichnung is None else " ".join(bezeichnung.split())[:40], privat, verbindung_id, konto["id"], list(POSTFACH_ADAPTER))).rowcount == 1


def setze_postfach(konto: dict, adapter: str, an: bool, fach: str = "") -> bool:
    """Ob Obtru das ganze Postfach dieser Verbindung lesen darf. Das entscheidet die Person selbst."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("UPDATE verbindungen SET postfach = %s WHERE konto_id = %s AND adapter = %s AND fach = %s",
                                  (an, konto["id"], adapter, fach)).rowcount == 1


def trenne(konto: dict, adapter: str, fach: str = "") -> bool:
    """Löscht die Verbindung. War es das Hauptpostfach und gibt es weitere, rückt das älteste nach."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        weg = verbindung.execute("DELETE FROM verbindungen WHERE konto_id = %s AND adapter = %s AND fach = %s RETURNING id",
                                 (konto["id"], adapter, fach)).fetchone() is not None
        if weg and fach == "":
            verbindung.execute("UPDATE verbindungen SET fach = '' WHERE id = (SELECT id FROM verbindungen WHERE konto_id = %s AND adapter = %s "
                               "ORDER BY verbunden_am LIMIT 1)", (konto["id"], adapter))
    return weg
