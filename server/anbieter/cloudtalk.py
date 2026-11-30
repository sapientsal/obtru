"""CloudTalk: die Telefonanlage des Kunden einen Anruf aufbauen lassen (Entscheidung 041, Schritt 6).

Schnittstelle laut developers.cloudtalk.io (gelesen am 30.11.2026): POST https://my.cloudtalk.io/api/calls/create.json mit
agent_id und callee_number, Anmeldung per HTTP Basic (Access Key ID und Secret). CloudTalk klingelt zuerst beim Agenten
(20 Sekunden) und wählt dann die Nummer. Noch nicht gegen ein echtes CloudTalk-Konto ausprobiert.
Obtru ruft nie von selbst an: Diese Funktion läuft nur nach einem Tipp der Person.
"""

import re

import httpx

from server.anbieter.form import AnbieterFehler

ADRESSE = "https://my.cloudtalk.io/api/calls/create.json"
FRIST_SEKUNDEN = 30.0            # der Agent hat 20 Sekunden zum Abheben
MELDUNGEN = {
    401: "CloudTalk hat die Zugangsdaten abgelehnt. Bitte Access Key und Secret prüfen.",
    403: "Du bist in CloudTalk gerade nicht online. Öffne CloudTalk und versuch es noch einmal.",
    404: "CloudTalk kennt diese Agenten-Nummer nicht. Bitte die Agenten-ID prüfen.",
    406: "CloudTalk hat die Telefonnummer nicht angenommen.",
    409: "Du telefonierst in CloudTalk gerade schon.",
}


def international(nummer: str, vorwahl: str = "+49") -> str:
    """Macht aus einer deutschen Nummer die internationale Form, etwa „0551 3010-25“ → „+49551301025“. '' wenn es keine Nummer ist."""
    roh = re.sub(r"\(0\)", "", nummer).strip()
    ziffern = re.sub(r"\D", "", roh)
    if roh.startswith("+"):
        fertig = "+" + ziffern
    elif ziffern.startswith("00"):
        fertig = "+" + ziffern[2:]
    elif ziffern.startswith("0"):
        fertig = vorwahl + ziffern[1:]
    else:
        return ""
    return fertig if 8 <= len(fertig) <= 17 else ""


async def rufe_an(schluessel_id: str, geheimnis: str, agent_id: str, nummer: str) -> None:
    """Lässt CloudTalk beim Agenten klingeln und dann die Nummer wählen. Wirft AnbieterFehler mit einem Satz für die Person."""
    ziel = international(nummer)
    if not ziel or not agent_id.strip().isdigit():
        raise AnbieterFehler("CloudTalk: Die Telefonnummer oder die Agenten-ID hat nicht die richtige Form.")
    try:
        async with httpx.AsyncClient(timeout=FRIST_SEKUNDEN) as kunde:
            antwort = await kunde.post(ADRESSE, auth=(schluessel_id, geheimnis), headers={"Accept": "application/json"},
                                       json={"agent_id": int(agent_id), "callee_number": ziel})
    except httpx.HTTPError as fehler:
        raise AnbieterFehler("CloudTalk war gerade nicht erreichbar.") from fehler
    if antwort.status_code != 200:
        raise AnbieterFehler(MELDUNGEN.get(antwort.status_code, f"CloudTalk hat den Anruf nicht aufgebaut (Fehler {antwort.status_code})."))
