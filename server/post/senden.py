"""Senden: Ein Entwurf geht erst nach dem Ja der Person hinaus, über ihr eigenes Postfach.

Der Weg führt immer über die Freigaben. Das Werkzeug „mail_senden“ ruft
sende() erst auf, wenn die Freigabe entschieden ist. Ohne Freigabe gibt es
keinen anderen Weg zu Microsoft.
"""

import asyncio
from uuid import UUID

from server.anbieter import tuer as anbieter
from server.freigaben import tuer as freigaben
from server.gedaechtnis import tuer as gedaechtnis
from server.post import dateien, entwuerfe, faecher, gmailfach, signaturen
from server.werkzeuge import tuer as werkzeuge

WERKZEUG = "mail_senden"
nach_dem_senden = None      # wird von nachfassen gesetzt: legt Vorgänge an oder führt sie weiter


def beantrage(konto: dict, entwurf_id: UUID) -> UUID:
    """Stellt den Entwurf zur Freigabe. Der Titel sagt dem Menschen genau, was hinausgehen soll."""
    entwurf = entwuerfe.hole(konto, entwurf_id)
    an = entwurf["an_name"] or ", ".join(entwurf["an"]) or "noch ohne Empfänger"
    antwort = werkzeuge.rufe_auf(konto, WERKZEUG, {"entwurf": str(entwurf_id), "an": an, "betreff": entwurf["betreff"]})
    freigabe_id = UUID(antwort["freigabe_id"])
    entwuerfe.setze_freigabe(konto, entwurf_id, freigabe_id)
    return freigabe_id


async def sende(konto: dict, entwurf_id: UUID) -> dict:
    """Sendet einen Entwurf. Nur über das Werkzeug aufrufen, also erst nach der Freigabe."""
    entwurf = await asyncio.to_thread(entwuerfe.hole, konto, entwurf_id)
    if entwurf is None or entwurf["status"] not in ("offen", "fehler"):
        raise ValueError("Diesen Entwurf gibt es nicht mehr, oder er ist schon gesendet")
    angehaengt = await asyncio.to_thread(dateien.liste, konto, entwurf_id)
    grund = entwuerfe.bereit_zum_senden(entwurf, angehaengt)
    if grund:
        raise ValueError(grund)
    mit = await asyncio.to_thread(dateien.zum_senden, konto, entwurf_id) if angehaengt else None
    fach = await asyncio.to_thread(faecher.fuer_entwurf, konto, entwurf)      # eine Antwort geht aus dem Postfach der Mail, eine neue aus dem gewählten
    if fach is None:
        raise ValueError("Das Postfach ist nicht verbunden oder die Anmeldung gilt nicht mehr")
    gesendet = {"an": entwurf["an"], "betreff": entwurf["betreff"], "dateien": [datei["name"] for datei in mit or []], "aus": fach["email"]}
    gestaltet = await asyncio.to_thread(signaturen.zum_senden, konto, fach, entwurf["text"])      # nur mit bestätigter Signatur
    mehr = {"gestaltet": gestaltet} if gestaltet else {}
    gesendet["signatur"] = bool(gestaltet)
    if fach["adapter"] == gmailfach.ADAPTER:
        await gmailfach.sende(konto, entwurf, mit, fach, **mehr)
        return gesendet
    zugang = await faecher.outlook_zugang(konto, fach)
    if zugang is None:
        raise ValueError("Das Postfach ist nicht verbunden oder die Anmeldung gilt nicht mehr")
    if entwurf["bezug_fremd_id"]:
        await anbieter.microsoft.antworte(zugang, entwurf["bezug_fremd_id"], entwurf["an"], entwurf["text"], mit, **mehr)
    else:
        await anbieter.microsoft.sende_neu(zugang, entwurf["an"], entwurf["betreff"], entwurf["text"], mit, **mehr)
    return gesendet


def gib_frei(konto: dict, entwurf_id: UUID) -> dict:
    """Das Ja der Person. Läuft ohne eigene Ereignisschleife (im Hintergrund-Faden), weil das Werkzeug selbst eine braucht."""
    entwurf = entwuerfe.hole(konto, entwurf_id)
    if entwurf is None or entwurf["status"] not in ("offen", "fehler"):
        raise LookupError("Diesen Entwurf gibt es nicht mehr, oder er ist schon gesendet")
    grund = entwuerfe.bereit_zum_senden(entwurf, dateien.liste(konto, entwurf_id))
    if grund:
        raise ValueError(grund)
    freigabe_id = entwurf["freigabe_id"]
    if entwurf["status"] == "fehler" or freigabe_id is None:      # ein neuer Versuch braucht eine neue Freigabe
        freigabe_id = beantrage(konto, entwurf_id)
    ergebnis = freigaben.entscheide(konto, freigabe_id, True)
    if ergebnis is None:
        raise LookupError("Die Freigabe ist schon entschieden")
    if ergebnis["status"] != "ausgefuehrt":
        fehler = str((ergebnis.get("ergebnis") or {}).get("fehler") or "Unbekannter Fehler")
        entwuerfe.schliesse_ab(konto, entwurf_id, "fehler", fehler)
        return {"status": "fehler", "fehler": fehler}
    entwuerfe.markiere_beantwortet(konto, entwurf["bezug_mail_id"])
    entwuerfe.schliesse_ab(konto, entwurf_id, "gesendet")
    if nach_dem_senden is not None:
        nach_dem_senden(konto, entwurf)
    return {"status": "gesendet", "korrigiert": entwurf["entwurf_ki"].strip() != entwurf["text"].strip(),
            "entwurf_ki": entwurf["entwurf_ki"], "fassung": entwurf["text"]}


def verwirf(konto: dict, entwurf_id: UUID) -> bool:
    entwurf = entwuerfe.hole(konto, entwurf_id)
    if entwurf is None or entwurf["status"] not in ("offen", "fehler", "wird_geschrieben"):
        return False
    if entwurf["freigabe_id"] and entwurf["status"] == "offen":
        freigaben.entscheide(konto, entwurf["freigabe_id"], False)
    entwuerfe.schliesse_ab(konto, entwurf_id, "verworfen")
    return True


def verwirf_von_hand(konto: dict, entwurf_id: UUID) -> bool:
    """Die Person verwirft einen Entwurf. Das ist eine Korrektur, aus der Obtru lernen kann."""
    entwurf = entwuerfe.hole(konto, entwurf_id)
    if entwurf is None or not verwirf(konto, entwurf_id):
        return False
    gedaechtnis.merke_korrektur(konto, "mail", "verworfen", entwurf.get("text") or "", "",
                                f"Entwurf an {entwurf['an_name'] or ', '.join(entwurf['an'])} „{entwurf['betreff']}“ nicht gesendet")
    return True


def lerne_aus_korrektur(konto: dict, entwurf_ki: str, fassung: str, worum: str = "") -> None:
    """Hat die Person den Entwurf vor dem Senden geändert, wird das eine Korrektur. Aus einem Muster lernt Obtru eine Lektion."""
    gedaechtnis.merke_korrektur(konto, "mail", "geaendert", entwurf_ki, fassung, worum)
