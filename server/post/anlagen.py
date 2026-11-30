"""Anhänge zum Antworten: lesen, was die Mail mitgebracht hat, und Formulare ausgefüllt beilegen.

Die Inhalte kommen frisch von Microsoft und gehen nur an den Arbeitskopf.
Welche Stelle eines Formulars wohin gehört, findet das Programm. Die KI sagt
nur, welcher Wert in welches Feld kommt. Was sie nicht sicher weiß, bleibt leer.
"""

import asyncio
from uuid import UUID

from server.anbieter import tuer as anbieter
from server.post import dateien, formular

LESEN_HOECHSTENS = 4                       # so viele Anhänge liest der Arbeitskopf je Mail
LESEN_JE_DATEI = 4 * 1024 * 1024
LESEN_ZUSAMMEN = 10 * 1024 * 1024
SEITEN_HOECHSTENS = 30
ENDUNGEN = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
            ".webp": "image/webp", ".txt": "text/plain", ".csv": "text/csv"}


def art_von(name: str, typ: str) -> str:
    """Microsoft nennt manche PDFs nur „application/octet-stream“. Dann zählt die Endung."""
    typ = (typ or "").lower().split(";")[0].strip()
    if typ and typ != "application/octet-stream":
        return typ
    endung = "." + name.lower().rsplit(".", 1)[-1] if "." in name else ""
    return ENDUNGEN.get(endung, typ or "application/octet-stream")


def befund_fuer(daten: bytes, typ: str) -> dict | None:
    """Für ein PDF: was für ein Formular es ist, mit Feldern, Unterschriftsfeld und Seitenzahl. Sonst nichts."""
    if typ != "application/pdf":
        return None
    befund = formular.untersuche(daten)
    return {**befund, "werte": {}, "seiten": formular.seitenzahl(daten)}


async def lies(zugang: str | None, bezug: dict | None, holer=None) -> tuple[list[dict], list[dict]]:
    """Holt die lesbaren Anhänge der Mail. Gibt (beilagen für den Arbeitskopf, Übersicht aller Anhänge) zurück.
    holer(anhang): holt den Inhalt aus einem anderen Postfach als Outlook (Gmail). Dann braucht es keinen zugang."""
    if not bezug or not bezug.get("anhaenge"):
        return [], []
    beilagen, uebersicht, zusammen = [], [], 0
    for anhang in bezug["anhaenge"]:
        typ = art_von(anhang["name"], anhang["typ"])
        eintrag = {"datei": anhang["name"], "gelesen": False}
        uebersicht.append(eintrag)
        if not (zugang or holer) or not anbieter.fuer_arbeitskopf_lesbar(typ):
            eintrag["warum_nicht"] = "Diese Art Datei kann Obtru nicht lesen" if zugang or holer else "Kein Zugang zum Postfach"
            continue
        if len(beilagen) >= LESEN_HOECHSTENS or anhang["groesse"] > LESEN_JE_DATEI or zusammen + anhang["groesse"] > LESEN_ZUSAMMEN:
            eintrag["warum_nicht"] = "Zu groß oder zu viele Anhänge zum Lesen"
            continue
        try:
            daten = await holer(anhang) if holer else await anbieter.microsoft.anhang_inhalt(zugang, bezug["fremd_id"], anhang["fremd_id"])
        except (anbieter.AnbieterFehler, ValueError):
            eintrag["warum_nicht"] = "Ließ sich aus dem Postfach nicht holen"
            continue
        befund = await asyncio.to_thread(befund_fuer, daten, typ)
        if befund and befund["seiten"] > SEITEN_HOECHSTENS:
            eintrag["warum_nicht"] = f"Mehr als {SEITEN_HOECHSTENS} Seiten"
            continue
        zusammen += len(daten)
        eintrag.update(gelesen=True, nr=len(beilagen))
        if befund and befund["art"] in ("felder", "flach"):
            eintrag["formular"] = {"felder": [{"id": feld["id"], "bezeichnung": feld["bezeichnung"]} for feld in befund["felder"]],
                                   "hat_unterschriftsfeld": befund["unterschrift"] is not None}
        elif befund and befund["art"] in ("keins", "unlesbar"):
            eintrag["formular"] = None
        beilagen.append({"name": anhang["name"], "typ": typ, "daten": daten, "befund": befund})
    return beilagen, uebersicht


