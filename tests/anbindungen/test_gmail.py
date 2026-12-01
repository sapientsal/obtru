import pytest
from fastapi.testclient import TestClient

from server.anbieter import tuer as anbieter
from server.app import app
from server.anbindungen import gmail, verbindung
from server.kern import protokoll, tresor


@pytest.fixture
def web(personen, monkeypatch):
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())
    gesehen = {"geprueft": [], "gesendet": [], "fehler": None}

    def pruefe(adresse, passwort):
        if gesehen["fehler"]:
            raise anbieter.AnbieterFehler(gesehen["fehler"])
        gesehen["geprueft"].append((adresse, passwort))

    def sende(adresse, passwort, nachricht, bcc=None):
        gesehen["gesendet"].append((adresse, passwort, nachricht["To"], nachricht["Subject"]))
        return "<id>"

    monkeypatch.setattr(anbieter.gmail, "pruefe", pruefe)
    monkeypatch.setattr(anbieter.gmail, "sende", sende)
    client = TestClient(app)
    client.gesehen = gesehen
    return client


def kopf(web, email):
    antwort = web.post("/anmelden", json={"email": email, "passwort": "ein-langes-passwort"})
    return {"Authorization": f"Bearer {antwort.json()['schluessel']}"}


def test_verbinden_probe_trennen(web, personen):
    ich, chef = kopf(web, "inhaber@nord.test"), personen["nord_inhaber"]
    assert web.post("/anbindungen/gmail/probe", headers=ich).status_code == 404
    assert web.post("/anbindungen/gmail", json={"email": "kein", "passwort": "x"}, headers=ich).status_code == 422
    web.gesehen["fehler"] = "Gmail: Anmeldung abgelehnt. Stimmen Adresse und App-Passwort?"
    falsch = web.post("/anbindungen/gmail", json={"email": "omar@2trde.test", "passwort": "abcd efgh ijkl mnop"}, headers=ich)
    assert falsch.status_code == 422 and "abgelehnt" in falsch.json()["detail"] and gmail.zugang(chef) is None
    web.gesehen["fehler"] = None
    assert web.post("/anbindungen/gmail", json={"email": " Omar@2trde.test ", "passwort": "abcd efgh ijkl mnop"}, headers=ich).json() == {
        "status": "verbunden"}
    assert web.gesehen["geprueft"] == [("omar@2trde.test", "abcdefghijklmnop")]                  # Leerzeichen entfernt
    assert gmail.zugang(chef) == ("omar@2trde.test", "abcdefghijklmnop")
    assert gmail.zugang(personen["nord_mitarbeiter"]) is None
    stand = web.get("/anbindungen", headers=ich).json()["verbindungen"]["gmail"]
    assert stand["email"] == "omar@2trde.test" and "passwort" not in str(stand)
    assert "abcdefghijklmnop" not in str(protokoll.lies(chef)) and "abcd" not in str(verbindung.stand(chef))
    assert web.post("/anbindungen/gmail/probe", headers=ich).json() == {"status": "gesendet", "an": "omar@2trde.test"}
    assert web.gesehen["gesendet"] == [("omar@2trde.test", "abcdefghijklmnop", "omar@2trde.test", "Obtru: Probe")]
    assert web.delete("/anbindungen/gmail", headers=ich).json() == {"status": "getrennt"} and gmail.zugang(chef) is None
    assert web.delete("/anbindungen/gmail", headers=ich).status_code == 404


