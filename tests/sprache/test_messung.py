from server.sprache.messung import Messung, auswertung


def test_schritte_ergeben_zusammen_die_antwortzeit():
    messung = Messung(sprechen_endet=10.0, ende_erkannt=10.3, erstes_wort=10.85, erster_ton=10.95)
    assert messung.schritte() == {"ende_erkennen": 0.3, "denken": 0.55, "stimme": 0.1, "antwortzeit": 0.95}


def test_fehlende_zeitpunkte_bleiben_leer():
    messung = Messung(sprechen_endet=10.0, ende_erkannt=10.3)
    assert messung.antwortzeit is None
    assert messung.schritte()["denken"] is None


def test_auswertung_zaehlt_wie_viele_im_ziel_liegen():
    messungen = [Messung(0, erster_ton=zeit) for zeit in (0.7, 0.9, 1.0, 1.4)] + [Messung(0)]
    assert auswertung(messungen) == {"anzahl": 5, "gemessen": 4, "mitte": 0.95, "langsamste": 1.4, "im_ziel": 2}


def test_auswertung_ohne_messwerte():
    assert auswertung([Messung(0)])["mitte"] is None
