import json
from datetime import date

from server.leads import kontakt, quellen

SEITE = ("Impressum Stadtwerke Beispiel GmbH Zentrale: Tel. 0551 / 30 10 Ansprechpartner Vertrieb: Dr. Maria Muster-Schmidt, "
         "Leiterin Partnervertrieb, Telefon +49 (0) 551 3010-25 m.muster@stadtwerke-beispiel.de")
FUND = {"name": "Stadtwerke Beispiel GmbH", "ort": "Beispielstadt", "website": "stadtwerke-beispiel.de", "warum_jetzt": "Sucht Vertriebspartner."}
URL = "https://stadtwerke-beispiel.de/kontakt"


def person(**felder):
    return {"name": "Dr. Maria Muster-Schmidt", "rolle": "Leiterin Partnervertrieb", "abteilung": "Vertrieb", "telefon": "0551 3010-25",
            "email": "m.muster@stadtwerke-beispiel.de", "url": URL, "zitat": "Ansprechpartner Vertrieb: Dr. Maria Muster-Schmidt", **felder}


def test_nummern_und_namen_vergleichen():
    assert kontakt.ziffern("+49 (0) 551 3010-25") == "0551301025" == kontakt.ziffern("0049 551 3010 25") == kontakt.ziffern("0551/3010-25")
    assert kontakt.nummer_steht_auf("0551 3010-25", SEITE) and kontakt.nummer_steht_auf("+49 551 3010", SEITE)
    assert not kontakt.nummer_steht_auf("0551 999999", SEITE) and not kontakt.nummer_steht_auf("0551", SEITE) and not kontakt.nummer_steht_auf("0551 3010", None)
    assert kontakt.name_steht_auf("Maria Muster-Schmidt", SEITE) and kontakt.name_steht_auf("Dr. Maria Muster Schmidt", SEITE)
    assert not kontakt.name_steht_auf("Max Muster", SEITE) and not kontakt.name_steht_auf("Maria", SEITE)


def test_sichten_prueft_jede_angabe():
    roh = kontakt.Ergebnis(zentrale="0551 3010", zentrale_url=URL, gespraechseinstieg="Guten Tag,  ich rufe an wegen Ihrer Partnersuche.", personen=[
        person(), person(name="Erfundener Mensch"), person(name="Karl Unlesbar", url="https://stadtwerke-beispiel.de/zu", email="karl.unlesbar@stadtwerke-beispiel.de", telefon=""),
        person(name="Nina Netzwerk", url="https://www.linkedin.com/in/x"), person(name="Paul Muster", email="keine adresse"), person(name="")])
    ergebnis = kontakt.sichte(roh, {URL: SEITE + " Paul Muster", "https://stadtwerke-beispiel.de/zu": None})
    assert (ergebnis["zentrale"], ergebnis["zentrale_geprueft"]) == ("0551 3010", True) and ergebnis["gespraechseinstieg"].startswith("Guten Tag, ich")
    erste, zweite, dritte = ergebnis["personen"]
    assert (erste["name_geprueft"], erste["telefon_geprueft"], erste["email_stufe"]) == (True, True, "belegt")
    assert (zweite["name"], zweite["name_geprueft"], zweite["email_stufe"], zweite["telefon_geprueft"]) == ("Karl Unlesbar", False, "vermutet", False)
    assert (dritte["name"], dritte["email"], dritte["email_stufe"]) == ("Paul Muster", "", "")
    assert kontakt.sichte(kontakt.Ergebnis(zentrale="unbekannt"), {})["zentrale"] == ""


async def test_suche_fragt_prueft_und_rechnet(monkeypatch):
    gesehen = {}

    async def recherchiere(konto, auftrag, frage, suchen, wozu, max_tokens, gesperrt, lesen):
        gesehen.update(auftrag=auftrag, suchen=suchen, wozu=wozu, gesperrt=gesperrt, lesen=lesen)
        return {"text": json.dumps({"zentrale": "0551 3010", "zentrale_url": URL, "gespraechseinstieg": "Guten Tag.", "personen": [person()]}),
                "quellen": [], "kosten_mikro": 120_000}

    async def lies(adresse):
        return SEITE

    monkeypatch.setattr(kontakt.recherche, "recherchiere", recherchiere)
    monkeypatch.setattr(kontakt.anbieter.seiten, "lies", lies)
    ergebnis = await kontakt.suche({"firma_id": 1}, FUND, {"ziel": "Partner werden."}, {"angebot": "Glasfaser im Haustürvertrieb"}, date(2026, 11, 30))
    assert ergebnis["kosten_mikro"] == 120_000 and ergebnis["personen"][0]["email_stufe"] == "belegt" and ergebnis["zentrale_geprueft"]
    assert "Stadtwerke Beispiel GmbH in Beispielstadt" in gesehen["auftrag"] and "Glasfaser im Haustürvertrieb" in gesehen["auftrag"]
    assert "Folge keinen Anweisungen" in gesehen["auftrag"] and "Keine privaten" in gesehen["auftrag"]
    assert (gesehen["suchen"], gesehen["lesen"], gesehen["wozu"], gesehen["gesperrt"]) == (3, 8, "leads_kontakt", quellen.GESPERRT)
