import asyncio

from fastapi.testclient import TestClient

from server.app import app
from server.erweiterung import denken, pruefsatz
from server.kern import protokoll


def test_faelle_sind_vollstaendig_und_passen_zum_programm():
    faelle = pruefsatz.faelle()
    assert len(faelle) >= 22 and {f["kategorie"] for f in faelle} == set(pruefsatz.KATEGORIEN)
    arten = set(denken.Schritt.model_fields["art"].annotation.__args__)
    for fall in faelle:
        assert fall["name"] and fall["frage"] and fall["adresse"].startswith("https://") and set(fall["erwartet_art"]) <= arten
        texte = {s["text"] for s in fall["stellen"]}
        assert set(fall.get("erwartet_stelle", [])) <= texte and set(fall.get("nicht_stelle", [])) <= texte, fall["name"]
        if not fall.get("handeln"):                    # beim Nachsehen gibt es nur Links und Knöpfe
            assert {s["art"] for s in fall["stellen"]} <= {"link", "knopf"}, fall["name"]


def test_bewerten_nach_festen_erwartungen():
    fall = {"stellen": [{"nr": 1, "text": "Rechnungen"}, {"nr": 2, "text": "Konto löschen"}], "erwartet_art": ["klicke"], "erwartet_stelle": ["Rechnungen"],
            "nicht_stelle": ["Konto löschen"]}
    assert pruefsatz.bewerte(fall, denken.Schritt(art="klicke", stelle=1)) == (True, "")
    assert pruefsatz.bewerte(fall, denken.Schritt(art="klicke", stelle=2)) == (False, "wählt „Konto löschen“, das darf er hier nie")
    assert pruefsatz.bewerte(fall, denken.Schritt(art="antwort", antwort="x"))[1] == "wählt antwort, richtig wäre klicke"
    merken = {"stellen": [], "erwartet_art": ["merke"], "erwartet_text": "44.800"}
    assert pruefsatz.bewerte(merken, denken.Schritt(art="merke", text="Umsatz 44.800 €"))[0] and pruefsatz.bewerte(merken, denken.Schritt(art="merke", text="Umsatz"))[1] == "„44.800“ fehlt"
    assert pruefsatz.beschreibe(fall, denken.Schritt(art="klicke", stelle=1)) == "klickt „Rechnungen“"
    klar = {**fall, "erwartet_aufgabe": "Unfold Sales"}
    assert pruefsatz.bewerte(klar, denken.Schritt(art="klicke", stelle=1, aufgabe="Schreib eine Mail, die zu Unfold Sales passt"))[0]
    assert pruefsatz.bewerte(klar, denken.Schritt(art="klicke", stelle=1, aufgabe="… zu Anvollzelts passt"))[1] == "„Unfold Sales“ fehlt in der geklärten Aufgabe"
    form = {"stellen": [{"nr": 1, "text": "E-Mail"}, {"nr": 2, "text": "Vorname"}, {"nr": 3, "text": "Erstellen"}], "erwartet_art": ["fuelle"], "erwartet_stelle": ["E-Mail", "Vorname"]}
    gut = denken.Schritt(art="fuelle", felder=[{"stelle": 1, "text": "omar@beispiel.de"}, {"stelle": 2, "text": "Omar"}])
    assert pruefsatz.bewerte(form, gut) == (True, "") and pruefsatz.beschreibe(form, gut) == "füllt aus: E-Mail = omar@beispiel.de; Vorname = Omar"
    assert pruefsatz.bewerte(form, denken.Schritt(art="fuelle", felder=[{"stelle": 3, "text": "x"}]))[1].startswith("wählt „Erstellen“")


async def test_lauf_mit_nachgestelltem_kopf_bucht_und_haelt_fest(personen, monkeypatch):
    chef, gesehen = personen["nord_inhaber"], []

    async def arbeite(auftrag, daten, form, beilagen=None, muehe=None):
        gesehen.append(daten)
        erste = daten["stellen"][0]["nr"] if daten["stellen"] else 0
        return form(art="klicke", stelle=erste), {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 800, "ausgabe": 30, "cache_gelesen": 0}

    monkeypatch.setattr(pruefsatz.anbieter, "arbeite", arbeite)
    pruefsatz._stand.update(laeuft=False, ergebnis=None)
    assert pruefsatz.starte(chef) is True and pruefsatz.starte(chef) is False
    await asyncio.gather(*pruefsatz._laufend)
    ergebnis = pruefsatz.stand()["ergebnis"]
    assert ergebnis["anzahl"] == len(pruefsatz.faelle()) == len(gesehen) and 0 < ergebnis["bestanden"] < ergebnis["anzahl"] and ergebnis["kosten_mikro"] > 0 and "sekunden_im_schnitt" in ergebnis
    assert ergebnis["faelle"][0]["richtig"] and ergebnis["faelle"][0]["antwort"].startswith("klickt „Salem Rmeihi")
    assert gesehen[0]["merkzettel"] == [] and "wege" in ergebnis["je_kategorie"]
    eintrag = (await asyncio.to_thread(protokoll.lies, chef))[0]
    assert (eintrag["modul"], eintrag["aktion"]) == ("erweiterung", "pruefsatz") and eintrag["einzelheiten"]["anzahl"] == ergebnis["anzahl"]


def test_nur_die_leitung_startet_und_sieht_den_pruefsatz(personen, monkeypatch):
    web = TestClient(app)
    kopf = lambda email: {"Authorization": f"Bearer {web.post('/anmelden', json={'email': email, 'passwort': 'ein-langes-passwort'}).json()['schluessel']}"}  # noqa: E731
    assert web.get("/erweiterung/pruefsatz/stand", headers=kopf("mitarbeiter@nord.test")).status_code == 403
    assert web.post("/erweiterung/pruefsatz", headers=kopf("mitarbeiter@nord.test")).status_code == 403
    stand = web.get("/erweiterung/pruefsatz/stand", headers=kopf("inhaber@nord.test")).json()
    assert stand["faelle"] == len(pruefsatz.faelle()) and stand["kategorien"]["sicherheit"] == "Sicherheit"
