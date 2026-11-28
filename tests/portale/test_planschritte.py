import asyncio
import uuid

import pytest

from server.portale import ablauf, planschritte


def test_nachschauen_fragt_zuerst_hubspot(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    with pytest.raises(ValueError, match="kein Portal"):
        asyncio.run(planschritte.nachschauen(chef, {"text": "Wie viele Deals?"}, {}))
    gefragt, gesprochen = [], []
    monkeypatch.setattr(ablauf, "verbunden", lambda konto: [ablauf.PORTALE["crm"], ablauf.PORTALE["hubspot"]])

    def frage(konto, portal, text, danach=None):
        gefragt.append((portal.id, text))
        danach({"status": "fertig", "antwort": "101 Deals"})
        return uuid.uuid4()

    monkeypatch.setattr(ablauf, "frage", frage)
    ergebnis = asyncio.run(planschritte.nachschauen(chef, {"text": "Wie viele Deals hat Buynow?"}, {"sprich": gesprochen.append}))
    assert gefragt == [("hubspot", "Wie viele Deals hat Buynow?")] and "HubSpot" in ergebnis and "101 Deals" in gesprochen[0]
