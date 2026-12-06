from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from server.anbieter import tuer as anbieter
from server.anbindungen import verbindung
from server.app import app
from server.kern import tresor
from server.post import ablage, abruf, probe, wege
from server.post import entwuerfe as entwuerfe_ablage
from tests.post.hilfe import mail


@pytest.fixture
def web(personen, monkeypatch):
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())
    wege._zuletzt.clear()
    return TestClient(app)


def kopf(web, email):
    antwort = web.post("/anmelden", json={"email": email, "passwort": "ein-langes-passwort"})
    return {"Authorization": f"Bearer {antwort.json()['schluessel']}"}


def test_ueberblick_nur_mit_verbundenem_postfach(web, personen):
    ich, chef = kopf(web, "inhaber@nord.test"), personen["nord_inhaber"]
    assert web.get("/post").status_code == 401 and web.get("/post", headers=ich).json() == {"verbunden": False}
    verbindung.speichere(chef, "outlook", "Salem", "salem@unfold.test", {"zugang": "zu", "erneuerung": "er", "laeuft_ab": 2e9})
    ablage.speichere_mails(chef, [mail("frage", faden="f1", vor_tagen=3, offen=True)])
    stand = web.get("/post", headers=ich).json()
    assert stand["verbunden"] and stand["email"] == "salem@unfold.test" and len(stand["heute"]) == 10
    assert stand["mails_warten_auf_antwort"][0]["von"] == "Herr Brandt" and stand["termine"] == []
    assert web.get("/post", headers=kopf(web, "mitarbeiter@nord.test")).json() == {"verbunden": False}


def test_jetzt_abrufen_und_probe(web, monkeypatch):
    ich, antworten = kopf(web, "inhaber@nord.test"), [None, anbieter.AnbieterFehler("Microsoft 503"), {"mails": 2, "termine": 1}]

    async def rufe_ab(konto):
        antwort = antworten.pop(0)
        if isinstance(antwort, Exception):
            raise antwort
        return antwort

    monkeypatch.setattr(abruf, "rufe_ab", rufe_ab)
    assert web.post("/post/abrufen", headers=ich).status_code == 409
    assert web.post("/post/abrufen", headers=ich).status_code == 429
    wege._zuletzt.clear()
    assert web.post("/post/abrufen", headers=ich).status_code == 502
    wege._zuletzt.clear()
    assert web.post("/post/abrufen", headers=ich).json() == {"mails": 2, "termine": 1}

    async def pruefe_alle():
        return {"bestanden": 8, "anzahl": 8, "faelle": []}

    monkeypatch.setattr(probe, "pruefe_alle", pruefe_alle)
    monkeypatch.delenv("DEMO_ANMELDUNG", raising=False)
    assert web.post("/post/probe", headers=ich).status_code == 403
    monkeypatch.setenv("DEMO_ANMELDUNG", "1")
    assert web.post("/post/probe", headers=ich).json()["bestanden"] == 8


