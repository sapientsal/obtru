"""Das Gedächtnis lesen und ändern.

Wer darf was:
- Persönliche Einträge sieht und ändert nur die Person selbst.
- Firmeneinträge, die gelten, sieht jeder in der Firma. Ändern und löschen darf die Leitung.
- Einen Vorschlag für die Firma kann jeder machen. Er gilt erst, wenn die Leitung zustimmt.
  Den Vorschlag sehen die Leitung und wer ihn gemacht hat.
- Was die Leitung ausdrücklich sagt, im Kennenlernen erzählt oder selbst schreibt, gilt für die
  Firma sofort. Nur was nebenbei herausgehört wurde, bleibt auch bei ihr ein Vorschlag.

Zeit (Entscheidung 037): Ändern löst den alten Eintrag ab (galt_bis, abgeloest_durch), er bleibt als
„früher“ sichtbar. Beenden heißt: gilt nicht mehr, ohne Nachfolger. Löschen heißt vergessen: Der Eintrag
verschwindet samt seinen früheren Fassungen. Zusammenführen macht aus mehreren Einträgen einen; wiederherstellen
holt einen früheren Eintrag zurück.
"""

from uuid import UUID
from zoneinfo import ZoneInfo

from server.gedaechtnis.arten import ARTEN, HERKUNFT, LEITUNG, gueltig
from server.kern.tuer import firmen_verbindung

SPALTEN = ("id, bereich, art, text, begruendung, herkunft, status, konto_id, von_konto_id, erstellt_am, geaendert_am, "
           "gilt_seit, galt_bis, abgeloest_durch, bestaetigt_am, quelle")
FRUEHER_HOECHSTENS = 50
FRUEHER_IM_GESPRAECH = 8          # so viele abgelöste oder beendete Einträge kennt der Gesprächskopf; der Kern bleibt klein
ORT = ZoneInfo("Europe/Berlin")
MAX_EINTRAEGE_JE_PERSON = 200
MAX_ZEICHEN = 600
GILT_SOFORT_BEI_LEITUNG = ("gesagt", "kennenlernen", "uebernommen", "getippt")


def ist_leitung(konto: dict) -> bool:
    return konto["rolle"] in LEITUNG


def liste(konto: dict) -> dict[str, list[dict]]:
    """Alles, was dieses Konto sehen darf, getrennt nach ich, firma und vorschlaege."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeilen = verbindung.execute(
            f"SELECT g.{SPALTEN.replace(', ', ', g.')}, k.name AS von_name FROM gedaechtnis g "
            "LEFT JOIN konten k ON k.id = g.von_konto_id "
            "WHERE (g.konto_id = %s OR g.bereich = 'firma') AND g.galt_bis IS NULL ORDER BY g.erstellt_am",
            (konto["id"],),
        ).fetchall()
    ergebnis: dict[str, list[dict]] = {"ich": [], "firma": [], "vorschlaege": []}
    for zeile in zeilen:
        if zeile["bereich"] == "ich":
            ergebnis["ich"].append(zeile)
        elif zeile["status"] == "gilt":
            ergebnis["firma"].append(zeile)
        elif ist_leitung(konto) or zeile["von_konto_id"] == konto["id"]:
            ergebnis["vorschlaege"].append(zeile)
    return ergebnis


def frueher(konto: dict) -> list[dict]:
    """Was nicht mehr gilt: abgelöste und beendete Einträge, die dieses Konto sehen darf, neueste zuerst."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            f"SELECT {SPALTEN} FROM gedaechtnis WHERE (konto_id = %s OR (bereich = 'firma' AND status = 'gilt')) AND galt_bis IS NOT NULL "
            "ORDER BY galt_bis DESC LIMIT %s", (konto["id"], FRUEHER_HOECHSTENS)).fetchall()


def lege_an(konto: dict, bereich: str, art: str, text: str, herkunft: str, begruendung: str = "", quelle: str = "") -> UUID | None:
    """Legt einen Eintrag an. Persönliches gilt sofort. Firmenwissen ist zuerst ein Vorschlag,
    außer die Leitung hat es ausdrücklich gesagt oder selbst geschrieben."""
    text = text.strip()
    if not gueltig(bereich, art) or herkunft not in HERKUNFT:
        raise ValueError(f"Unbekannte Art oder Herkunft: {bereich}/{art}/{herkunft}")
    if not text or len(text) > MAX_ZEICHEN:
        raise ValueError(f"Ein Eintrag braucht 1 bis {MAX_ZEICHEN} Zeichen")
    ich = bereich == "ich"
    gilt = ich or (ist_leitung(konto) and herkunft in GILT_SOFORT_BEI_LEITUNG)
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        anzahl = verbindung.execute(
            "SELECT count(*) AS n FROM gedaechtnis WHERE (konto_id = %s OR von_konto_id = %s) AND galt_bis IS NULL",
            (konto["id"], konto["id"])).fetchone()["n"]
        if anzahl >= MAX_EINTRAEGE_JE_PERSON:
            return None
        return verbindung.execute(
            "INSERT INTO gedaechtnis (firma_id, konto_id, von_konto_id, bereich, art, text, begruendung, herkunft, status, quelle) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
            (konto["firma_id"], konto["id"] if ich else None, konto["id"], bereich, art, text,
             begruendung.strip()[:400], herkunft, "gilt" if gilt else "vorschlag", quelle.strip()[:120]),
        ).fetchone()["id"]


