from datetime import datetime

from server.anrufe import folgen
from server.kern import protokoll

JETZT = datetime(2026, 12, 4, 11, 0)


def schritt(art, text="Angebot schicken", wann="", **mehr):
    return {"art": art, "text": text, "wann": wann, "dauer_minuten": 30, "an_name": "", "an_email": "", "angelegt": "", "hinweis": "", **mehr}


def test_adresse_nur_wenn_eindeutig():
    kontakte = [{"name": "Jan Brandt", "email": "Jan@Brandt.test"}, {"name": "Tim Weber", "email": "tim@a.test"}, {"name": "Tim Weber", "email": "tim@b.test"}]
    assert folgen.adresse(schritt("mail", an_name="Herr Brandt"), kontakte) == "jan@brandt.test"
    assert folgen.adresse(schritt("mail", an_name="Tim Weber"), kontakte) == "" and folgen.adresse(schritt("mail", an_name=""), kontakte) == ""
    assert folgen.adresse(schritt("mail", an_name="Tim Weber", an_email="gesagt@x.test"), kontakte) == "gesagt@x.test"


async def test_termine_und_entwuerfe_werden_vorbereitet(personen, monkeypatch):
    chef, termine, entwuerfe = personen["nord_inhaber"], [], []

    async def lege_vor(konto, titel, beginn, minuten=30, notiz=""):
        if titel == "kaputt":
            raise RuntimeError("Kalender weg")
        termine.append((titel, beginn, minuten, notiz))

    monkeypatch.setattr(folgen.termine, "lege_vor", lege_vor)
    monkeypatch.setattr(folgen.post, "verbunden", lambda konto: True)
    monkeypatch.setattr(folgen.post, "kontakte", lambda konto: [{"name": "Jan Brandt", "email": "jan@brandt.test"}])
    monkeypatch.setattr(folgen.post, "entwirf", lambda konto, anlass, mail_id=None, an=None, an_name="", art="antwort": entwuerfe.append((anlass, mail_id, an, an_name)))
    auswertung = {"kunde": "Herr Brandt", "zusammenfassung": "Er will ein Angebot.", "folgeschritte": [
        schritt("termin", "Rückruf Brandt", "2026-12-07T15:00"), schritt("termin", "gestern", "2026-12-03T15:00"), schritt("termin", "kaputt", "2026-12-08T09:00"),
        schritt("mail", "Angebot für acht Leute schicken.", an_name="Herr Brandt"), schritt("mail", "Unterlagen", an_name="Frau Unbekannt"),
        schritt("mail", "dritte Mail"), schritt("aufgabe", "Preis klären", "2026-12-08")]}
    fertig = await folgen.lege_an(chef, auswertung, JETZT)
    assert termine == [("Rückruf Brandt", datetime(2026, 12, 7, 15, 0), 30, "Aus dem Anruf mit Herr Brandt.")]
    assert [s["angelegt"] for s in fertig] == ["termin", "", "", "entwurf", "entwurf", "", ""]
    assert "Zukunft" in fertig[1]["hinweis"] and fertig[2]["hinweis"] == "Das konnte ich nicht vorbereiten." and fertig[4]["hinweis"].startswith("Ich kenne die Adresse nicht")
    assert [(e[2], e[3]) for e in entwuerfe] == [(["jan@brandt.test"], "Herr Brandt"), ([], "Frau Unbekannt")]      # höchstens zwei Mails je Anruf
    assert entwuerfe[0][0].startswith("Nach meinem Telefonat mit Herr Brandt: Angebot für acht Leute schicken.") and entwuerfe[0][1] is None
    assert auswertung["folgeschritte"][0]["angelegt"] == ""                                                        # die Eingabe bleibt unberührt
    eintrag = protokoll.lies(chef)[0]
    assert (eintrag["modul"], eintrag["aktion"], eintrag["einzelheiten"]) == ("anrufe", "folgeschritte", {"termine": 1, "entwuerfe": 2})


async def test_ohne_postfach_kein_entwurf(personen, monkeypatch):
    monkeypatch.setattr(folgen.post, "entwirf", lambda *a, **k: 1 / 0)
    fertig = await folgen.lege_an(personen["nord_inhaber"], {"folgeschritte": [schritt("mail")]}, JETZT)
    assert fertig[0]["angelegt"] == "" and "Kein Postfach verbunden" in fertig[0]["hinweis"] and protokoll.lies(personen["nord_inhaber"]) == []
