"""Der Schritt „nachschauen“ für Pläne aus dem Gespräch: eine Frage an ein verbundenes Portal (zuerst HubSpot)."""

import asyncio

from server.portale import ablauf


async def nachschauen(konto: dict, angaben: dict, umgebung: dict) -> str:
    frage = (angaben.get("text") or "").strip()
    verbunden = await asyncio.to_thread(ablauf.verbunden, konto)
    if not frage or not verbunden:
        raise ValueError("Es ist kein Portal verbunden" if frage else "Die Frage fehlt")
    portal = next((p for p in verbunden if p.id == "hubspot"), verbunden[0])

    def danach(anfrage: dict) -> None:
        if anfrage["status"] == "fertig":
            umgebung["sprich"](f"Antwort aus {portal.name} auf „{frage}“: {anfrage['antwort']} Sag das kurz, mit den Zahlen genau so.")

    ablauf.frage(konto, portal, frage[:600], danach)
    return f"In {portal.name} nachgeschaut, die Antwort kommt gleich und steht unter Heute"


PLANSCHRITTE = [("nachschauen", "in HubSpot oder einem anderen verbundenen Portal etwas nachschauen", "text", nachschauen)]
