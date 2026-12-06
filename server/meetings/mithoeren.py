"""Mithören vor Ort: Obtru schreibt ein Meeting mit und sagt selbst nichts.

Während des Meetings läuft die Mitschrift live mit, damit man sieht, dass
Obtru richtig versteht. Die Stimmen trennt der Mitschreiber live aber nur
ungenau. Deshalb wird die Aufnahme nach dem Ende einmal am Stück
ausgewertet. Dafür liegt der Ton vorübergehend in einer Datei auf dem
Server. Sie wird direkt nach der Auswertung gelöscht, auch bei einem Fehler.
"""

import asyncio
import json
import os
import tempfile
import time
import wave
from array import array
from uuid import UUID

from server.anbieter import tuer as anbieter
from server.kern.tuer import buche_verbrauch, kosten_zuhoeren, protokolliere
from server.meetings import ablage, hintergrund, quellen

ABTASTRATE = anbieter.ABTASTRATE_MIKROFON
MAX_DAUER_SEKUNDEN = 90 * 60
MIN_TON_SEKUNDEN = 2
SICHERN_ALLE = 6          # nach so vielen fertigen Zeilen wird die Live-Mitschrift zwischengespeichert
WARTEN_AUF_REST = 6.0


class Aufnahme:
    """Der Ton eines Meetings als vorübergehende WAV-Datei."""

    def __init__(self, abtastrate: int = ABTASTRATE, kanaele: int = 1):
        nummer, self.pfad = tempfile.mkstemp(prefix="obtru-meeting-", suffix=".wav")
        self.abtastrate, self.kanaele, self.bytes = abtastrate, kanaele, 0
        self._datei = wave.open(os.fdopen(nummer, "wb"), "wb")
        self._datei.setnchannels(kanaele)
        self._datei.setsampwidth(2)
        self._datei.setframerate(abtastrate)

    def schreibe(self, ton: bytes) -> None:
        if self._datei is not None:
            self._datei.writeframes(ton)
            self.bytes += len(ton)

    @property
    def sekunden(self) -> float:
        return self.bytes / 2 / self.kanaele / self.abtastrate

    def schliesse(self) -> None:
        if self._datei is not None:
            self._datei.close()
            self._datei = None

    def loesche(self) -> None:
        self.schliesse()
        try:
            os.remove(self.pfad)
        except FileNotFoundError:
            pass


