from server.kern import kosten

DENKEN = {"modell": "claude-haiku-5-5", "eingabe": 1000, "ausgabe": 40, "cache_gelesen": 2000}
SPRECHEN = {"modell": "eleven_flash_v2_5", "zeichen": 150}


def test_preisliste_ist_vollstaendig_und_lesbar():
    liste = kosten.preisliste()
    assert {(p["art"], p["modell"]) for p in liste} >= {
        ("denken", "claude-haiku-5-5"), ("denken", "gpt-6-luna"),
        ("sprechen", "eleven_flash_v2_5"), ("zuhoeren", "flux-general-multi")}
    assert all("geprueft" in p for p in liste)


def test_kosten_des_textmodells():
    # 1000 x 0,10 + 40 x 0,50 + 2000 x 0,01 = 140 Millionstel Dollar
    assert kosten.kosten_denken(DENKEN) == 140


def test_kosten_der_stimme_und_des_zuhoerens():
    assert kosten.kosten_sprechen(SPRECHEN) == 6000          # 150 Zeichen zu 0,04 $ je 1000
    assert round(kosten.kosten_zuhoeren("flux-general-multi", 10)) == 78000   # 10 Minuten zu 0,0078 $


def test_antwort_mit_verworfener_vorbereitung():
    ergebnis = kosten.berechne({"denken": DENKEN, "sprechen": SPRECHEN},
                               [{"denken": DENKEN, "sprechen": {}}])
    assert ergebnis == {"denken": 140, "sprechen": 6000, "verworfen": 140, "summe": 6280, "ohne_preis": []}


def test_modell_ohne_preis_wird_gemeldet_statt_verschwiegen():
    ergebnis = kosten.berechne({"denken": {"modell": "neues-modell", "eingabe": 5}, "sprechen": {}})
    assert ergebnis["summe"] == 0 and ergebnis["ohne_preis"] == ["neues-modell"]
    assert kosten.kosten_zuhoeren("unbekannt", 1) is None
