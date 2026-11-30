from server.leads import quellen


def test_gesperrte_quellen_werden_erkannt():
    assert quellen.gesperrt("site:linkedin.com Vertriebsleiter Glasfaser") == "linkedin.com"
    assert quellen.gesperrt("Geschäftsführer bei Xing finden").lower() == "xing"
    assert quellen.gesperrt("Gelbe Seiten Elektriker Kassel")
    assert quellen.gesperrt("Glasfaser Vorvermarktung Landkreis Göttingen 2026") == ""
    assert quellen.gesperrt("Taxing rules") == ""          # „xing“ nur als ganzes Wort


def test_stufen_und_kosten():
    assert quellen.kosten_text("schnell") == "geschätzt 0,50 bis 1,50 Euro"
    assert quellen.kosten_text("gruendlich") == "geschätzt 2 bis 5 Euro"
    assert quellen.STUFEN["gruendlich"]["sucher"] > quellen.STUFEN["schnell"]["sucher"]


def test_uebersicht_und_liste():
    stand = quellen.uebersicht()
    assert stand["quellenarten"]["presse"] == {"ampel": "gruen", "name": "Presse und Lokalnachrichten"}
    assert stand["stufen"]["schnell"]["kosten"].startswith("geschätzt") and set(quellen.IMMER) <= set(stand["felder"])
    assert "- stellenanzeigen: Stellenanzeigen (nur einzeln nachsehen)" in quellen.als_liste()
    assert not any(quellen.gesperrt(was) for _, _, was in quellen.QUELLENARTEN.values())
