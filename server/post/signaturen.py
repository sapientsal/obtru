"""Die Signaturen der Postfächer: erkennen, merken, bestätigen und beim Senden anhängen (Entscheidung 051).

Erkannt wird aus den eigenen gesendeten Mails des Postfachs. Angehängt wird eine Signatur erst, wenn die Person sie
einmal bestätigt hat. Jedes Postfach hat seine eigene.
"""

import asyncio
import base64
from uuid import UUID

from psycopg.types.json import Jsonb

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from server.kern.tuer import firmen_verbindung, protokolliere
from server.post import faecher, signatur

MAILS = 12
MAX_BILDER = 6
MAX_BILD_BYTES = 300 * 1024
BILD_ARTEN = ("image/png", "image/jpeg", "image/gif")


def hole(konto: dict, verbindung_id: UUID) -> dict | None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute("SELECT status, html, text, bilder, erkannt_am, bestaetigt_am FROM post_signaturen "
                                   "WHERE verbindung_id = %s AND konto_id = %s", (verbindung_id, konto["id"])).fetchone()
    return zeile


def merke(konto: dict, verbindung_id: UUID, fund: dict | None, bilder: list[dict]) -> str:
    """Speichert, was erkannt wurde. Eine bestätigte Signatur bleibt bestätigt, wenn sie sich nicht geändert hat; eine neue
    wartet wieder auf das Ja. Gibt den Status zurück."""
    alt = hole(konto, verbindung_id)
    if fund is None:
        status, werte = ("keine" if alt is None or alt["status"] == "keine" else alt["status"]), None
        if alt is not None and status != "keine":
            return status                                  # nichts Neues gefunden: die bisherige bleibt
    else:
        gleich = alt is not None and alt["html"] == fund["html"]
        status = alt["status"] if gleich and alt["status"] in ("bestaetigt", "aus") else "vorschlag"
        werte = [{"cid": b["cid"], "name": b["name"], "typ": b["typ"], "daten": base64.b64encode(b["daten"]).decode()} for b in bilder]
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "INSERT INTO post_signaturen (firma_id, konto_id, verbindung_id, status, html, text, bilder) VALUES (%s, %s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (verbindung_id) DO UPDATE SET status = EXCLUDED.status, html = EXCLUDED.html, text = EXCLUDED.text, "
            "bilder = EXCLUDED.bilder, erkannt_am = now()",
            (konto["firma_id"], konto["id"], verbindung_id, status, (fund or {}).get("html", ""), (fund or {}).get("text", "")[:4000], Jsonb(werte or [])))
    return status


def setze_status(konto: dict, verbindung_id: UUID, status: str) -> bool:
    """Das Ja der Person („bestaetigt“) oder ihr Nein („aus“). Nur, wenn es eine erkannte Signatur gibt."""
    if status not in ("bestaetigt", "aus"):
        raise ValueError("Unbekannter Status")
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        geaendert = verbindung.execute(
            "UPDATE post_signaturen SET status = %s, bestaetigt_am = CASE WHEN %s = 'bestaetigt' THEN now() ELSE bestaetigt_am END "
            "WHERE verbindung_id = %s AND konto_id = %s AND status IN ('vorschlag', 'bestaetigt', 'aus')",
            (status, status, verbindung_id, konto["id"])).rowcount == 1
    if geaendert:
        protokolliere(konto["firma_id"], "post", "signatur_bestaetigt" if status == "bestaetigt" else "signatur_aus", konto["id"],
                      einzelheiten={"postfach": str(verbindung_id)})
    return geaendert


def _bilder(zeile: dict) -> list[dict]:
    return [{**bild, "daten": base64.b64decode(bild["daten"])} for bild in zeile["bilder"]]


def _passende(gefunden: list[dict], cids: list[str]) -> list[dict]:
    """Nur die Bilder, die in der Signatur vorkommen, und nur in vernünftiger Art und Größe."""
    gut = [bild for bild in gefunden if bild["cid"] in cids and bild["typ"] in BILD_ARTEN and 0 < len(bild["daten"]) <= MAX_BILD_BYTES]
    return list({bild["cid"]: bild for bild in gut}.values())[:MAX_BILDER]


async def _lies(konto: dict, fach: dict) -> tuple[dict | None, list[dict]]:
    if fach["adapter"] == faecher.GMAIL:
        zugang = await asyncio.to_thread(anbindungen.gmail_zugang, konto, fach["fach"])
        if zugang is None:
            raise LookupError("Gmail ist nicht verbunden oder das App-Passwort gilt nicht mehr")
        mails = await asyncio.to_thread(anbieter.gmail.gesendete_html, zugang[0], zugang[1], MAILS)
        fund = signatur.finde([mail["html"] for mail in mails])
        return fund, _passende(mails[fund["nummer"]]["bilder"], fund["cids"]) if fund else []
    zugang = await faecher.outlook_zugang(konto, fach)
    if zugang is None:
        raise LookupError("Das Postfach ist nicht verbunden oder die Anmeldung gilt nicht mehr")
    mails = await anbieter.microsoft.gesendete_html(zugang, MAILS)
    fund = signatur.finde([mail["html"] for mail in mails])
    if not fund or not fund["cids"]:
        return fund, []
    return fund, _passende(await anbieter.microsoft.eingebettete(zugang, mails[fund["nummer"]]["fremd_id"]), fund["cids"])


async def erkenne(konto: dict, fach: dict) -> str:
    """Liest die Signatur eines Postfachs aus den eigenen gesendeten Mails ab und merkt sie sich. Gibt den Status zurück."""
    fund, bilder = await _lies(konto, fach)
    if fund:
        fund["html"] = signatur.ohne_fehlende_bilder(fund["html"], [bild["cid"] for bild in bilder])
    status = await asyncio.to_thread(merke, konto, fach["id"], fund, bilder)
    await asyncio.to_thread(protokolliere, konto["firma_id"], "post", "signatur_erkannt", konto["id"],
                            einzelheiten={"postfach": fach["adapter"], "gefunden": bool(fund), "bilder": len(bilder)})
    return status


async def erkenne_einmal(konto: dict, fach: dict) -> None:
    """Beim Abrufen: ein einziges Mal je Postfach nachsehen, ob es eine Signatur gibt. Ein Fehler hält den Abruf nicht auf."""
    if await asyncio.to_thread(hole, konto, fach["id"]) is not None:
        return
    try:
        await erkenne(konto, fach)
    except Exception:
        pass


def zum_senden(konto: dict, fach: dict, text: str) -> dict | None:
    """Der Entwurf mit der bestätigten Signatur des Postfachs (text, html, bilder), oder None, wenn keine bestätigt ist."""
    zeile = hole(konto, fach["id"])
    if zeile is None or zeile["status"] != "bestaetigt":
        return None
    return {**signatur.haenge_an(text, zeile), "bilder": _bilder(zeile)}


def zeige(konto: dict, fach: dict) -> dict:
    """Die Signatur eines Postfachs für die Person: Status, Text und die Gestaltung zum Ansehen (Bilder gleich mit drin)."""
    zeile = hole(konto, fach["id"])
    grund = {"postfach": fach["id"], "name": faecher.name(fach), "dienst": fach["adapter"]}
    if zeile is None or zeile["status"] == "keine":
        return {**grund, "status": "keine" if zeile else "offen", "text": "", "html": ""}
    ansicht = zeile["html"]
    for bild in zeile["bilder"]:
        ansicht = ansicht.replace(f'cid:{bild["cid"]}', f'data:{bild["typ"]};base64,{bild["daten"]}')
    return {**grund, "status": zeile["status"], "text": zeile["text"], "html": ansicht}
