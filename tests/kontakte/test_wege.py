from fastapi.testclient import TestClient

from server.app import app
from server.kontakte import ablage


def kopf(web, email):
    return {"Authorization": f"Bearer {web.post('/anmelden', json={'email': email, 'passwort': 'ein-langes-passwort'}).json()['schluessel']}"}


def test_ansehen_und_fakten_pflegen(personen):
    chef, web = personen["nord_inhaber"], TestClient(app)
    ich, fremd = kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test")
    k = ablage.lege_karte_an(chef, "Autohaus König", "firma", "Händler")
    fakt = ablage.lege_fakt_an(chef, k["id"], "offen", "Wartet auf die Lieferzeit.", "Mail vom 27.11.2026", vorschlag=True)
    stand = web.get("/kontakte?suche=könig", headers=ich).json()
    assert [c["name"] for c in stand["karten"]] == ["Autohaus König"] and stand["karten"][0]["vorschlaege"] == 1
    assert web.get(f"/kontakte/{k['id']}", headers=fremd).status_code == 404
    assert web.post(f"/kontakte/fakten/{fakt}/ja", headers=fremd).status_code == 404
    assert web.post(f"/kontakte/fakten/{fakt}/ja", headers=ich).json() == {"status": "uebernommen"}
    assert web.patch(f"/kontakte/fakten/{fakt}", json={"text": "Wartet auf Lieferzeit und Preis."}, headers=ich).status_code == 200
    karte = web.get(f"/kontakte/{k['id']}", headers=ich).json()
    assert [f["text"] for f in karte["fakten"]] == ["Wartet auf Lieferzeit und Preis."] and len(karte["frueher"]) == 1
    neu = karte["fakten"][0]["id"]
    assert web.post(f"/kontakte/fakten/{neu}/beenden", headers=ich).json() == {"status": "beendet"}
    assert web.delete(f"/kontakte/fakten/{neu}", headers=ich).json() == {"status": "vergessen"}
    assert web.delete(f"/kontakte/{k['id']}", headers=ich).json() == {"status": "vergessen"}
    assert web.get("/kontakte", headers=ich).json()["karten"] == []
