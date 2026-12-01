import pytest

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from server.anbindungen import verbindung
from server.post import ablage, entwuerfe
from tests.post.hilfe import mail
from tests.post.pdfs import einwilligung, unterschrift_png
from tests.post.test_wege import kopf, web  # noqa: F401  (die gemeinsame Vorrichtung)


@pytest.fixture
def lage(web, personen, monkeypatch):  # noqa: F811
    chef = personen["nord_inhaber"]
    verbindung.speichere(chef, "outlook", "Salem", "salem@unfold.test", {"zugang": "zu", "erneuerung": "er", "laeuft_ab": 2e9})
    ablage.speichere_mails(chef, [mail("m1", faden="f1", offen=True, anhaenge=[
        {"fremd_id": "a1", "name": "Einwilligung.pdf", "typ": "application/pdf", "groesse": 2000}])])
    bezug = entwuerfe.bezugsmail(chef, ablage.warten_auf_mich(chef)[0]["id"])
    nummer = entwuerfe.lege_an(chef, "", bezug, [bezug["von_email"]], "Herr Brandt")
    entwuerfe.ist_fertig(chef, nummer, "AW: Einwilligung", "Hallo,\nanbei das Formular.\nSalem", [])

    async def zugang(konto, fach=""):
        return "zu"

    async def anhang_inhalt(zugang, fremd_id, anhang_id):
        assert (fremd_id, anhang_id) == ("m1", "a1")
        return einwilligung()

    monkeypatch.setattr(anbindungen, "outlook_zugang", zugang)
    monkeypatch.setattr(anbieter.microsoft, "anhang_inhalt", anhang_inhalt)
    return {"ich": kopf(web, "inhaber@nord.test"), "fremd": kopf(web, "mitarbeiter@nord.test"), "pfad": f"/post/entwuerfe/{nummer}/dateien"}


def test_aus_der_mail_ausfuellen_unterschreiben_entfernen(web, lage):  # noqa: F811
    ich, pfad = lage["ich"], lage["pfad"]
    assert web.post(f"{pfad}/aus_der_mail", json={"anhang": "gibts-nicht"}, headers=ich).status_code == 404
    assert web.post(f"{pfad}/aus_der_mail", json={"anhang": "a1"}, headers=lage["fremd"]).status_code == 404
    datei_id = web.post(f"{pfad}/aus_der_mail", json={"anhang": "a1"}, headers=ich).json()["id"]
    datei = web.get(pfad, headers=ich).json()[0]
    assert (datei["name"], datei["herkunft"], datei["unterschrift_noetig"], datei["hat_unterschriftsfeld"], datei["vorschau"]) == (
        "Einwilligung.pdf", "aus_der_mail", False, True, True)
    assert [feld["bezeichnung"] for feld in datei["felder"]] == ["Datum", "Vorname", "Nachname"]
    stand = web.get("/post", headers=ich).json()["entwuerfe"][0]
    assert stand["dateien"][0]["id"] == datei_id and stand["sendebereit"]
    assert stand["anhaenge_der_mail"] == [{"id": "a1", "name": "Einwilligung.pdf", "groesse": 2000}]
    geaendert = web.patch(f"{pfad}/{datei_id}", json={"werte": {"f2": "Salem"}, "unterschrift_noetig": True}, headers=ich).json()
    assert geaendert["felder"][1]["wert"] == "Salem" and geaendert["unterschrift_noetig"]
    stand = web.get("/post", headers=ich).json()["entwuerfe"][0]
    assert not stand["sendebereit"] and "Unterschrift" in stand["hindernis"]
    assert web.post(f"{pfad}/{datei_id}/unterschrift", content=b"kein bild", headers=ich).status_code == 422
    assert web.post(f"{pfad}/{datei_id}/unterschrift", content=unterschrift_png(), headers=lage["fremd"]).status_code == 404
    assert web.post(f"{pfad}/{datei_id}/unterschrift", content=unterschrift_png(), headers=ich).json()["unterschrieben"]
    assert web.post(f"{pfad}/{datei_id}/unterschrift?seite=3&x=0.5&y=0.5", content=unterschrift_png(), headers=ich).status_code == 422
    assert web.get("/post", headers=ich).json()["entwuerfe"][0]["sendebereit"]
    vorschau = web.get(f"{pfad}/{datei_id}/vorschau", headers=ich)
    assert vorschau.headers["content-type"] == "image/png" and vorschau.content.startswith(b"\x89PNG")
    roh = web.get(f"{pfad}/{datei_id}", headers=ich)
    assert roh.headers["content-type"] == "application/pdf" and roh.content.startswith(b"%PDF")
    assert web.get(f"{pfad}/{datei_id}", headers=lage["fremd"]).status_code == 404
    assert web.delete(f"{pfad}/{datei_id}", headers=lage["fremd"]).status_code == 404
    assert web.delete(f"{pfad}/{datei_id}", headers=ich).json() == {"status": "entfernt"} and web.get(pfad, headers=ich).json() == []


def test_hochladen(web, lage):  # noqa: F811
    ich, pfad = lage["ich"], lage["pfad"]
    nummer = web.put(f"{pfad}?name=Ausweis.jpg", content=b"\xff\xd8bild", headers={**ich, "Content-Type": "image/jpeg"}).json()["id"]
    datei = web.get(pfad, headers=ich).json()[0]
    assert (datei["id"], datei["typ"], datei["groesse"], datei["felder"], datei["vorschau"]) == (nummer, "image/jpeg", 6, [], True)
    assert web.get(f"{pfad}/{nummer}/vorschau", headers=ich).content == b"\xff\xd8bild"
    assert web.patch(f"{pfad}/{nummer}", json={"werte": {}}, headers=ich).status_code == 422
    assert web.put(f"{pfad}?name=leer.txt", content=b"", headers=ich).status_code == 422
    text = web.put(f"{pfad}?name=notiz.txt", content=b"x", headers={**ich, "Content-Type": "text/plain"}).json()["id"]
    assert web.get(f"{pfad}/{text}/vorschau", headers=ich).status_code == 415
    assert web.put(f"{pfad}?name=x.txt", content=b"x", headers=lage["fremd"]).status_code == 404