def test_entwuerfe_anstossen_aendern_senden_verwerfen(web, personen, mit_vorlage, monkeypatch):
    from server.anbindungen import tuer as anbindungen
    from server.post import entwerfen, entwuerfe, senden

    ich, chef = kopf(web, "inhaber@nord.test"), personen["nord_inhaber"]
    assert web.post("/post/entwuerfe", json={"anlass": "x"}, headers=ich).status_code == 409          # kein Postfach
    verbindung.speichere(chef, "outlook", "Salem", "salem@unfold.test", {"zugang": "zu", "erneuerung": "er", "laeuft_ab": 2e9})
    ablage.speichere_mails(chef, [mail("m1", faden="f1", vor_tagen=2, offen=True, betreff="Vertrag")])
    mail_id = str(ablage.warten_auf_mich(chef)[0]["id"])
    gestartet, gesendet, gelernt = [], [], []
    monkeypatch.setattr(entwerfen, "starte_schreiben", lambda konto, nummer: gestartet.append(nummer))
    monkeypatch.setattr(senden, "lerne_aus_korrektur", lambda konto, alt, neu, worum="": gelernt.append(neu))

    async def zugang(konto, fach=""):
        return "zu"

    async def antworte(zugang, fremd_id, an, text, dateien=None):
        gesendet.append((fremd_id, an, text))

    monkeypatch.setattr(anbindungen, "outlook_zugang", zugang)
    monkeypatch.setattr(anbieter.microsoft, "antworte", antworte)
    assert web.post("/post/entwuerfe", json={"mail_id": "00000000-0000-0000-0000-000000000000"}, headers=ich).status_code == 404
    nummer = web.post("/post/entwuerfe", json={"mail_id": mail_id, "anlass": "Laufzeit passt"}, headers=ich).json()["id"]
    assert [str(n) for n in gestartet] == [nummer]
    stand = web.get("/post", headers=ich).json()["entwuerfe"][0]
    assert (stand["status"], stand["an"], stand["antwort"], stand["sendebereit"], stand["hindernis"]) == (
        "wird_geschrieben", ["brandt@wobcom.test"], True, False, "")
    entwuerfe.ist_fertig(chef, nummer, "AW: Vertrag", "Hallo Herr Brandt, [Bitte ergänzen: Startdatum].", ["Startdatum"])
    senden.beantrage(chef, nummer)
    stand = web.get("/post", headers=ich).json()["entwuerfe"][0]
    assert stand["status"] == "offen" and stand["sendebereit"] is False and "Ergänzen" in stand["hindernis"]
    assert web.post(f"/post/entwuerfe/{nummer}/senden", json={}, headers=ich).status_code == 422 and gesendet == []
    assert web.patch(f"/post/entwuerfe/{nummer}", json={"text": " "}, headers=ich).status_code == 422
    assert web.patch(f"/post/entwuerfe/{nummer}", json={"text": "Zwischenstand"}, headers=kopf(web, "mitarbeiter@nord.test")).status_code == 404
    assert web.post(f"/post/entwuerfe/{nummer}/senden", json={"text": "Hallo Herr Brandt, ab Januar passt."}, headers=ich).json() == {"status": "gesendet"}
    assert gesendet == [("m1", ["brandt@wobcom.test"], "Hallo Herr Brandt, ab Januar passt.")] and gelernt == ["Hallo Herr Brandt, ab Januar passt."]
    assert web.get("/post", headers=ich).json()["entwuerfe"] == []
    assert web.post(f"/post/entwuerfe/{nummer}/senden", json={}, headers=ich).status_code == 404
    weg = web.post("/post/entwuerfe", json={"mail_id": mail_id}, headers=ich).json()["id"]
    assert web.post(f"/post/entwuerfe/{weg}/verwerfen", headers=ich).json() == {"status": "verworfen"}
    assert web.post(f"/post/entwuerfe/{weg}/verwerfen", headers=ich).status_code == 404


def test_im_blick_behalten_und_beenden(web, personen):
    ich, chef = kopf(web, "inhaber@nord.test"), personen["nord_inhaber"]
    verbindung.speichere(chef, "outlook", "Salem", "salem@unfold.test", {"zugang": "zu", "erneuerung": "er", "laeuft_ab": 2e9})
    ablage.speichere_mails(chef, [mail("s1", "gesendet", faden="f1", vor_tagen=4, offen=True, betreff="Preisliste", an=["tim@unfold.test"]),
                                  mail("e1", faden="f2", vor_tagen=1, offen=True)])
    gesendet, eingang = ablage.ich_warte_auf(chef)[0]["id"], ablage.warten_auf_mich(chef)[0]["id"]
    assert web.post("/post/vorgaenge", json={"mail_id": str(eingang)}, headers=ich).status_code == 404
    nummer = web.post("/post/vorgaenge", json={"mail_id": str(gesendet), "frist_tage": 99}, headers=ich).json()["id"]
    assert web.post("/post/vorgaenge", json={"mail_id": str(gesendet)}, headers=ich).status_code == 409
    vorgang = web.get("/post", headers=ich).json()["vorgaenge"][0]
    assert (vorgang["id"], vorgang["status"], vorgang["an_name"], vorgang["versuche"], vorgang["hoechstens"]) == (nummer, "wartet", "tim@unfold.test", 0, 2)
    assert vorgang["verlauf"][0]["text"] == "Mail gesendet"
    assert web.post(f"/post/vorgaenge/{nummer}/beenden", headers=kopf(web, "mitarbeiter@nord.test")).status_code == 404
    assert web.post(f"/post/vorgaenge/{nummer}/beenden", headers=ich).json() == {"status": "beendet"}
    assert web.post(f"/post/vorgaenge/{nummer}/beenden", headers=ich).status_code == 404
    assert web.get("/post", headers=ich).json()["vorgaenge"][0]["status"] == "beendet"


