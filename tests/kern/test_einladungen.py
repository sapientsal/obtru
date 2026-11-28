import pytest
from fastapi.testclient import TestClient

from server.app import app
from server.kern import demo, einladungen, konten
from server.kern.datenbank import system_verbindung


def test_einladen_und_passwort_selbst_festlegen(personen):
    ergebnis = einladungen.lade_ein(" Testfirma Autohandel ", " Omar ", " Partner@Beispiel.test ")
    konto = konten.finde_fuer_anmeldung("partner@beispiel.test")
    assert konto["firma_id"] == ergebnis["firma_id"] and konto["rolle"] == "inhaber" and not konto["demo_konto"]
    assert "partner@beispiel.test" not in [k["email"] for k in demo.demo_konten()]          # nicht in der Liste der Testkonten
    with pytest.raises(ValueError, match="schon ein Konto"):
        einladungen.lade_ein("Andere", "X", "partner@beispiel.test")
    with pytest.raises(ValueError, match="mindestens"):
        einladungen.loese_ein(ergebnis["schluessel"], "kurz")
    eingeloest = einladungen.loese_ein(ergebnis["schluessel"], "ein-sehr-langes-passwort")
    assert eingeloest["email"] == "partner@beispiel.test" and "passwort_hash" not in eingeloest
    with pytest.raises(LookupError, match="gilt nicht mehr"):                                  # nur einmal
        einladungen.loese_ein(ergebnis["schluessel"], "noch-ein-langes-passwort")
    neu = einladungen.erneuere(ergebnis["firma_id"], ergebnis["konto_id"])
    with system_verbindung() as verbindung:
        verbindung.execute("UPDATE einladungen SET gueltig_bis = now() - interval '1 minute' WHERE eingeloest_am IS NULL")
    with pytest.raises(LookupError):                                                              # abgelaufen
        einladungen.loese_ein(neu, "ein-sehr-langes-passwort")
    with pytest.raises(LookupError):
        einladungen.loese_ein("erfunden", "ein-sehr-langes-passwort")
    with pytest.raises(ValueError, match="fehlen"):
        einladungen.lade_ein("", "Omar", "keine-adresse")


def test_ueber_die_admin_seite_und_den_link(personen, monkeypatch):
    monkeypatch.setenv("DEMO_ANMELDUNG", "1")
    web = TestClient(app)
    admin = {"Authorization": f"Bearer {web.post('/demo/admin-anmelden').json()['schluessel']}"}
    assert web.post("/admin/einladungen", json={"firma": "Testfirma Autohandel", "name": "Omar", "email": "o@b.test"}).status_code == 401
    antwort = web.post("/admin/einladungen", json={"firma": "Testfirma Autohandel", "name": "Omar", "email": "o@b.test"}, headers=admin)
    assert antwort.status_code == 201 and antwort.json()["gueltig_tage"] == 3
    schluessel = antwort.json()["schluessel"]
    assert web.post("/anmelden", json={"email": "o@b.test", "passwort": "irgendwas-langes"}).status_code == 401
    assert web.post("/einladung", json={"schluessel": schluessel, "passwort": "kurz"}).status_code == 422
    drin = web.post("/einladung", json={"schluessel": schluessel, "passwort": "mein-eigenes-passwort"})
    assert drin.status_code == 200 and drin.json()["konto"]["name"] == "Omar" and drin.json()["schluessel"]
    assert web.post("/einladung", json={"schluessel": schluessel, "passwort": "mein-eigenes-passwort"}).status_code == 410
    assert web.post("/anmelden", json={"email": "o@b.test", "passwort": "mein-eigenes-passwort"}).status_code == 200
    assert web.post("/admin/einladungen", json={"firma": "X", "name": "Y", "email": "o@b.test"}, headers=admin).status_code == 422