def darf_aendern(konto: dict, zeile: dict) -> bool:
    if zeile["bereich"] == "ich":
        return zeile["konto_id"] == konto["id"]
    return ist_leitung(konto) or (zeile["status"] == "vorschlag" and zeile["von_konto_id"] == konto["id"])


def _hole(verbindung, eintrag_id: UUID) -> dict | None:
    return verbindung.execute(f"SELECT {SPALTEN} FROM gedaechtnis WHERE id = %s FOR UPDATE", (eintrag_id,)).fetchone()


def aendere(konto: dict, eintrag_id: UUID, text: str, quelle: str = "", art: str = "") -> bool:
    """Eine neue Fassung löst die alte ab. Die alte bleibt als „früher“ erhalten. Gleicher Text: nur bestätigt.
    art: wenn sich auch die Art ändert, etwa wenn aus einer Idee ein Vorhaben wird."""
    text = text.strip()
    if not text or len(text) > MAX_ZEICHEN:
        raise ValueError(f"Ein Eintrag braucht 1 bis {MAX_ZEICHEN} Zeichen")
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = _hole(verbindung, eintrag_id)
        if zeile is None or zeile["galt_bis"] is not None or not darf_aendern(konto, zeile):
            return False
        art = art if gueltig(zeile["bereich"], art) else zeile["art"]
        if text == zeile["text"] and art == zeile["art"]:
            verbindung.execute("UPDATE gedaechtnis SET bestaetigt_am = now() WHERE id = %s", (eintrag_id,))
            return True
        neu = verbindung.execute(
            "INSERT INTO gedaechtnis (firma_id, konto_id, von_konto_id, bereich, art, text, begruendung, herkunft, status, quelle) "
            "SELECT firma_id, konto_id, von_konto_id, bereich, %s, %s, '', herkunft, status, %s FROM gedaechtnis WHERE id = %s RETURNING id",
            (art, text, quelle.strip()[:120] or zeile["quelle"], eintrag_id)).fetchone()["id"]
        verbindung.execute("UPDATE gedaechtnis SET galt_bis = now(), abgeloest_durch = %s, geaendert_am = now() WHERE id = %s", (neu, eintrag_id))
    return True


def beende(konto: dict, eintrag_id: UUID) -> bool:
    """Gilt nicht mehr, ohne neue Fassung (etwa ein abgeschlossenes Vorhaben). Bleibt als „früher“ sichtbar."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = _hole(verbindung, eintrag_id)
        if zeile is None or zeile["galt_bis"] is not None or not darf_aendern(konto, zeile):
            return False
        verbindung.execute("UPDATE gedaechtnis SET galt_bis = now(), geaendert_am = now() WHERE id = %s", (eintrag_id,))
    return True


def fuehre_zusammen(konto: dict, eintrag_ids: list[UUID], text: str, quelle: str = "") -> bool:
    """Macht aus mehreren Einträgen einen: Die neue Fassung löst alle ab, die alten bleiben als „früher“ sichtbar."""
    text = text.strip()
    if len(eintrag_ids) < 2 or not text or len(text) > MAX_ZEICHEN:
        raise ValueError(f"Zusammenführen braucht mindestens zwei Einträge und 1 bis {MAX_ZEICHEN} Zeichen")
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeilen = [_hole(verbindung, nummer) for nummer in sorted(set(eintrag_ids))]
        if any(z is None or z["galt_bis"] is not None or not darf_aendern(konto, z) for z in zeilen) or len({(z["bereich"], z["status"]) for z in zeilen}) != 1:
            return False
        erster = min(zeilen, key=lambda z: z["gilt_seit"])                   # die neue Fassung gilt, seit das Älteste galt
        neu = verbindung.execute(
            "INSERT INTO gedaechtnis (firma_id, konto_id, von_konto_id, bereich, art, text, begruendung, herkunft, status, quelle, gilt_seit) "
            "SELECT firma_id, konto_id, von_konto_id, bereich, art, %s, '', herkunft, status, %s, gilt_seit FROM gedaechtnis WHERE id = %s RETURNING id",
            (text, quelle.strip()[:120] or erster["quelle"], erster["id"])).fetchone()["id"]
        verbindung.execute("UPDATE gedaechtnis SET galt_bis = now(), abgeloest_durch = %s, geaendert_am = now() WHERE id = ANY(%s)",
                           (neu, [z["id"] for z in zeilen]))
    return True


def stelle_wieder_her(konto: dict, eintrag_id: UUID) -> bool:
    """Macht einen früheren Eintrag wieder gültig (etwa nach einem Aufräumen, das nicht passte). Was ihn abgelöst hat, bleibt daneben stehen."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = _hole(verbindung, eintrag_id)
        if zeile is None or zeile["galt_bis"] is None or not darf_aendern(konto, zeile):
            return False
        verbindung.execute("UPDATE gedaechtnis SET galt_bis = NULL, abgeloest_durch = NULL, bestaetigt_am = now(), geaendert_am = now() WHERE id = %s",
                           (eintrag_id,))
    return True


