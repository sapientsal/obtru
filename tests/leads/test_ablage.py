from server.leads import ablage

AUFTRAG = {"ziel": "Netzbetreiber finden", "sucht": "firmen", "land": "Deutschland", "regionen": [], "signale": [], "pflichtfelder": ["firma"],
           "ausschluesse": []}
PLAN = {"sucher": [{"quellenart": "presse", "wozu": "Meldungen", "anfragen": ["Glasfaser Vertriebspartner gesucht"]}]}


def test_profil_gehoert_der_firma_und_wird_nur_ergaenzt(personen):
    chef, kollege, fremd = personen["nord_inhaber"], personen["nord_mitarbeiter"], personen["sued_inhaber"]
    assert ablage.profil(chef)["angebot"] == ""
    assert ablage.setze_profil(chef, {"angebot": "  Glasfaser im   Haustürvertrieb ", "unbekannt": "x"})["angebot"] == "Glasfaser im Haustürvertrieb"
    ergaenzt = ablage.setze_profil(kollege, {"angebot": "Etwas anderes", "zielkunden": "Netzbetreiber"}, nur_leere=True)
    assert (ergaenzt["angebot"], ergaenzt["zielkunden"]) == ("Glasfaser im Haustürvertrieb", "Netzbetreiber")
    assert ablage.setze_profil(kollege, {"zielkunden": "  "}, nur_leere=True)["zielkunden"] == "Netzbetreiber"
    assert ablage.profil(kollege)["angebot"] == "Glasfaser im Haustürvertrieb" and ablage.profil(fremd)["angebot"] == ""


def test_auftrag_vom_entwurf_bis_zum_ja(personen):
    chef, kollege, fremd = personen["nord_inhaber"], personen["nord_mitarbeiter"], personen["sued_inhaber"]
    eintrag = ablage.lege_an(chef, "Welche Netzbetreiber suchen Partner?", AUFTRAG, PLAN, ["Österreich geht noch nicht."])
    assert eintrag["status"] == "entwurf" and eintrag["plan"] == PLAN and eintrag["hinweise"] == ["Österreich geht noch nicht."]
    assert ablage.letzter_entwurf(chef)["id"] == eintrag["id"]
    for anderer in (kollege, fremd):
        assert ablage.hole(anderer, eintrag["id"]) is None and ablage.liste(anderer) == []
        assert ablage.bestaetige(anderer, eintrag["id"], "schnell") is None and not ablage.verwirf(anderer, eintrag["id"])
    fertig = ablage.bestaetige(chef, eintrag["id"], "gruendlich")
    assert (fertig["status"], fertig["stufe"]) == ("bestaetigt", "gruendlich") and fertig["bestaetigt_am"]
    assert ablage.bestaetige(chef, eintrag["id"], "schnell") is None and ablage.letzter_entwurf(chef) is None


def test_verworfenes_verschwindet(personen):
    chef = personen["nord_inhaber"]
    eintrag = ablage.lege_an(chef, "", AUFTRAG, PLAN, [])
    assert eintrag["frage"] == "Recherche" and ablage.verwirf(chef, eintrag["id"]) and not ablage.verwirf(chef, eintrag["id"])
    assert ablage.liste(chef) == [] and ablage.hole(chef, eintrag["id"])["status"] == "verworfen"


def test_status_kosten_und_neustart(personen):
    chef = personen["nord_inhaber"]
    eintrag = ablage.lege_an(chef, "x", AUFTRAG, PLAN, [])
    ablage.bestaetige(chef, eintrag["id"], "schnell")
    ablage.setze_status(chef, eintrag["id"], "laeuft")
    assert ablage.laeuft(chef) and ablage.hole(chef, eintrag["id"])["fertig_am"] is None
    assert ablage.halte_alle_an() == 1 and not ablage.laeuft(chef)
    assert "Neustart" in ablage.hole(chef, eintrag["id"])["ergebnis"]
    ablage.setze_status(chef, eintrag["id"], "fertig", "3 Firmen gefunden.", 40_000)
    ablage.setze_status(chef, eintrag["id"], "fertig", "4 Firmen gefunden.", 10_000)
    stand = ablage.hole(chef, eintrag["id"])
    assert (stand["status"], stand["ergebnis"], stand["kosten_mikro"]) == ("fertig", "4 Firmen gefunden.", 50_000) and stand["fertig_am"]
