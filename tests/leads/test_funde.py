from datetime import date, timedelta

from server.leads import ablage, funde
from tests.leads.test_ablage import AUFTRAG, PLAN


def quelle(url, geprueft=True):
    return {"url": url, "titel": "Meldung", "zitat": "Wir suchen Vertriebspartner.", "datum": "2026-11-20", "geprueft": geprueft}


def fund(**felder):
    return {"art": "firma", "name": "Stadtwerke Beispiel GmbH", "ort": "Beispielstadt", "website": "https://www.stadtwerke-beispiel.de/partner",
            "signal": "sucht Vertriebspartner", "warum_jetzt": "Sucht seit November Agenturen für die Vorvermarktung.", "datum": date(2026, 11, 20),
            "quellen": [quelle("https://www.stadtwerke-beispiel.de/partner")], **felder}


def test_schluessel_bereich_und_stufe():
    assert funde.bereich("https://www.Stadtwerke-Beispiel.de/x") == "stadtwerke-beispiel.de" == funde.bereich("stadtwerke-beispiel.de")
    assert funde.schluessel("firma", "Egal", "www.firma.de") == "firma.de"
    assert funde.schluessel("firma", "Stadtwerke Beispiel GmbH & Co. KG") == "stadtwerke beispiel" and funde.schluessel("ort", "Gemeinde Rosdorf") == "rosdorf"
    assert funde.schluessel("firma", "Stadtwerke Schweinfurt (mit Telekom und RegioNet)") == funde.schluessel("firma", "Stadtwerke Schweinfurt")
    assert funde.stufe([quelle("https://a.de/1"), quelle("https://www.a.de/2")]) == "einfach"
    assert funde.stufe([quelle("https://a.de/1"), quelle("https://b.de/2")]) == "belegt" and funde.stufe([quelle("https://a.de", False)]) == "vermutet"


def test_speichern_fuehrt_zusammen_und_trennt_personen(personen):
    chef, kollege, fremd = personen["nord_inhaber"], personen["nord_mitarbeiter"], personen["sued_inhaber"]
    auftrag = ablage.lege_an(chef, "x", AUFTRAG, PLAN, [])["id"]
    assert funde.speichere(chef, auftrag, fund())
    assert not funde.speichere(chef, auftrag, fund(name="Stadtwerke Beispiel", datum=date(2026, 11, 25),
                                                  quellen=[quelle("https://zeitung.de/a"), quelle("https://www.stadtwerke-beispiel.de/partner")]))
    assert funde.speichere(chef, auftrag, fund(art="ort", name="Gemeinde Rosdorf", website="", quellen=[quelle("https://rosdorf.de", False)]))
    stand = funde.liste(chef, auftrag)
    assert [(f["name"], f["stufe"], len(f["quellen"])) for f in stand] == [("Stadtwerke Beispiel GmbH", "belegt", 2), ("Gemeinde Rosdorf", "vermutet", 1)]
    assert stand[0]["datum"] == date(2026, 11, 25) and stand[0]["website"] == "stadtwerke-beispiel.de"
    assert funde.liste(kollege) == [] and funde.liste(fremd) == [] and not funde.verwirf(kollege, stand[0]["id"])
    assert funde.verwirf(chef, stand[1]["id"]) and [f["name"] for f in funde.liste(chef)] == ["Stadtwerke Beispiel GmbH"]


def test_alte_funde_werden_geloescht(personen):
    chef = personen["nord_inhaber"]
    auftrag = ablage.lege_an(chef, "x", AUFTRAG, PLAN, [])["id"]
    funde.speichere(chef, auftrag, fund())
    assert funde.raeume_auf() == 0 and funde.raeume_auf(date.today() + timedelta(days=29)) == 0
    assert funde.raeume_auf(date.today() + timedelta(days=32)) == 1 and funde.liste(chef) == []


def test_kontakt_speichern_ersetzen_und_neustart(personen):
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    auftrag = ablage.lege_an(chef, "x", AUFTRAG, PLAN, [])["id"]
    funde.speichere(chef, auftrag, fund())
    nummer = funde.liste(chef)[0]["id"]
    mensch = {"name": "Maria Muster", "rolle": "Leiterin Partnervertrieb", "abteilung": "Vertrieb", "telefon": "0551 3010-25", "telefon_geprueft": True,
              "email": "m.muster@stadtwerke-beispiel.de", "email_stufe": "belegt", "name_geprueft": True, "quelle_url": "https://stadtwerke-beispiel.de/kontakt", "zitat": "…"}
    ergebnis = {"zentrale": "0551 3010", "zentrale_geprueft": True, "gespraechseinstieg": "Guten Tag.", "personen": [mensch, {**mensch, "name": "Zweiter Mensch"}]}
    funde.setze_kontakt_stand(chef, [nummer], "laeuft")
    assert ablage.laeuft(chef) and not ablage.laeuft(kollege)
    assert funde.halte_kontaktsuche_an() == 1 and funde.hole(chef, nummer)["kontakt_stand"] == ""
    assert funde.speichere_kontakt(kollege, nummer, ergebnis) == "nichts" and funde.speichere_kontakt(chef, nummer, ergebnis) == "gefunden"
    stand = funde.hole(chef, nummer)
    assert (stand["zentrale"], stand["kontakt_stand"], len(stand["kontakte"])) == ("0551 3010", "gefunden", 2) and stand["kontakt_geprueft_am"]
    assert funde.speichere_kontakt(chef, nummer, {**ergebnis, "personen": [mensch]}) == "gefunden" and len(funde.hole(chef, nummer)["kontakte"]) == 1
    leer = {"zentrale": "", "zentrale_geprueft": False, "gespraechseinstieg": "", "personen": []}
    assert funde.speichere_kontakt(chef, nummer, leer) == "nichts" and funde.hole(chef, nummer)["kontakte"] == []
    assert funde.hole(kollege, nummer) is None