def bestaetige(konto: dict, eintrag_id: UUID) -> bool:
    """Wurde wieder gesagt: bleibt frisch."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = _hole(verbindung, eintrag_id)
        if zeile is None or zeile["galt_bis"] is not None or not darf_aendern(konto, zeile):
            return False
        verbindung.execute("UPDATE gedaechtnis SET bestaetigt_am = now() WHERE id = %s", (eintrag_id,))
    return True


def loesche(konto: dict, eintrag_id: UUID) -> bool:
    """Vergessen: der Eintrag und alle seine früheren Fassungen verschwinden."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = _hole(verbindung, eintrag_id)
        if zeile is None or not darf_aendern(konto, zeile):
            return False
        verbindung.execute(
            "WITH RECURSIVE kette AS (SELECT id FROM gedaechtnis WHERE id = %s "
            "UNION SELECT g.id FROM gedaechtnis g JOIN kette k ON g.abgeloest_durch = k.id) "
            "DELETE FROM gedaechtnis WHERE id IN (SELECT id FROM kette)", (eintrag_id,))
    return True


def entscheide(konto: dict, eintrag_id: UUID, ja: bool) -> dict | None:
    """Die Leitung macht einen Vorschlag zur Regel oder verwirft ihn."""
    if not ist_leitung(konto):
        return None
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = _hole(verbindung, eintrag_id)
        if zeile is None or zeile["status"] != "vorschlag":
            return None
        if ja:
            verbindung.execute("UPDATE gedaechtnis SET status = 'gilt', geaendert_am = now() WHERE id = %s", (eintrag_id,))
        else:
            verbindung.execute("DELETE FROM gedaechtnis WHERE id = %s", (eintrag_id,))
    return zeile


def herkunft_kurz(zeile: dict) -> str:
    """Woher und seit wann, etwa „seit 28.11.2026, Gespräch vom 28.11.2026“, für das Wissen des Gesprächskopfs."""
    seit = zeile["gilt_seit"].astimezone(ORT).strftime("%d.%m.%Y")
    return f"seit {seit}" + (f", {zeile['quelle']}" if zeile.get("quelle") else "")


def text_aus(ich: list[dict], firma: list[dict], frueher: list[dict] | tuple = ()) -> str:
    """Macht aus Einträgen den Text für den Gesprächskopf. Ohne Datenbank, damit auch der Prüfsatz genau diese Form benutzt.
    frueher: die zuletzt geänderten oder beendeten Einträge, damit Obtru weiß, was nicht mehr gilt und was vorher galt."""
    teile: list[str] = []
    for bereich, zeilen, titel in (("ich", ich, "Über die Person"), ("firma", firma, "Über die Firma")):
        for art, ueberschrift in ARTEN[bereich].items():
            passend = [f"- {zeile['text']} ({herkunft_kurz(zeile)})" for zeile in zeilen if zeile["art"] == art]
            if passend:
                teile.append(f"{titel}, {ueberschrift}:\n" + "\n".join(passend))
    if not teile:
        return ""
    alt = [f"- {zeile['text']} (galt bis {zeile['galt_bis'].astimezone(ORT):%d.%m.%Y})" for zeile in list(frueher)[:FRUEHER_IM_GESPRAECH]]
    if alt:
        teile.append("Früher, gilt nicht mehr (nenn es nur, wenn die Person fragt, was vorher galt oder was sich geändert hat):\n" + "\n".join(alt))
    return ("Gedächtnis (in Klammern: seit wann es gilt und woher du es weißt; fragt die Person, woher du etwas weißt, "
            "sag es so):\n\n" + "\n\n".join(teile))


def als_text(konto: dict) -> str:
    """Das Gedächtnis als Text für den Gesprächskopf: Persönliches und geltende Firmenregeln, mit Zeit und Herkunft,
    dazu das Wenige, was sich zuletzt geändert hat."""
    eintraege = liste(konto)
    return text_aus(eintraege["ich"], eintraege["firma"], frueher(konto)[:FRUEHER_IM_GESPRAECH])
