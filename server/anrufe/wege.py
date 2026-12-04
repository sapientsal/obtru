"""Die Adressen der Anrufe: Liste, ein Anruf mit Auswertung, neu auswerten, die Probe."""

import asyncio
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from server.anrufe import ablage, auswerten, probe, uebersicht as teamsicht
from server.kern.tuer import aktuelles_konto, braucht_rolle, demo_anmeldung, protokolliere
from server.meetings import tuer as meetings

LEITUNG = ("inhaber", "fuehrungskraft")
router = APIRouter(prefix="/anrufe")
_laufend: set = set()


@router.get("")
def uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Die eigenen Anrufe, neueste zuerst, je mit dem Stand der Auswertung. Wortlaut und Auswertung sieht niemand sonst;
    die Leitung sieht daraus nur Zahlen und Schwerpunkte (Entscheidung 050)."""
    kurz = ablage.kurz(konto)
    anrufe = [{**anruf, "auswertung": kurz.get(anruf["id"])} for anruf in meetings.liste_meetings(konto) if anruf["art"] == "anruf"]
    return {"erlaubt": meetings.anruf_erlaubt(konto["firma_id"]), "leitung": konto["rolle"] in LEITUNG, "anrufe": anrufe}


@router.get("/team")
def team(tage: int = 30, konto: dict = Depends(braucht_rolle(*LEITUNG))) -> dict:
    """Für die Leitung: je Person Zahlen und Schwerpunkte aus ihren Anrufen. Kein Wortlaut, kein Coaching-Text."""
    ergebnis = teamsicht.team(konto, tage)
    protokolliere(konto["firma_id"], "anrufe", "team_angesehen", konto["id"], einzelheiten={"tage": ergebnis["tage"], "personen": len(ergebnis["personen"])})
    return ergebnis


@router.get("/{anruf_id}")
def ansehen(anruf_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    anruf = meetings.hole_meeting(konto, anruf_id)
    if anruf is None or anruf["art"] != "anruf":
        raise HTTPException(404, "Diesen Anruf gibt es nicht")
    stand = ablage.hole(konto, anruf_id)
    return {"id": anruf["id"], "titel": anruf["titel"], "status": anruf["status"], "dauer_sekunden": anruf["dauer_sekunden"], "erstellt_am": anruf["erstellt_am"],
            "mitschrift": anruf["mitschrift"], "punkte": len(anruf["punkte"]), "stand": stand["status"] if stand else "wartet",
            "auswertung": stand["auswertung"] if stand else {}, "kennzahlen": stand["kennzahlen"] if stand else {}}


@router.post("/{anruf_id}/nochmal")
async def nochmal(anruf_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Wertet einen Anruf noch einmal aus, etwa nach einem Fehler oder nachdem die Stimmen benannt wurden."""
    anruf = meetings.hole_meeting(konto, anruf_id)
    if anruf is None or anruf["art"] != "anruf":
        raise HTTPException(404, "Diesen Anruf gibt es nicht")
    stand = ablage.hole(konto, anruf_id)
    if stand and stand["status"] == "laeuft":
        raise HTTPException(409, "Die Auswertung läuft gerade")
    ablage.setze(konto, anruf_id, "laeuft")
    aufgabe = asyncio.get_running_loop().create_task(auswerten.werte_aus(konto, anruf))
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)
    return {"stand": "laeuft"}


@router.post("/probe")
async def probe_laufen_lassen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Prüft an Beispiel-Anrufen, ob die Auswertung stimmt. Nur in der Test-Umgebung; läuft gegen das echte Modell."""
    if not demo_anmeldung():
        raise HTTPException(403, "Die Probe gibt es nur in der Test-Umgebung")
    return await probe.pruefe_alle()
