"""Aufgaben und Zusagen lesen und ändern.

Wer darf was:
- Mitarbeiter sehen eigene Aufgaben und geben nur sich selbst welche.
- Inhaber und Führungskraft sehen alle Aufgaben der Firma und dürfen jedem welche geben.
- Abhaken darf, wer die Aufgabe erledigen soll, und die Leitung.
- Ändern und löschen darf, wer sie angelegt hat, und die Leitung.
- Ein Vorschlag (von Obtru herausgehört) gehört der Person aus dem Gespräch.
  Nur sie sieht ihn und entscheidet, ob er zur Aufgabe wird.
"""

from datetime import date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from server.kern.tuer import firmen_verbindung

ARTEN = ("aufgabe", "zusage")
HERKUNFT = ("getippt", "gesagt", "nebenbei", "meeting", "anruf")
LEITUNG = ("inhaber", "fuehrungskraft")
MAX_ZEICHEN = 300
MAX_OFFEN_JE_PERSON = 300
ERLEDIGTE_TAGE = 14
_SPALTEN = ("a.id, a.titel, a.art, a.status, a.herkunft, a.faellig_am, a.erledigt_am, a.erstellt_am, a.geaendert_am, "
            "a.fuer_konto_id, a.von_konto_id")


def heute() -> date:
    """Der heutige Tag in Deutschland. Der Server selbst läuft in Weltzeit."""
    return datetime.now(ZoneInfo("Europe/Berlin")).date()


def ist_leitung(konto: dict) -> bool:
    return konto["rolle"] in LEITUNG


def liste(konto: dict) -> list[dict]:
    """Alles, was dieses Konto sehen darf: Vorschläge zuerst, dann nach Frist. Erledigtes nur der letzten Tage."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            f"SELECT {_SPALTEN}, f.name AS fuer_name, v.name AS von_name FROM aufgaben a "
            "JOIN konten f ON f.id = a.fuer_konto_id LEFT JOIN konten v ON v.id = a.von_konto_id "
            "WHERE (a.von_konto_id = %(ich)s OR (a.status <> 'vorschlag' AND (%(leitung)s OR a.fuer_konto_id = %(ich)s))) "
            "AND (a.status <> 'erledigt' OR a.erledigt_am > now() - make_interval(days => %(tage)s)) "
            "ORDER BY (a.status = 'vorschlag') DESC, (a.status = 'erledigt'), a.faellig_am NULLS LAST, a.erstellt_am",
            {"ich": konto["id"], "leitung": ist_leitung(konto), "tage": ERLEDIGTE_TAGE},
        ).fetchall()


def personen(konto: dict) -> list[dict]:
    """Wem dieses Konto Aufgaben geben darf: die Leitung jedem in der Firma, alle anderen nur sich selbst."""
    if not ist_leitung(konto):
        return [{"id": konto["id"], "name": konto["name"]}]
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("SELECT id, name FROM konten WHERE aktiv ORDER BY (id = %s) DESC, name", (konto["id"],)).fetchall()


def _pruefe_titel(titel: str) -> str:
    titel = " ".join(titel.split())
    if not titel or len(titel) > MAX_ZEICHEN:
        raise ValueError(f"Eine Aufgabe braucht 1 bis {MAX_ZEICHEN} Zeichen")
    return titel


def _pruefe_person(verbindung, konto: dict, fuer: UUID | None) -> UUID:
    if fuer is None or fuer == konto["id"]:
        return konto["id"]
    if not ist_leitung(konto):
        raise ValueError("Aufgaben für andere vergibt nur die Leitung")
    if verbindung.execute("SELECT 1 FROM konten WHERE id = %s AND aktiv", (fuer,)).fetchone() is None:
        raise ValueError("Diese Person gibt es in deiner Firma nicht")
    return fuer


def lege_an(konto: dict, titel: str, fuer: UUID | None = None, faellig_am: date | None = None, art: str = "aufgabe",
            herkunft: str = "getippt", vorschlag: bool = False) -> UUID | None:
    """Legt eine Aufgabe an. Gibt None zurück, wenn die Person schon zu viele offene hat."""
    titel = _pruefe_titel(titel)
    if art not in ARTEN or herkunft not in HERKUNFT:
        raise ValueError(f"Unbekannte Art oder Herkunft: {art}/{herkunft}")
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        fuer = _pruefe_person(verbindung, konto, fuer)
        offen = verbindung.execute(
            "SELECT count(*) AS n FROM aufgaben WHERE status <> 'erledigt' AND (fuer_konto_id = %s OR von_konto_id = %s)",
            (fuer, konto["id"])).fetchone()["n"]
        if offen >= MAX_OFFEN_JE_PERSON:
            return None
        return verbindung.execute(
            "INSERT INTO aufgaben (firma_id, fuer_konto_id, von_konto_id, titel, art, status, herkunft, faellig_am) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
            (konto["firma_id"], fuer, konto["id"], titel, art, "vorschlag" if vorschlag else "offen", herkunft, faellig_am),
        ).fetchone()["id"]


def darf_aendern(konto: dict, zeile: dict) -> bool:
    if zeile["status"] == "vorschlag":
        return zeile["von_konto_id"] == konto["id"]
    return ist_leitung(konto) or zeile["von_konto_id"] == konto["id"]


def darf_abhaken(konto: dict, zeile: dict) -> bool:
    return zeile["status"] != "vorschlag" and (ist_leitung(konto) or zeile["fuer_konto_id"] == konto["id"])


def _hole(verbindung, aufgabe_id: UUID) -> dict | None:
    return verbindung.execute(f"SELECT {_SPALTEN} FROM aufgaben a WHERE a.id = %s FOR UPDATE", (aufgabe_id,)).fetchone()


def aendere(konto: dict, aufgabe_id: UUID, aenderungen: dict) -> bool:
    """Ändert titel, faellig_am oder fuer. Nur die genannten Felder werden angefasst."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = _hole(verbindung, aufgabe_id)
        if zeile is None or not darf_aendern(konto, zeile):
            return False
        titel = _pruefe_titel(aenderungen["titel"]) if "titel" in aenderungen else zeile["titel"]
        faellig = aenderungen["faellig_am"] if "faellig_am" in aenderungen else zeile["faellig_am"]
        fuer = _pruefe_person(verbindung, konto, aenderungen["fuer"]) if "fuer" in aenderungen else zeile["fuer_konto_id"]
        verbindung.execute(
            "UPDATE aufgaben SET titel = %s, faellig_am = %s, fuer_konto_id = %s, geaendert_am = now() WHERE id = %s",
            (titel, faellig, fuer, aufgabe_id))
    return True


