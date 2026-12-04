from server.kern import protokoll, verbrauch
from server.sprache import festhalten

BERICHT = {"frage": "F", "antwort": "A", "fehler": "", "schritte": {"antwortzeit": 0.9}, "verworfen": [],
           "verbrauch": {"denken": {"modell": "claude-haiku-5-5", "eingabe": 1000, "ausgabe": 40},
                         "sprechen": {"modell": "eleven_flash_v2_5", "zeichen": 100}}}


def test_antwort_gespraech_und_urteil_landen_in_protokoll_und_verbrauch(personen):
    wer = personen["nord_inhaber"]
    festhalten.halte_fest(wer, BERICHT, {"voreilig": True, "testlauf": "x"})
    festhalten.halte_gespraech_fest(wer, 2.0, "flux-general-multi")
    festhalten.halte_urteil_fest(wer, {"modell": "claude-opus-5-5", "eingabe": 1000, "ausgabe": 100}, "lauf-1")
    urteil, gespraech, antwort = protokoll.lies(wer)[:3]
    assert (antwort["aktion"], antwort["kosten_mikro"], antwort["dauer_ms"]) == ("antwort", 4120, 900)
    assert antwort["einzelheiten"]["testlauf"] == "x"
    assert (gespraech["aktion"], gespraech["kosten_mikro"]) == ("gespraech", 15600)
    assert (urteil["aktion"], urteil["kosten_mikro"]) == ("schiedsrichter", 6000)
    stand = verbrauch.stand(wer["firma_id"])
    assert stand["ki_aufrufe"]["wert"] == 2 and stand["sprachminuten"]["wert"] == 2.0
    assert stand["kosten_cent"]["wert"] == round((4120 + 15600 + 6000) / 10000, 4)
