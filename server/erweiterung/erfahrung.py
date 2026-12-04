"""Was Obtru auf einer Website schon gelernt hat (Entscheidung 046): Unterseiten und Wege.

Aus der Analyse vom 03.12.2026: Der Browser-Agent fand jeden Weg jedes Mal neu, Klick für Klick. Jetzt merkt er sich je
Person und Website, auf welchen Unterseiten er war (dorthin kann er direkt springen) und auf welchem Weg eine Aufgabe
geklappt hat (den geht er wieder, statt zu suchen). Gespeichert werden nur Titel, Adressen ohne Anhängsel und die Namen
angeklickter Stellen; nie Inhalte, nie eingetippte Werte.
"""

import json
import re
from contextvars import ContextVar
from urllib.parse import urlsplit

from server.kern.tuer import firmen_verbindung

SEITEN_JE_WEBSITE = 40
WEGE_JE_WEBSITE = 12
SEITEN_FUER_DEN_KOPF = 14
WEGE_FUER_DEN_KOPF = 3
PROBE: ContextVar[bool] = ContextVar("erweiterung_probe", default=False)      # im Ablauf-Prüfsatz (ablaufprobe.py) wird nichts gelernt und nichts abgelegt
GEHT_WEITER = re.compile(r"^„.{1,80}“ (angeklickt|geöffnet \(.+\))$|^.{3,80} geöffnet$")      # Schritte, die irgendwohin führen; Eingetipptes zählt nicht


def stamm(bereich: str) -> str:
    """Die Website ohne Vorsilben: „secure.booking.com“ und „www.booking.com“ gehören beide zu „booking.com“."""
    return ".".join(bereich.lower().split(".")[-2:])


def ohne_anhang(adresse: str) -> str:
    """Die Adresse ohne Fragezeichen-Teil und Anker: dort stecken oft Sitzungskennungen, die niemand speichern soll."""
    teile = urlsplit(adresse)
    return f"https://{teile.hostname}{teile.path or '/'}" if teile.scheme == "https" and teile.hostname else ""


def weg_aus(schritte: list[str]) -> list[str]:
    """Aus allem, was geschah, nur die Schritte, die geklappt und weitergeführt haben."""
    return [s for s in schritte if GEHT_WEITER.match(s)][:15]


def merke(konto: dict, bereich: str, aufgabe: str, schritte: list[str], besucht: dict[str, str], geklappt: bool) -> None:
    """Hält nach einer Aufgabe fest, welche Seiten Obtru dabei sah und, wenn sie geklappt hat, auf welchem Weg."""
    if PROBE.get():
        return
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        for roh, titel in list(besucht.items())[:30]:
            adresse = ohne_anhang(roh)
            ort = stamm(urlsplit(adresse).hostname or "")
            if not 10 <= len(adresse) <= 500 or not ort:
                continue
            verbindung.execute("INSERT INTO erweiterung_seiten (firma_id, konto_id, bereich, adresse, titel) VALUES (%s, %s, %s, %s, %s) "
                               "ON CONFLICT (konto_id, adresse) DO UPDATE SET zuletzt = now(), titel = CASE WHEN EXCLUDED.titel <> '' THEN EXCLUDED.titel "
                               "ELSE erweiterung_seiten.titel END", (konto["firma_id"], konto["id"], ort, adresse, " ".join(titel.split())[:120]))
        weg, bereich = weg_aus(schritte), stamm(bereich)
        if geklappt and weg and 3 <= len(bereich) <= 253:
            verbindung.execute("INSERT INTO erweiterung_wege (firma_id, konto_id, bereich, aufgabe, weg) VALUES (%s, %s, %s, %s, %s)",
                               (konto["firma_id"], konto["id"], bereich, " ".join(aufgabe.split())[:300] or "?", json.dumps(weg, ensure_ascii=False)))
        for tabelle, spalte, hoechstens in (("erweiterung_seiten", "zuletzt", SEITEN_JE_WEBSITE), ("erweiterung_wege", "erstellt_am", WEGE_JE_WEBSITE)):
            verbindung.execute(f"DELETE FROM {tabelle} WHERE konto_id = %s AND bereich = %s AND id NOT IN (SELECT id FROM {tabelle} WHERE konto_id = %s "
                               f"AND bereich = %s ORDER BY {spalte} DESC LIMIT %s)", (konto["id"], bereich, konto["id"], bereich, hoechstens))


def _aehnlich(a: str, b: str) -> float:
    eins, zwei = (set(re.findall(r"[a-zäöüß0-9]{4,}", text.lower())) for text in (a, b))
    return len(eins & zwei) / len(eins | zwei) if eins and zwei else 0.0


def fuer(konto: dict, bereich: str, aufgabe: str) -> dict:
    """Was der Arbeitskopf zu dieser Website mitbekommt: {unterseiten: [{titel, adresse}], wege: [{aufgabe, weg}]}.
    Die Wege sind die früheren Aufgaben, die der neuen am ähnlichsten sind."""
    if PROBE.get():
        return {"unterseiten": [], "wege": []}
    bereich = stamm(bereich)
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        seiten = verbindung.execute("SELECT titel, adresse FROM erweiterung_seiten WHERE konto_id = %s AND bereich = %s ORDER BY zuletzt DESC LIMIT %s",
                                    (konto["id"], bereich, SEITEN_FUER_DEN_KOPF)).fetchall()
        wege = verbindung.execute("SELECT aufgabe, weg FROM erweiterung_wege WHERE konto_id = %s AND bereich = %s ORDER BY erstellt_am DESC LIMIT %s",
                                  (konto["id"], bereich, WEGE_JE_WEBSITE)).fetchall()
    beste = sorted(wege, key=lambda w: -_aehnlich(w["aufgabe"], aufgabe))[:WEGE_FUER_DEN_KOPF]
    return {"unterseiten": [{"titel": s["titel"], "adresse": s["adresse"]} for s in seiten], "wege": [{"aufgabe": w["aufgabe"], "weg": w["weg"]} for w in beste]}