def test_postfaecher_in_der_uebersicht_und_am_entwurf(web, personen, mit_vorlage, monkeypatch):
    """Entscheidung 044: Die App sieht alle Postfächer; bei einer neuen Mail lässt sich das Postfach wählen, bei einer Antwort nicht."""
    from server.post import entwerfen
    from tests.post.hilfe import verbinde
    ich, chef = kopf(web, "inhaber@nord.test"), personen["nord_inhaber"]
    firma = verbinde(monkeypatch, chef, bezeichnung="Geschäftlich")
    privat = verbinde(monkeypatch, chef, email="salem@privat.test", fach="zwei", bezeichnung="Privat", privat=True)
    verbindung.melde(chef, "outlook", "Anmeldung gilt nicht mehr", fach="zwei")
    stand = web.get("/post", headers=ich).json()
    assert [(f["name"], f["privat"], f["haupt"], f["status"]) for f in stand["postfaecher"]] == [("Geschäftlich", False, True, "verbunden"), ("Privat", True, False, "fehler")]
    assert stand["status"] == "fehler" and stand["fehler"] == "Privat: Anmeldung gilt nicht mehr" and stand["email"] == "salem@unfold.test"
    monkeypatch.setattr(entwerfen, "starte_schreiben", lambda konto, nummer: None)
    ablage.speichere_mails(chef, [mail("p1", vor_tagen=1, offen=True)], privat["id"])
    mail_id = str(ablage.warten_auf_mich(chef)[0]["id"])
    antwort = web.post("/post/entwuerfe", json={"mail_id": mail_id}, headers=ich).json()["id"]
    neu = web.post("/post/entwuerfe", json={"anlass": "Preisliste", "an": ["tim@unfold.test"]}, headers=ich).json()["id"]
    gewaehlt = web.post("/post/entwuerfe", json={"anlass": "Sonntag", "an": ["mama@privat.test"], "postfach_id": str(privat["id"])}, headers=ich).json()["id"]
    assert web.post("/post/entwuerfe", json={"anlass": "x", "postfach_id": "00000000-0000-0000-0000-000000000001"}, headers=ich).status_code == 404
    for nummer in (antwort, neu, gewaehlt):
        entwuerfe_ablage.ist_fertig(chef, UUID(nummer), "Betreff", "Text", [])
    je = {e["id"]: e for e in web.get("/post", headers=ich).json()["entwuerfe"]}
    assert (je[antwort]["postfach"], je[antwort]["postfach_privat"], je[antwort]["postfach_waehlbar"]) == ("Privat", True, False)
    assert (je[neu]["postfach"], je[neu]["postfach_waehlbar"]) == ("Geschäftlich", True) and je[gewaehlt]["postfach"] == "Privat"
    assert web.patch(f"/post/entwuerfe/{neu}", json={"postfach_id": str(privat["id"])}, headers=ich).status_code == 200
    assert web.patch(f"/post/entwuerfe/{antwort}", json={"postfach_id": str(firma["id"])}, headers=ich).status_code == 409   # die Antwort bleibt, wo die Mail ankam
    assert web.patch(f"/post/entwuerfe/{neu}", json={"postfach_id": "00000000-0000-0000-0000-000000000001"}, headers=ich).status_code == 409
    assert {e["id"]: e["postfach"] for e in web.get("/post", headers=ich).json()["entwuerfe"]}[neu] == "Privat"


def test_planen_und_zuruecknehmen_ueber_die_adressen(web, monkeypatch):
    from datetime import UTC, datetime, timedelta
    ich = kopf(web, "inhaber@nord.test")
    assert web.post(f"/post/entwuerfe/{UUID(int=1)}/planen", json={"senden_am": (datetime.now(UTC) + timedelta(hours=1)).isoformat()}, headers=ich).status_code == 404
    assert web.post(f"/post/entwuerfe/{UUID(int=1)}/planung-aufheben", headers=ich).status_code == 404
    assert web.post(f"/post/entwuerfe/{UUID(int=1)}/planen", json={}, headers=ich).status_code == 422
