"""Anrufen über die Telefonanlage des Kunden, zuerst CloudTalk (Entscheidung 041, Schritt 6).

Jede Person verbindet ihre eigene Nebenstelle: Access Key, Secret und ihre Agenten-ID. Die Zugangsdaten liegen nur
verschlüsselt in der Datenbank. Ein Tipp auf „Über CloudTalk anrufen“ lässt zuerst ihr eigenes Telefon klingeln und
wählt dann die Nummer. Obtru wählt nie von selbst, nie mehrere Nummern zugleich und nie jemanden von der Sperrliste.
"""

import asyncio
from uuid import UUID

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from server.kern.tuer import protokolliere
from server.leads import anrufe, funde

ADAPTER = "cloudtalk"
NAME = "CloudTalk"


class NichtMoeglich(Exception):
    """Der Anruf lässt sich nicht aufbauen. Die Meldung kann man der Person zeigen."""


def stand(konto: dict) -> dict:
    eintrag = anbindungen.verbindungen(konto).get(ADAPTER)
    return {"verbunden": eintrag is not None, "name": NAME, "agent": eintrag["name"] if eintrag else ""}


def verbinde(konto: dict, schluessel_id: str, geheimnis: str, agent_id: str) -> dict:
    """Speichert die Zugangsdaten verschlüsselt. Ob sie stimmen, zeigt erst der erste Anruf (eine Probe würde das Telefon klingeln lassen)."""
    if not agent_id.strip().isdigit():
        raise NichtMoeglich("Die Agenten-ID ist eine Zahl. Du findest sie in CloudTalk bei deinem Benutzer.")
    anbindungen.speichere_verbindung(konto, ADAPTER, f"Agent {agent_id.strip()}", "",
                                     {"schluessel_id": schluessel_id.strip(), "geheimnis": geheimnis.strip(), "agent_id": agent_id.strip()})
    protokolliere(konto["firma_id"], "leads", "telefonanlage_verbunden", konto["id"], einzelheiten={"anlage": ADAPTER})
    return stand(konto)


def trenne(konto: dict) -> bool:
    weg = anbindungen.trenne_verbindung(konto, ADAPTER)
    if weg:
        protokolliere(konto["firma_id"], "leads", "telefonanlage_getrennt", konto["id"], einzelheiten={"anlage": ADAPTER})
    return weg


async def rufe_an(konto: dict, fund_id: UUID, nummer: str = "") -> dict:
    """Baut den Anruf zu einem Eintrag der Anrufliste auf. nummer: eine andere Nummer dieses Funds (etwa die Zentrale)."""
    fund = await asyncio.to_thread(funde.hole, konto, fund_id)
    marken = await asyncio.to_thread(anbindungen.verbindungs_marken, konto, ADAPTER)
    if fund is None:
        raise NichtMoeglich("Diesen Eintrag gibt es nicht (mehr).")
    if marken is None:
        raise NichtMoeglich("Es ist noch keine Telefonanlage verbunden.")
    erlaubt = {anrufe.beste_nummer(fund)[0], fund["zentrale"], *(p["telefon"] for p in fund["kontakte"]), *(p.get("handy", "") for p in fund["kontakte"])} - {""}
    ziel = nummer or anrufe.beste_nummer(fund)[0]
    if not ziel or ziel not in erlaubt:
        raise NichtMoeglich("Zu diesem Eintrag gibt es diese Nummer nicht.")
    if fund["anruf_stand"] == "gesperrt" or await asyncio.to_thread(anrufe.ist_gesperrt, konto, fund["schluessel"], ziel):
        raise NichtMoeglich(f"{fund['name']} steht auf der Sperrliste und wird nicht angerufen.")
    try:
        await anbieter.cloudtalk.rufe_an(marken["schluessel_id"], marken["geheimnis"], marken["agent_id"], ziel)
    except anbieter.AnbieterFehler as fehler:
        await asyncio.to_thread(anbindungen.melde_verbindung, konto, ADAPTER, str(fehler))
        raise NichtMoeglich(str(fehler)) from fehler
    await asyncio.to_thread(anbindungen.melde_verbindung, konto, ADAPTER, "", True)
    await asyncio.to_thread(protokolliere, konto["firma_id"], "leads", "anruf_aufgebaut", konto["id"],
                            einzelheiten={"fund": str(fund_id), "anlage": ADAPTER})
    return {"status": "klingelt", "meldung": "CloudTalk klingelt jetzt bei dir. Nimm ab, dann wird die Nummer gewählt."}
