"""Die Adressen des Sprach-Dienstes.

/sprache/gespraech ist eine Dauerverbindung: Der Browser schickt Ton vom
Mikrofon (rohe 16-Bit-Werte, 16.000 pro Sekunde), der Server schickt Ton der
Antwort und kurze Meldungen zurück.
"""

import asyncio
import json
import time
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from server.anbieter import tuer as anbieter
from server.kern.tuer import (
    aktuelles_konto, berechne_kosten, demo_anmeldung, grenze_erreicht, konto_aus_schluessel, protokolliere,
)
from server.agenten import tuer as agenten
from server.angebote import tuer as angebote
from server.archiv import tuer as archiv
from server.kontakte import tuer as kontakte
from server.leads import tuer as leads
from server.erweiterung import tuer as erweiterung
from server.rueckmeldung import tuer as rueckmeldung
from server.recherche import tuer as recherche
from server.aufgaben import tuer as aufgaben
from server.gedaechtnis import tuer as gedaechtnis
from server.meetings import tuer as meetings
from server.portale import tuer as portale
from server.post import tuer as post
from server.sprache import anweisung, aussprache, frisch, hoertest, pruefung, quelle, uebergabe, wahl, wissen
from server.sprache.festhalten import halte_fest, halte_gespraech_fest
from server.sprache.gespraech import Gespraech
from server.termine import tuer as termine

router = APIRouter(prefix="/sprache")


def getippt_aus(roh: str) -> str:
    """Eine Textnachricht im laufenden Gespräch: {"art": "getippt", "text": …}. Alles andere wird übergangen."""
    try:
        daten = json.loads(roh)
    except ValueError:
        return ""
    return str(daten.get("text") or "") if isinstance(daten, dict) and daten.get("art") == "getippt" else ""
MAX_DAUER_SEKUNDEN = 20 * 60
_gezeigt: set = set()                 # Meldungen an den Bildschirm, die gerade unterwegs sind


class StimmeEingabe(BaseModel):
    besitzer: str
    id: str
    name: str


@router.get("/anbieter")
def anbieter_uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    return anbieter.uebersicht()


@router.get("/stimmen")
async def stimmen(konto: dict = Depends(aktuelles_konto)) -> list[dict]:
    try:
        return await anbieter.stimmen()
    except anbieter.AnbieterFehler as fehler:
        raise HTTPException(502, str(fehler)) from None


