import asyncio

from fastapi.testclient import TestClient

from server.agenten import ablage, lauf, stopp
from server.app import app


async def test_hart_stoppen_und_im_gespraech(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    gemeldet, gesprochen = [], []
    monkeypatch.setattr(lauf, "melde_fehler", lambda *a: gemeldet.append(a))
    angefangen = asyncio.Event()

    async def arbeite():
        async with lauf.lauf(chef, "browser", "Marktpreise vergleichen") as l:
            l.schritt("Modell 1 von 6")
            angefangen.set()
            await asyncio.sleep(30)

    aufgabe = asyncio.create_task(arbeite())
    await angefangen.wait()
    assert stopp.laufende(personen["nord_mitarbeiter"]) == []
    assert stopp.aus_gespraech(chef, "Ich halte die Agenten an.", [], gesprochen.append, lambda m: None)
    assert "Angehalten: Browser-Agent" in gesprochen[0]
    try:
        await aufgabe
    except asyncio.CancelledError:
        pass
    eintrag = ablage.laeufe(chef)[0]
    assert eintrag["status"] == "gestoppt" and eintrag["fehler"] == "" and eintrag["ergebnis"] == "Gestoppt." and not gemeldet
    assert stopp.aus_gespraech(chef, "Ich halte die Agenten an.", [], gesprochen.append, lambda m: None)
    assert "lief gerade kein Agent" in gesprochen[1]
    assert not stopp.aus_gespraech(chef, "Gern, mache ich.", [], gesprochen.append, lambda m: None)
    assert "Ich halte die Agenten an." in stopp.als_text(chef)


def test_wege(personen):
    web = TestClient(app)
    kopf = {"Authorization": f"Bearer {web.post('/anmelden', json={'email': 'inhaber@nord.test', 'passwort': 'ein-langes-passwort'}).json()['schluessel']}"}
    assert web.post("/agenten/stopp", headers=kopf).json() == {"gestoppt": 0}
    assert web.post("/agenten/laeufe/00000000-0000-0000-0000-000000000000/stopp", headers=kopf).status_code == 404