def mische(ton: bytes) -> bytes:
    """Aus zwei Kanälen (links, rechts, links, rechts …) wird einer: für die Live-Mitschrift, die nur einen Kanal hört."""
    werte = array("h", ton[:len(ton) - len(ton) % 4])
    return array("h", ((werte[i] + werte[i + 1]) // 2 for i in range(0, len(werte), 2))).tobytes()


def als_mitschrift(stuecke: list[tuple[int, str]], ich: str = "") -> list[dict]:
    """Fasst aufeinanderfolgende Stücke derselben Stimme zusammen. Stimmen heißen „Stimme 1“, „Stimme 2“ …
    ich: Bei getrennten Kanälen ist die erste Stimme sicher die Person am Mikrofon und trägt gleich ihren Namen."""
    zeilen: list[dict] = []
    for stimme, text in stuecke:
        wer = ich if ich and stimme == 0 else f"Stimme {stimme + 1}"
        if zeilen and zeilen[-1]["wer"] == wer:
            zeilen[-1]["text"] += f" {text}"
        else:
            zeilen.append({"wer": wer, "text": text})
    return zeilen


def _buche(konto: dict, meeting_id: UUID, minuten: float, kanaele: int = 1) -> None:
    kosten = round((kosten_zuhoeren("nova-3", minuten) or 0) + kanaele * (kosten_zuhoeren("nova-3-aufnahme", minuten) or 0))      # die Aufnahme zählt je Kanal
    protokolliere(konto["firma_id"], "meetings", "mitgehoert", konto["id"], kosten_mikro=kosten,
                  einzelheiten={"meeting": str(meeting_id), "minuten": minuten, "kosten": {"zuhoeren": kosten}})
    buche_verbrauch(konto["firma_id"], sprachminuten=minuten, kosten_mikro=kosten)


async def werte_aus(konto: dict, meeting_id: UUID, aufnahme: Aufnahme) -> None:
    """Nach dem Meeting: Aufnahme am Stück auswerten, Ton löschen, dann sortieren."""
    hintergrund.setze_schritt(meeting_id, "stimmen")
    try:
        getrennt = aufnahme.kanaele == 2
        stuecke = await anbieter.schreibe_datei_mit(aufnahme.pfad, getrennt=True) if getrennt else await anbieter.schreibe_datei_mit(aufnahme.pfad)
        if stuecke:
            await asyncio.to_thread(ablage.setze_mitschrift, konto, meeting_id,
                                    als_mitschrift([(s.stimme, s.text) for s in stuecke], konto["name"] if getrennt else ""))
    except Exception as fehler:        # Dann bleibt die Live-Mitschrift, mit ungenaueren Stimmen.
        await asyncio.to_thread(protokolliere, konto["firma_id"], "meetings", "ausgewertet", konto["id"], "fehler", None, 0,
                                {"meeting": str(meeting_id), "fehler": str(fehler)[:300]})
    finally:
        aufnahme.loesche()
    meeting = await asyncio.to_thread(ablage.hole, konto, meeting_id)
    if meeting is not None and not meeting["mitschrift"]:
        await asyncio.to_thread(ablage.setze_ergebnis, konto, meeting_id, "Meeting ohne Sprache", [])
        hintergrund.setze_schritt(meeting_id, None)
        return
    await hintergrund.sortiere_sicher(konto, meeting_id)


async def hoere_mit(konto: dict, empfange, melde, art: str = "vor_ort", kanaele: int = 1) -> UUID | None:
    """Ein Meeting mithören. empfange() liefert Ton (bytes), eine Meldung (dict) oder None beim Trennen.
    kanaele 2: Der Ton kommt mit getrennten Seiten (links das Mikrofon, rechts der geteilte Tab).

    Gibt die Kennung des Meetings zurück, oder None, wenn nichts zu hören war.
    """
    mitschreiber = anbieter.baue_mitschreiber(ABTASTRATE)
    await mitschreiber.verbinde()
    aufnahme = Aufnahme(kanaele=kanaele)
    meeting_id = await asyncio.to_thread(ablage.lege_an, konto, art, [], "laeuft")
    fertige: list[tuple[int, str]] = []

    async def lies() -> None:
        async for stueck in mitschreiber.stuecke():
            await melde({"art": "zeile", "text": stueck.text, "fertig": stueck.fertig})
            if stueck.fertig:
                fertige.append((stueck.stimme, stueck.text))
                if len(fertige) % SICHERN_ALLE == 0:      # bei einem Abbruch des Servers geht so wenig verloren
                    await asyncio.to_thread(ablage.setze_mitschrift, konto, meeting_id, als_mitschrift(fertige))

    leser = asyncio.create_task(lies())
    beginn = time.monotonic()
    await melde({"art": "bereit", "meeting": str(meeting_id), "hoechstens_sekunden": MAX_DAUER_SEKUNDEN})
    try:
        while time.monotonic() - beginn < MAX_DAUER_SEKUNDEN and not leser.done():
            nachricht = await empfange()
            if nachricht is None or (isinstance(nachricht, dict) and nachricht.get("art") == "ende"):
                break
            if isinstance(nachricht, bytes):
                aufnahme.schreibe(nachricht)
                await mitschreiber.sende(mische(nachricht) if kanaele == 2 else nachricht)
    finally:
        # Zuerst sichern, was da ist, und die Auswertung anstoßen. Das Aufräumen der Verbindung kommt danach,
        # damit nichts verloren geht, wenn es unterbrochen wird.
        aufnahme.schliesse()
        if aufnahme.sekunden < MIN_TON_SEKUNDEN:
            aufnahme.loesche()
            await asyncio.to_thread(ablage.loesche, konto, meeting_id)
            meeting_id = None
        else:
            await asyncio.to_thread(ablage.beende_aufnahme, konto, meeting_id, als_mitschrift(fertige), round(aufnahme.sekunden))
            await asyncio.to_thread(_buche, konto, meeting_id, round(aufnahme.sekunden / 60, 2), kanaele)
            hintergrund.setze_schritt(meeting_id, "stimmen")
            hintergrund.starte(werte_aus(konto, meeting_id, aufnahme))
        await mitschreiber.beende()
        try:
            await asyncio.wait_for(leser, timeout=WARTEN_AUF_REST if meeting_id is None else 0.5)
        except (TimeoutError, asyncio.CancelledError, Exception):
            leser.cancel()
        await mitschreiber.schliesse()
    return meeting_id


async def bediene(leitung, konto_aus_schluessel, grenze_erreicht) -> None:
    """Die Verbindung zum Browser: anmelden, mithören, Ergebnis melden."""
    async def melde(meldung: dict) -> None:
        try:
            await leitung.send_text(json.dumps(meldung, ensure_ascii=False, default=str))
        except Exception:
            pass

    async def empfange() -> bytes | dict | None:
        try:
            nachricht = await leitung.receive()
        except Exception:
            return None
        if nachricht["type"] == "websocket.disconnect":
            return None
        if nachricht.get("bytes"):
            return nachricht["bytes"]
        try:
            return json.loads(nachricht.get("text") or "{}")
        except ValueError:
            return {}

    try:
        start = json.loads(await asyncio.wait_for(leitung.receive_text(), timeout=10))
    except Exception:
        return await leitung.close()
    konto = await asyncio.to_thread(konto_aus_schluessel, str(start.get("schluessel", "")))
    if konto is None:
        await melde({"art": "fehler", "text": "Nicht angemeldet"})
    elif await asyncio.to_thread(grenze_erreicht, konto["firma_id"], "sprachminuten"):
        await melde({"art": "fehler", "text": "Die Sprechzeit dieses Monats ist aufgebraucht"})
    elif (quelle := await asyncio.to_thread(quellen.waehle, konto["firma_id"], str(start.get("quelle") or "vor_ort"))) is None:
        await melde({"art": "fehler", "text": "Dieser Weg ist für deine Firma nicht eingeschaltet"})
    else:
        try:
            getrennt = quelle.id == "anruf_rechner" and start.get("kanaele") == 2          # ältere Seiten schicken noch einen Kanal
            meeting_id = await hoere_mit(konto, empfange, melde, quelle.art, 2 if getrennt else 1)
            await melde({"art": "ende", "meeting": meeting_id})
        except anbieter.AnbieterFehler as fehler:
            await melde({"art": "fehler", "text": str(fehler)})
    try:
        await leitung.close()
    except Exception:
        pass