def setze_erledigt(konto: dict, aufgabe_id: UUID, erledigt: bool) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = _hole(verbindung, aufgabe_id)
        if zeile is None or not darf_abhaken(konto, zeile):
            return False
        verbindung.execute(
            "UPDATE aufgaben SET status = %s, erledigt_am = CASE WHEN %s THEN now() END, geaendert_am = now() WHERE id = %s",
            ("erledigt" if erledigt else "offen", erledigt, aufgabe_id))
    return True


def loesche(konto: dict, aufgabe_id: UUID) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = _hole(verbindung, aufgabe_id)
        if zeile is None or not darf_aendern(konto, zeile):
            return False
        verbindung.execute("DELETE FROM aufgaben WHERE id = %s", (aufgabe_id,))
    return True


def entscheide(konto: dict, aufgabe_id: UUID, ja: bool) -> dict | None:
    """Wer den Vorschlag bekommen hat, übernimmt ihn als Aufgabe oder verwirft ihn."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = _hole(verbindung, aufgabe_id)
        if zeile is None or zeile["status"] != "vorschlag" or zeile["von_konto_id"] != konto["id"]:
            return None
        if ja:
            verbindung.execute("UPDATE aufgaben SET status = 'offen', geaendert_am = now() WHERE id = %s", (aufgabe_id,))
        else:
            verbindung.execute("DELETE FROM aufgaben WHERE id = %s", (aufgabe_id,))
    return zeile


def als_text(konto: dict, hoechstens: int = 25) -> str:
    """Die eigenen offenen Aufgaben als Text für den Gesprächskopf."""
    eigene = [a for a in liste(konto) if a["status"] == "offen" and a["fuer_konto_id"] == konto["id"]][:hoechstens]
    zeilen = []
    for aufgabe in eigene:
        frist = f" (fällig am {aufgabe['faellig_am'].strftime('%d.%m.%Y')})" if aufgabe["faellig_am"] else ""
        zeilen.append(f"- {'Zusage: ' if aufgabe['art'] == 'zusage' else ''}{aufgabe['titel']}{frist}")
    return "\n".join(zeilen)


def ueberblick(konto: dict) -> list[dict]:
    """Für das Mitdenken: die eigenen offenen Aufgaben, Zusagen und Vorschläge mit ihren Daten."""
    return [{"titel": a["titel"], "art": a["art"], "nur_vorschlag": a["status"] == "vorschlag",
             "faellig_am": a["faellig_am"].isoformat() if a["faellig_am"] else None, "seit": a["erstellt_am"].date().isoformat()}
            for a in liste(konto) if a["status"] != "erledigt" and (a["fuer_konto_id"] == konto["id"] or a["status"] == "vorschlag")]


def folgen_aus_anrufen(konto: dict, seit: date) -> dict[UUID, dict]:
    """Für die Leitung: je Person, wie viele Aufgaben aus ihren Anrufen seit dem Tag erledigt, offen und überfällig sind.
    Nur Zahlen, keine Titel. Wer nicht leitet, bekommt nichts."""
    if not ist_leitung(konto):
        return {}
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeilen = verbindung.execute(
            "SELECT fuer_konto_id, count(*) FILTER (WHERE status = 'erledigt') AS erledigt, count(*) FILTER (WHERE status = 'offen') AS offen, "
            "count(*) FILTER (WHERE status = 'offen' AND faellig_am < %s) AS ueberfaellig FROM aufgaben "
            "WHERE herkunft = 'anruf' AND erstellt_am >= %s GROUP BY fuer_konto_id", (heute(), seit)).fetchall()
    return {z["fuer_konto_id"]: {"erledigt": z["erledigt"], "offen": z["offen"], "ueberfaellig": z["ueberfaellig"]} for z in zeilen}


def wartet_text(konto: dict) -> str:
    """Für den Gesprächskopf: Aufgaben-Vorschläge, die auf ein Ja dieses Kontos warten."""
    return "\n".join(f"- Vorschlag für eine Aufgabe: {a['titel']}" for a in liste(konto) if a["status"] == "vorschlag")