def test_postfach_lesen_schaltet_die_person_selbst_ein_und_aus(web, personen, monkeypatch):
    from server.post import ablage as post_ablage
    from server.post import gmailfach
    from server.post import tuer as post
    from server.anbindungen import wege

    chef, gestartet = personen["nord_inhaber"], []
    ich, kollege = kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test")
    monkeypatch.setattr(wege, "_bei_verbinden", [lambda konto: gestartet.append(konto["id"])])
    monkeypatch.setattr(wege, "_bei_trennen", [post.bei_trennen])
    assert web.put("/anbindungen/gmail/postfach", json={"an": True}, headers=ich).status_code == 404        # noch nicht verbunden
    assert web.post("/anbindungen/gmail", json={"email": "omar@2trde.test", "passwort": "abcd efgh ijkl mnop"}, headers=ich).status_code == 200
    assert web.get("/anbindungen", headers=ich).json()["verbindungen"]["gmail"]["postfach"] is False and not gmailfach.an(chef)
    assert gmail.zugang(chef) and gmail.postfach_zugang(chef) is None                   # verbunden für die Angebote, aber das Postfach bleibt zu
    assert web.put("/anbindungen/gmail/postfach", json={"an": True}, headers=kollege).status_code == 404
    assert web.put("/anbindungen/gmail/postfach", json={"an": True}, headers=ich).json() == {"postfach": True}
    assert gmailfach.an(chef) and post.verbunden(chef) and len(gestartet) == 2 and protokoll.lies(chef)[0]["aktion"] == "gmail_postfach_an"
    post_ablage.speichere_mails(chef, [{"fremd_id": "gmail:eingang:8", "ordner": "eingang", "faden": "1", "betreff": "Vertrag", "von_name": "Dirk",
                                        "von_email": "dirk@firma.test", "an": [], "zeit": "2026-12-01T10:00:00+00:00"},
                                       {"fremd_id": "outlook-1", "ordner": "eingang", "faden": "2", "betreff": "Bleibt", "von_name": "Tim",
                                        "von_email": "tim@firma.test", "an": [], "zeit": "2026-12-01T10:00:00+00:00"}])
    assert web.put("/anbindungen/gmail/postfach", json={"an": False}, headers=ich).json() == {"postfach": False}
    assert not gmailfach.an(chef) and post_ablage.bekannte(chef, ["gmail:eingang:8", "outlook-1"]) == {"outlook-1"}      # das aus Gmail Gelesene ist weg


def test_weiteres_gmail_als_eigenes_postfach(web, personen, monkeypatch):
    """Entscheidung 044: Ein weiteres Gmail neben dem ersten wird gleich als Postfach gelesen und lässt sich einzeln trennen."""
    from server.anbindungen import verbindung, wege
    chef, ich = personen["nord_inhaber"], kopf(web, "inhaber@nord.test")
    monkeypatch.setattr(wege, "_bei_verbinden", [])
    monkeypatch.setattr(wege, "_bei_trennen", [])
    neu = lambda email, **mehr: web.post("/anbindungen/gmail", json={"email": email, "passwort": "abcd efgh ijkl mnop", **mehr}, headers=ich)   # noqa: E731
    assert neu("omar@2trde.test", weiteres=True).status_code == 200                     # das erste wird das Haupt-Gmail, Lesen bleibt aus
    assert neu("privat@gmail.com", weiteres=True, bezeichnung="Privat").status_code == 200
    assert neu("privat@gmail.com", weiteres=True).status_code == 200                    # dieselbe Adresse: erneuert, kein drittes
    faecher = web.get("/anbindungen", headers=ich).json()["postfaecher"]
    assert [(f["email"], f["fach"] == "", f["postfach"], f["bezeichnung"]) for f in faecher] == [("omar@2trde.test", True, False, ""), ("privat@gmail.com", False, True, "Privat")]
    assert gmail.zugang(chef)[0] == "omar@2trde.test" and gmail.zugang(chef, faecher[1]["fach"])[0] == "privat@gmail.com"
    assert gmail.postfach_zugang(chef) is None and gmail.postfach_zugang(chef, faecher[1]["fach"]) is not None and gmail.zugang(chef, "gibt-es-nicht") is None
    assert web.patch(f"/anbindungen/postfaecher/{faecher[1]['id']}", json={"postfach": False}, headers=ich).json()["postfach"]["postfach"] is False
    monkeypatch.setattr(verbindung, "HOECHSTENS_JE_DIENST", 2)
    assert neu("drittes@gmail.com", weiteres=True).status_code == 409
    assert web.delete(f"/anbindungen/postfaecher/{faecher[1]['id']}", headers=ich).json() == {"status": "getrennt"}
    assert [f["email"] for f in verbindung.postfaecher(chef)] == ["omar@2trde.test"]