@router.get("/stimmen/bibliothek")
async def stimmen_bibliothek(suche: str = "", seite: int = 0, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Deutsche Stimmen aus der Bibliothek des Anbieters, mit Hörprobe."""
    try:
        return await anbieter.stimmen_bibliothek("de", suche, max(0, seite))
    except anbieter.AnbieterFehler as fehler:
        raise HTTPException(502, str(fehler)) from None


@router.post("/stimmen/uebernehmen")
async def stimme_uebernehmen(eingabe: StimmeEingabe, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Nimmt eine Stimme ins Konto von Obtru auf. Vorläufig nur in der Test-Umgebung."""
    if not demo_anmeldung():
        raise HTTPException(403, "Stimmen lassen sich nur in der Test-Umgebung hinzufügen")
    try:
        neu = await anbieter.stimme_uebernehmen(eingabe.besitzer, eingabe.id, eingabe.name)
    except anbieter.AnbieterFehler as fehler:
        raise HTTPException(502, str(fehler)) from None
    protokolliere(konto["firma_id"], "sprache", "stimme_uebernommen", konto["id"],
                  einzelheiten={"stimme": neu, "name": eingabe.name})
    return {"id": neu}


@router.post("/pruefung")
async def anbieter_pruefen(stimme: str | None = None, stimmenmodell: str | None = None,
                           konto: dict = Depends(aktuelles_konto)) -> dict:
    """Probiert jeden Anbieter einmal kurz aus und misst die Zeit."""
    return await pruefung.pruefe_alle(stimme, stimmenmodell)


@router.get("/wahl")
def wahl_lesen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Die gemerkten Einstellungen für das Gespräch."""
    return wahl.lies(konto)


@router.put("/wahl")
def wahl_speichern(werte: dict, konto: dict = Depends(aktuelles_konto)) -> dict:
    return wahl.speichere(konto, werte)


@router.post("/lage/uebernehmen")
async def lage_uebernehmen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Übernimmt den früheren Freitext einmalig ins Gedächtnis."""
    return {"uebernommen": wissen.uebernimm_lage(konto)}


@router.websocket("/gespraech")
async def gespraech(leitung: WebSocket) -> None:
    await leitung.accept()

    async def melde(meldung: dict) -> None:
        if meldung.get("art") == "antwort_fertig":
            meldung = {**meldung, "kosten": berechne_kosten(meldung["verbrauch"], meldung["verworfen"])}
        await leitung.send_text(json.dumps(meldung, ensure_ascii=False))

    async def ende(grund: str) -> None:
        await melde({"art": "fehler", "text": grund})
        await leitung.close()

    try:
        start = json.loads(await asyncio.wait_for(leitung.receive_text(), timeout=10))
    except Exception:
        return await leitung.close()
    konto = await asyncio.to_thread(konto_aus_schluessel, str(start.get("schluessel", "")))
    if konto is None:
        return await ende("Nicht angemeldet")
    if await asyncio.to_thread(grenze_erreicht, konto["firma_id"], "sprachminuten"):
        return await ende("Die Sprechzeit dieses Monats ist aufgebraucht")

    einstellungen = {
        "voreilig": bool(start.get("voreilig", True)),
        "laufend": bool(start.get("laufend", True)),
        "schwelle_ende": start.get("schwelle_ende"),
        "schwelle_frueh": start.get("schwelle_frueh"),
        "modus": start.get("modus") if start.get("modus") in ("kennenlernen", "nacherzaehlen") else "gespraech",
    }
    kennenlernen = einstellungen["modus"] == "kennenlernen"
    nacherzaehlen = einstellungen["modus"] == "nacherzaehlen"
    voreilig = einstellungen["voreilig"]
    try:
        denker = anbieter.baue_denker(str(start.get("kopf") or "claude"))
        sprecher = await anbieter.baue_sprecher(start.get("stimme"), start.get("stimmenmodell"),
                                                einstellungen["laufend"])
        woerter = await asyncio.to_thread(aussprache.woerterbuch, konto)          # wie die Stimme schwierige Wörter sagt
        zuhoerer = anbieter.baue_zuhoerer(voreilig, einstellungen["schwelle_ende"], einstellungen["schwelle_frueh"],
                                          await asyncio.to_thread(aussprache.schluesselwoerter, konto))
        await zuhoerer.verbinde()
    except anbieter.AnbieterFehler as fehler:
        return await ende(str(fehler))

    def zeige(meldung: dict) -> None:
        """Schickt etwas an den Bildschirm des Gesprächs, etwa den Knopf „Ja, senden“."""
        aufgabe = asyncio.get_running_loop().create_task(melde(meldung))
        _gezeigt.add(aufgabe)
        aufgabe.add_done_callback(_gezeigt.discard)

    async def bei_antwort(bericht: dict) -> None:
        await asyncio.to_thread(halte_fest, konto, bericht, einstellungen)
        if not bericht["eroeffnung"] and bericht["antwort"] and aussprache.aus_gespraech(konto, bericht["antwort"], woerter):
            return                                     # eine Korrektur der Aussprache: gemerkt, gilt ab dem nächsten Satz
        beantwortet = False
        if not bericht["eroeffnung"] and bericht["frage"]:
            beantwortet = erweiterung.beantworte_aus_worten(konto, bericht["frage"])      # wartet der Browser-Agent auf ein Ja, kommt es so sicher an
            await rueckmeldung.aus_gespraech(konto, bericht["frage"], list(ablauf.verlauf))      # Testphase: „Das war falsch“ wird festgehalten
        if not bericht["eroeffnung"] and bericht["antwort"] and not nacherzaehlen:
            vorher = [eintrag["content"] for eintrag in ablauf.verlauf[:-2] if eintrag["role"] == "user"]
            gesagt = [*vorher, bericht["frage"]]
            # Zuerst die Übergabe: Sagt der schnelle Kopf „Moment, …“, sieht der starke Kopf mit seinen Werkzeugen nach und antwortet.
            betrieb, merke_entwuerfe = quelle.Betrieb(konto, setze_wissen, ablauf.melde_dich), lambda ergebnis: merker.update(entwuerfe=merker["entwuerfe"] + ergebnis["entwuerfe"])
            sage = portale.nach_dem_nachsehen(konto, bericht["frage"], vorher, ablauf.sage, ablauf.melde_dich)      # auch der gründliche Kopf kann ins Portal schicken
            if not uebergabe.aus_gespraech(konto, bericht["antwort"], list(ablauf.verlauf), merker["wissen"], betrieb, sage, merke_entwuerfe) and \
                    not frisch.aus_gespraech(konto, bericht["antwort"], setze_wissen, ablauf.melde_dich) and \
                    not erweiterung.aus_gespraech(konto, bericht["antwort"], ablauf.melde_dich, zeige, bericht["frage"], vorher) and \
                    not agenten.aus_gespraech(konto, bericht["antwort"], gesagt, ablauf.melde_dich, zeige) and \
                    not termine.aus_gespraech(konto, bericht["antwort"], gesagt, ablauf.melde_dich, zeige) and \
                    not angebote.aus_gespraech(konto, bericht["antwort"], gesagt, ablauf.melde_dich, zeige) and \
                    not archiv.aus_gespraech(konto, bericht["antwort"], bericht["frage"], ablauf.melde_dich) and \
                    not kontakte.aus_gespraech(konto, bericht["antwort"], bericht["frage"], ablauf.melde_dich) and \
                    not leads.aus_gespraech(konto, bericht["antwort"], gesagt, ablauf.melde_dich, zeige) and \
                    not recherche.aus_gespraech(konto, bericht["antwort"], bericht["frage"], vorher, ablauf.melde_dich) and \
                    not portale.aus_gespraech(konto, bericht["frage"], bericht["antwort"], vorher, ablauf.melde_dich) and \
                    not beantwortet and uebergabe.verspricht(bericht["antwort"]):
                # Obtru hat angekündigt, etwas zu tun, und nichts davon hat es ausgelöst: Der starke Kopf tut es jetzt wirklich.
                uebergabe.aus_gespraech(konto, bericht["antwort"], list(ablauf.verlauf), merker["wissen"], betrieb, sage, merke_entwuerfe, erzwungen=True)
        if not bericht["eroeffnung"]:
            frisch.im_hintergrund(frisch.erneuere(konto, setze_wissen))      # was eben gespeichert wurde, kennt Obtru bei der nächsten Frage

    async def bei_ruhe() -> None:
        """Die Person hat nur „Stopp“ gesagt: Obtru ist still. Läuft gerade ein Agent, hält das Programm ihn an und sagt es."""
        zahl = await asyncio.to_thread(agenten.stoppe_alle, konto)
        if zahl:
            ablauf.melde_dich(f"Die Person hat „Stopp“ gesagt, und du hast {'einen laufenden Agenten' if zahl == 1 else f'{zahl} laufende Agenten'} "
                              "angehalten. Sag das in einem kurzen Satz.")

    zusatz = (await asyncio.to_thread(gedaechtnis.kennenlern_auftrag, konto) if kennenlernen
              else meetings.nacherzaehl_auftrag(konto["name"]) if nacherzaehlen else "")

    merker = {"wissen": await asyncio.to_thread(wissen.fuer, konto), "entwuerfe": 0}     # was Obtru gerade weiß; Entwürfe, die im Gespräch entstanden

    def setze_wissen(text: str) -> None:
        """Gibt dem laufenden Gespräch das frische Wissen. Gilt ab der nächsten Antwort."""
        merker["wissen"] = text
        ablauf.anweisung = anweisung.baue(konto["name"], text, zusatz)

    ablauf = Gespraech(
        zuhoerer, denker, sprecher, anweisung.baue(konto["name"], merker["wissen"], zusatz),
        sende_ton=leitung.send_bytes, melde=melde, bei_antwort=bei_antwort, voreilig=voreilig, aussprache=woerter, bei_ruhe=bei_ruhe,
    )
    if not kennenlernen and not nacherzaehlen:
        frisch.im_hintergrund(frisch.hole_alles(konto, setze_wissen, beim_start=True))        # gleich zu Beginn alles neu holen, ohne die Begrüßung aufzuhalten
    beginn = time.monotonic()
    begonnen_am = datetime.now(UTC)
    ablauf.waerme()
    aufgabe = asyncio.create_task(ablauf.laufe())
    await melde({"art": "bereit", "abtastrate_antwort": sprecher.abtastrate,
                 "abtastrate_mikrofon": anbieter.ABTASTRATE_MIKROFON})
    schnellfrage = " ".join(str(start.get("frage") or "").split())[:200]
    if schnellfrage and not kennenlernen and not nacherzaehlen:
        await melde({"art": "gehoert", "text": schnellfrage})
        ablauf.frage_getippt(schnellfrage)
    if nacherzaehlen:
        ablauf.eroeffne(meetings.NACHERZAEHL_EROEFFNUNG)
    if kennenlernen:
        ablauf.eroeffne(gedaechtnis.EROEFFNUNG)
    try:
        while time.monotonic() - beginn < MAX_DAUER_SEKUNDEN and not aufgabe.done():
            nachricht = await leitung.receive()
            if nachricht["type"] == "websocket.disconnect":
                break
            if nachricht.get("bytes"):
                await ablauf.ton(nachricht["bytes"])
            elif nachricht.get("text"):                     # getippt statt gesprochen
                await ablauf.getippt(getippt_aus(nachricht["text"]))
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        # Zuerst das Lernen anstoßen: Der Arbeitskopf sortiert im Hintergrund, was dauerhaft wichtig war.
        # Das steht vorn, damit es auch dann geschieht, wenn das Aufräumen danach unterbrochen wird.
        # Ein nacherzähltes Meeting geht nur in die Meeting-Sortierung. Dort gilt nichts ohne Freigabe.
        if nacherzaehlen:
            meetings.starte_nacherzaehltes(konto, list(ablauf.mitschrift))
        else:
            gedaechtnis.starte_lernen(konto, list(ablauf.mitschrift), "kennenlernen" if kennenlernen else None)
            aufgaben.starte_erkennen(konto, list(ablauf.mitschrift))
            if not merker["entwuerfe"]:                    # sonst lägen Entwürfe doppelt da: Der starke Kopf hat sie schon im Gespräch angelegt
                post.starte_entwuerfe_aus_gespraech(konto, list(ablauf.mitschrift))
            archiv.nimm_auf(konto, "kennenlernen" if kennenlernen else "gespraech", list(ablauf.mitschrift), begonnen_am)
            kontakte.starte_lernen(konto, list(ablauf.mitschrift))
        await zuhoerer.schliesse()
        aufgabe.cancel()
        try:
            await aufgabe
        except (asyncio.CancelledError, Exception):
            pass
        minuten = round((time.monotonic() - beginn) / 60, 2)
        await asyncio.to_thread(halte_gespraech_fest, konto, minuten, zuhoerer.modell)
        try:
            await leitung.close()
        except RuntimeError:
            pass


@router.get("/aussprache")
def aussprache_ansehen(konto: dict = Depends(aktuelles_konto)) -> list[dict]:
    """Wie Obtru schwierige Wörter ausspricht: selbst gelernt oder von jemandem korrigiert."""
    return aussprache.eintraege(konto)


@router.delete("/aussprache/{wort}")
def aussprache_vergessen(wort: str, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not aussprache.vergiss(konto, wort):
        raise HTTPException(404, "Dieses Wort kenne ich nicht")
    protokolliere(konto["firma_id"], "sprache", "aussprache_vergessen", konto["id"], einzelheiten={"wort": wort})
    return {"status": "vergessen"}


class Hoertest(BaseModel):
    modell: str | None = None
    saetze: list[str] | None = None


@router.post("/hoertest")
async def hoertest_starten(eingabe: Hoertest, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Obtru spricht schwierige Sätze, ein neutraler Zuhörer schreibt mit: wie viel kommt an? Kostet ein paar Cent."""
    if grenze_erreicht(konto["firma_id"], "sprachminuten"):
        raise HTTPException(402, "Die Sprechzeit dieses Monats ist aufgebraucht")
    try:
        ergebnis = await hoertest.pruefe(konto, eingabe.saetze, eingabe.modell)
    except anbieter.AnbieterFehler as fehler:
        raise HTTPException(502, str(fehler)) from None
    protokolliere(konto["firma_id"], "sprache", "hoertest", konto["id"], einzelheiten={"modell": ergebnis["modell"], "mittel": ergebnis["mittel"]})
    return ergebnis
