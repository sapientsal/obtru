import asyncio

from server.agenten import ablage as agenten_ablage
from server.kern import tresor
from server.portale import kennenlernen, verzeichnis


def test_heute_ist_ein_datum():
    assert kennenlernen.heute().year >= 2026


def test_ohne_verbindung_steht_der_fehler_auch_beim_agenten(personen, monkeypatch):
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())
    chef = personen["nord_inhaber"]

    async def ablauf():
        assert kennenlernen.starte_erkunden(chef, verzeichnis.PORTALE["crm"])
        for _ in range(100):
            if kennenlernen.erkundung(chef, verzeichnis.PORTALE["crm"])["zustand"] != "laeuft":
                break
            await asyncio.sleep(0.05)

    asyncio.run(ablauf())
    assert kennenlernen.erkundung(chef, verzeichnis.PORTALE["crm"])["zustand"] == "fehler"
    lauf = agenten_ablage.laeufe(chef)[0]
    assert (lauf["agent"], lauf["aufgabe"], lauf["status"]) == ("browser", "CRM kennenlernen", "fehler")
