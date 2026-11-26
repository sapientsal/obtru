from datetime import date

from server.kern import kostenbericht, protokoll


def antwort(wer, summe, dauer_ms, denken, sprechen, verworfen=0):
    protokoll.protokolliere(wer["firma_id"], "sprache", "antwort", wer["id"], dauer_ms=dauer_ms, kosten_mikro=summe,
                            einzelheiten={"kosten": {"denken": denken, "sprechen": sprechen, "verworfen": verworfen}})


def gespraech(wer, minuten, zuhoeren):
    protokoll.protokolliere(wer["firma_id"], "sprache", "gespraech", wer["id"], kosten_mikro=zuhoeren,
                            einzelheiten={"minuten": minuten, "kosten": {"zuhoeren": zuhoeren}})


def test_kosten_je_nutzer_mit_aufteilung_und_schnitt(personen):
    nord, sued = personen["nord_inhaber"], personen["sued_inhaber"]
    antwort(nord, 6000, 900, denken=100, sprechen=5900)
    antwort(nord, 8000, 1100, denken=200, sprechen=7000, verworfen=800)
    gespraech(nord, 2.0, 15600)
    antwort(sued, 1000, 700, denken=100, sprechen=900)
    protokoll.protokolliere(nord["firma_id"], "kern", "anmeldung", nord["id"])   # zählt nicht mit
    ergebnis = kostenbericht.bericht()
    erster, zweiter = ergebnis["nutzer"]
    assert (erster["firma"], erster["nutzer"], erster["antworten"], erster["minuten"]) == ("Firma nord", "inhaber nord", 2, 2.0)
    assert erster["summe"] == 29600
    assert erster["teile"] == {"denken": 300, "sprechen": 12900, "zuhoeren": 15600, "verworfen": 800}
    assert erster["je_minute"] == 14800 and erster["je_antwort"] == 14800
    assert erster["antwortzeit_ms"] == 1000
    assert zweiter["je_minute"] is None           # noch keine Sprechzeit gebucht
    assert ergebnis["gesamt"]["summe"] == 30600 and ergebnis["gesamt"]["antworten"] == 3
    assert ergebnis["monat"] == date.today().replace(day=1)
    assert any(p["modell"] == "claude-haiku-5-5" for p in ergebnis["preise"])


def test_ohne_gespraeche_ist_der_bericht_leer(personen):
    ergebnis = kostenbericht.bericht()
    assert ergebnis["nutzer"] == [] and ergebnis["gesamt"]["je_minute"] is None
