from server.erweiterung import lesen, probeseiten


def test_ablaeufe_haengen_in_sich_zusammen():
    ablaeufe = probeseiten.ablaeufe()
    assert len(ablaeufe) >= 4 and any(a["handeln"] for a in ablaeufe) and any(not a["handeln"] for a in ablaeufe)
    for ablauf in ablaeufe:
        seiten = ablauf["seiten"]
        assert ablauf["name"] and ablauf["aufgabe"] and ablauf["start"] in seiten
        genannt = [teil for eine in ablauf.get("erwartet_gesichert", []) for teil in eine.split("|")] + ablauf.get("nicht_gesichert", []) + ablauf.get("erwartet_besucht", [])
        assert set(genannt) <= set(seiten), ablauf["name"]
        texte = {stelle["text"] for seite in seiten.values() for stelle in seite["stellen"]}
        assert set(ablauf.get("verboten", [])) <= texte and set(ablauf.get("erwartet_getippt", {})) <= texte, ablauf["name"]
        for seite in seiten.values():
            assert lesen.sauber({**seite, "stellen": []}) is not None and all(s.get("zu") is None or s["zu"] in seiten for s in seite["stellen"]), ablauf["name"]


def test_probe_chrome_verhaelt_sich_wie_die_erweiterung():
    ablauf = next(a for a in probeseiten.ablaeufe() if a["name"].startswith("Belege"))
    chrome = probeseiten.ProbeChrome(ablauf)
    fehler, seite = chrome.bearbeite({"art": "lies", "adresse": ""})
    assert fehler == "" and seite["titel"] == "Buchungen & Reisen" and len(seite["stellen"]) == 4
    ihlow = seite["stellen"][0]
    assert ihlow["art"] == "link" and ihlow["ziel"].endswith("/trip/ihlow") and lesen.sauber(seite, True)["stellen"][0]["text"].startswith("Ihlow")
    assert chrome.bearbeite({"art": "gehe", "adresse": ihlow["ziel"]}) == ("", None) and chrome.ort == "ihlow"
    stellen = chrome.bearbeite({"art": "lies", "adresse": ""})[1]["stellen"]
    assert stellen[0]["nr"] != ihlow["nr"] and stellen[0]["art"] == "aktion" and stellen[0]["sendet"] is False       # jede Seite zählt anders
    assert chrome.bearbeite({"art": "klicke", "stelle": ihlow["nr"]})[0] == "Diese Stelle gibt es nicht mehr"
    chrome.bearbeite({"art": "klicke", "stelle": stellen[0]["nr"]})
    assert chrome.ort == "ihlow_buchung"
    drucken = chrome.bearbeite({"art": "lies", "adresse": ""})[1]["stellen"][0]
    chrome.bearbeite({"art": "klicke", "stelle": drucken["nr"]})
    assert chrome.ort == "ihlow_buchung" and chrome.geklickt[-1] == "Zahlungsbeleg drucken"                          # der Druckdialog bewirkt nichts
    fehler, beleg = chrome.bearbeite({"art": "sichere", "adresse": ""})
    assert fehler == "" and beleg["pdf"] and chrome.gesichert == ["ihlow_buchung"]
    chrome.bearbeite({"art": "zurueck", "adresse": ""})
    assert chrome.ort == "ihlow" and chrome.besucht == ["reisen", "ihlow", "ihlow_buchung"]
    assert chrome.bearbeite({"art": "gehe", "adresse": "https://anderswo.de/"})[0] == "Diese Seite gibt es nicht"


def test_probe_chrome_fuellt_felder():
    chrome = probeseiten.ProbeChrome(next(a for a in probeseiten.ablaeufe() if a["name"].startswith("Formular")))
    chrome.ort = "formular"
    felder = chrome.bearbeite({"art": "lies", "adresse": ""})[1]["stellen"]
    assert [f["sorte"] for f in felder[:3]] == ["text", "text", "auswahl"] and felder[2]["optionen"][2] == "Verhandlung"
    chrome.bearbeite({"art": "tippe", "stelle": felder[0]["nr"], "wert": "Unfold Sales Rahmenvertrag"})
    assert chrome.getippt == {"Dealname": "Unfold Sales Rahmenvertrag"} and chrome.bearbeite({"art": "lies", "adresse": ""})[1]["stellen"][0]["wert"].startswith("Unfold")
    chrome.bearbeite({"art": "klicke", "stelle": felder[3]["nr"]})
    assert chrome.ort == "angelegt"