def lege_bei(konto: dict, entwurf_id: UUID, beilagen: list[dict], ausfuellungen: list) -> list[str]:
    """Füllt die Formulare aus, die der Arbeitskopf ausgefüllt hat, und hängt sie an den Entwurf. Gibt ihre Namen zurück."""
    namen = []
    for ausfuellung in ausfuellungen:
        if not 0 <= ausfuellung.nr < len(beilagen):
            continue
        beilage = beilagen[ausfuellung.nr]
        befund = beilage["befund"]
        if not befund or befund["art"] not in ("felder", "flach") or any(beilage["name"] == name for name in namen):
            continue
        bekannt = {feld["id"] for feld in befund["felder"]}
        werte = {wert.feld_id: wert.wert.strip()[:200] for wert in ausfuellung.werte if wert.feld_id in bekannt and wert.wert.strip()}
        gefuellt = formular.fuelle(beilage["daten"], befund, werte)
        try:
            dateien.lege_an(konto, entwurf_id, beilage["name"], beilage["typ"], gefuellt, "ausgefuellt", original=beilage["daten"],
                            formular={**befund, "werte": werte}, unterschrift_feld=befund["unterschrift"],
                            hinweis="Von Obtru ausgefüllt. Schau es dir an, bevor es hinausgeht.")
        except (LookupError, ValueError):
            break
        namen.append(beilage["name"])
    return namen


def fuelle_neu(konto: dict, entwurf_id: UUID, datei_id: UUID, werte: dict[str, str]) -> dict:
    """Die Person hat Werte im Formular geändert: aus dem leeren Formular neu füllen. Eine Unterschrift muss danach neu."""
    datei = dateien.hole(konto, entwurf_id, datei_id)
    if datei is None:
        raise LookupError("Diese Datei gibt es nicht")
    befund = datei["formular"]
    if not befund or befund["art"] not in ("felder", "flach") or datei["original"] is None:
        raise ValueError("Diese Datei ist kein Formular, das Obtru ausfüllen kann")
    bekannt = {feld["id"] for feld in befund["felder"]}
    werte = {feld: " ".join(str(wert).split())[:200] for feld, wert in werte.items() if feld in bekannt and str(wert).strip()}
    dateien.ersetze(konto, datei_id, formular.fuelle(bytes(datei["original"]), befund, werte), unterschrieben=False,
                    formular={**befund, "werte": werte})
    return werte


def unterschreibe(konto: dict, entwurf_id: UUID, datei_id: UUID, bild_png: bytes, stelle: dict | None = None) -> None:
    """Setzt die gezeichnete Unterschrift ein: ins erkannte Feld oder an die Stelle, auf die getippt wurde.

    Das Bild der Unterschrift wird nicht gespeichert. Es steckt nur im unterschriebenen Formular, bis es gesendet ist.
    Wird erneut unterschrieben, geht es vom ausgefüllten, noch nicht unterschriebenen Stand aus.
    """
    datei = dateien.hole(konto, entwurf_id, datei_id)
    if datei is None:
        raise LookupError("Diese Datei gibt es nicht")
    if datei["typ"] != "application/pdf":
        raise ValueError("Unterschreiben geht nur in einem PDF")
    grundlage = bytes(datei["daten"])
    befund = datei["formular"] or {}
    if datei["unterschrieben"]:                         # neu unterschreiben: vom ungezeichneten Stand aus
        grundlage = formular.fuelle(bytes(datei["original"]), befund, befund.get("werte", {})) if datei["original"] else None
        if grundlage is None:
            raise ValueError("Diese Datei ist schon unterschrieben")
    if stelle is not None:
        if not 0 <= int(stelle["seite"]) < formular.seitenzahl(grundlage):
            raise ValueError("Diese Seite gibt es im Formular nicht")
        feld = formular.feld_an_stelle(grundlage, int(stelle["seite"]), float(stelle["x"]), float(stelle["y"]))
    elif datei["unterschrift_feld"]:
        feld = datei["unterschrift_feld"]
    else:
        raise ValueError("Tipp in der Vorschau auf die Stelle, an der du unterschreiben willst")
    dateien.ersetze(konto, datei_id, formular.unterschreibe(grundlage, feld, bild_png), unterschrieben=True)


def haenge_an(konto: dict, entwurf_id: UUID, name: str, typ: str, daten: bytes, herkunft: str) -> UUID:
    """Eine Datei, die die Person hochlädt oder aus der ursprünglichen Mail mitschicken will.

    Ist es ein PDF-Formular, kann sie es danach in Obtru ausfüllen und unterschreiben. Das Senden wartet hier
    nicht auf eine Unterschrift, denn eine solche Datei kann schon unterschrieben sein.
    """
    if not daten:
        raise ValueError("Die Datei ist leer")
    if len(daten) > dateien.HOECHSTENS_BYTES:
        raise ValueError("Die Datei ist größer als 3 MB")
    typ = art_von(name, typ)
    befund = befund_fuer(daten, typ)
    return dateien.lege_an(konto, entwurf_id, name, typ, daten, herkunft, original=daten if befund else None, formular=befund,
                           unterschrift_feld=(befund or {}).get("unterschrift"), noetig=False)
