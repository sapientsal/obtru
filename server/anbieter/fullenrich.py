"""FullEnrich: zu einer Person mit Firma die geschäftliche Handynummer bei einem Datenanbieter nachfragen (Entscheidung 041, Schritt 7).

Schnittstelle laut docs.fullenrich.com (v2, gelesen am 30.11.2026): POST https://app.fullenrich.com/api/v2/contact/enrich/bulk
mit name und data (first_name, last_name, domain oder company_name, enrich_fields), Anmeldung per Bearer-Schlüssel. Die Antwort
kommt später: GET …/bulk/{id} liefert id, status, data und cost. Die genaue Form des Ergebnisses stand nicht vollständig in
der Beschreibung; deshalb liest dieses Modul Nummern nachsichtig aus. Noch nicht gegen ein echtes Konto ausprobiert.
Der Schlüssel steht nur in der Umgebung des Servers (FULLENRICH_API_KEY), nie im Code oder in der Datenbank.
"""

import os
import re

import httpx

from server.anbieter.form import AnbieterFehler

ADRESSE = "https://app.fullenrich.com/api/v2/contact/enrich/bulk"
FRIST_SEKUNDEN = 20.0
FERTIG = {"FINISHED", "COMPLETED", "DONE"}
GESCHEITERT = {"CANCELED", "CANCELLED", "FAILED", "CREDITS_INSUFFICIENT", "ERROR"}
_NUMMER = re.compile(r"^\+?[\d ()/.-]{8,22}$")


def bereit() -> bool:
    return bool(os.environ.get("FULLENRICH_API_KEY", "").strip())


def _kopf() -> dict:
    schluessel = os.environ.get("FULLENRICH_API_KEY", "").strip()
    if not schluessel:
        raise AnbieterFehler("FullEnrich ist nicht eingerichtet (FULLENRICH_API_KEY fehlt).")
    return {"Authorization": f"Bearer {schluessel}", "Accept": "application/json"}


async def _frage(methode: str, adresse: str, daten: dict | None = None) -> dict:
    try:
        async with httpx.AsyncClient(timeout=FRIST_SEKUNDEN) as kunde:
            antwort = await kunde.request(methode, adresse, headers=_kopf(), json=daten)
    except httpx.HTTPError as fehler:
        raise AnbieterFehler("FullEnrich war gerade nicht erreichbar.") from fehler
    if antwort.status_code == 401:
        raise AnbieterFehler("FullEnrich hat den Schlüssel abgelehnt.")
    if antwort.status_code >= 400:
        raise AnbieterFehler(f"FullEnrich hat die Anfrage nicht angenommen (Fehler {antwort.status_code}).")
    try:
        return antwort.json()
    except ValueError as fehler:
        raise AnbieterFehler("FullEnrich hat unlesbar geantwortet.") from fehler


async def starte(vorname: str, nachname: str, domain: str, firma: str, zweck: str = "Obtru") -> str:
    """Beginnt die Nachfrage nach der Handynummer einer Person. Gibt die Kennung zurück, unter der das Ergebnis später bereitliegt."""
    wer = {"first_name": vorname, "last_name": nachname, "enrich_fields": ["contact.phones"],
           **({"domain": domain} if domain else {}), **({"company_name": firma} if firma else {})}
    antwort = await _frage("POST", ADRESSE, {"name": zweck[:80], "data": [wer]})
    kennung = antwort.get("enrichment_id") or antwort.get("id")
    if not kennung:
        raise AnbieterFehler("FullEnrich hat keine Kennung für die Anfrage geliefert.")
    return str(kennung)


def nummern_aus(daten) -> list[str]:
    """Sucht im Ergebnis alle Telefonnummern, egal wie tief sie liegen: Felder, deren Name nach Telefon klingt."""
    gefunden: list[str] = []

    def gehe(wert, unter_telefon: bool) -> None:
        if isinstance(wert, dict):
            for name, inhalt in wert.items():
                gehe(inhalt, unter_telefon or any(wort in name.lower() for wort in ("phone", "mobile")))
        elif isinstance(wert, list):
            for inhalt in wert:
                gehe(inhalt, unter_telefon)
        elif isinstance(wert, str) and unter_telefon and _NUMMER.match(wert.strip()) and sum(z.isdigit() for z in wert) >= 8:
            gefunden.append(wert.strip())

    gehe(daten, False)
    return list(dict.fromkeys(gefunden))


async def ergebnis(kennung: str) -> list[str] | None:
    """Die gefundenen Nummern (auch eine leere Liste), oder None, solange der Anbieter noch sucht."""
    antwort = await _frage("GET", f"{ADRESSE}/{kennung}")
    status = str(antwort.get("status", "")).upper()
    if status in GESCHEITERT:
        raise AnbieterFehler(f"FullEnrich konnte die Anfrage nicht bearbeiten ({status.lower()}).")
    return nummern_aus(antwort.get("data", antwort.get("datas", []))) if status in FERTIG else None
