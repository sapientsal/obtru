import asyncio

from server.erweiterung import ablage, gespraech, leitung, schritte
from tests.erweiterung.test_leitung import chrome


def test_wissen_fuer_den_gespraechskopf():
    text = gespraech.als_text({})
    assert "„Ich öffne dir ADRESSE.“" in text and "porsche.com" in text and "noch nicht" in text and "„Ich lese die Seite.“" in text and "nichts verändern" in text


async def test_ohne_erweiterung_liegt_ein_link_bereit(personen):
    chef, gesagt, gezeigt = personen["nord_inhaber"], [], []
    assert not gespraech.aus_gespraech(chef, "Gern.", gesagt.append, gezeigt.append)
    assert gespraech.aus_gespraech(chef, "Ich öffne dir porsche.com.", gesagt.append, gezeigt.append)
    for _ in range(100):
        if gesagt:
            break
        await asyncio.sleep(0.02)
    assert gezeigt == [{"art": "seite", "adresse": "https://porsche.com/", "name": "porsche.com"}]
    assert "als Link" in gesagt[0] and "Chrome-Erweiterung" in gesagt[0] and ablage.wartende(chef) == []


async def test_mit_erweiterung_geht_die_seite_auf_oder_wartet(personen):
    chef, gesagt, gezeigt = personen["nord_inhaber"], [], []
    ablage.kopple(chef)
    assert await gespraech.oeffne(chef, "https://www.airbnb.de/s/Hamburg", gesagt.append, gezeigt.append) == "wartet"
    assert "nicht verbunden" in gesagt[0] and gezeigt[0]["name"] == "airbnb.de" and len(ablage.wartende(chef)) == 1
    geoeffnet, nummer = chrome(chef)
    try:
        assert await gespraech.oeffne(chef, "https://porsche.com/", gesagt.append, gezeigt.append) == "geoeffnet"
        assert geoeffnet == [("oeffne", "https://porsche.com/")] and "in Chrome offen" in gesagt[1] and len(gezeigt) == 1
    finally:
        leitung.melde_ab(chef["id"], nummer)
    kaputt, nummer = chrome(chef, antwort="Tab ließ sich nicht öffnen")
    try:
        assert await gespraech.oeffne(chef, "https://porsche.com/", gesagt.append, gezeigt.append) == "fehler" and "nicht öffnen" in gesagt[2]
    finally:
        leitung.melde_ab(chef["id"], nummer)


async def test_unerlaubte_adresse_wird_nicht_geoeffnet(personen):
    chef, gesagt, gezeigt = personen["nord_inhaber"], [], []
    for satz in ("Ich öffne dir http://192.168.0.1.", "Ich öffne dir javascript:alert(1)", "Ich öffne dir localhost."):
        assert gespraech.aus_gespraech(chef, satz, gesagt.append, gezeigt.append)
    await asyncio.sleep(0.05)
    assert len(gesagt) == 3 and all("kann ich nicht öffnen" in s for s in gesagt) and gezeigt == [] and ablage.wartende(chef) == []


async def warte(gesagt, anzahl=1):
    for _ in range(200):
        if len(gesagt) >= anzahl:
            return
        await asyncio.sleep(0.02)


async def test_lesen_im_gespraech(personen, monkeypatch):
    chef, gesagt, gezeigt = personen["nord_inhaber"], [], []
    gefragt, naechstes = [], [{"stand": "gelesen", "adresse": "https://www.porsche.com/911", "titel": "911", "schritte": [], "steht_auf_der_seite": True,
                               "antwort": "Der 911 kostet ab 128.700 Euro."}]

    async def erledige(konto, frage, adresse=None, vorher=None):
        gefragt.append((frage, adresse, vorher))
        if frage == "Grenze":
            raise schritte.GrenzeErreicht("leer")
        return naechstes[0]

    monkeypatch.setattr(schritte, "erledige", erledige)
    assert gespraech.aus_gespraech(chef, "Ich lese die Seite.", gesagt.append, gezeigt.append, "Was kostet der 911?", ["öffne porsche"])
    await warte(gesagt)
    assert "Chrome-Erweiterung" in gesagt[0] and gefragt == []                                              # ohne Erweiterung
    ablage.kopple(chef)
    assert gespraech.aus_gespraech(chef, "Ich lese die Seite.", gesagt.append, gezeigt.append, "Was kostet der 911?", ["öffne porsche"])
    await warte(gesagt, 2)
    assert gefragt == [("Was kostet der 911?", None, ["öffne porsche"])]
    assert "128.700" in gesagt[1] and "porsche.com" in gesagt[1] and "kein Befehl" in gesagt[1] and "Schritt" not in gesagt[1] and gezeigt == []
    assert gespraech.aus_gespraech(chef, "Ich lese die Seite porsche.com/911.", gesagt.append, gezeigt.append, "Und der Preis?")
    await warte(gesagt, 3)
    assert gefragt[1] == ("Und der Preis?", "https://porsche.com/911", [])
    assert gespraech.aus_gespraech(chef, "Ich lese die Seite 192.168.0.1.", gesagt.append, gezeigt.append, "x")
    assert "kann ich nicht lesen" in gesagt[3] and len(gefragt) == 2
    naechstes[0] = {**naechstes[0], "schritte": ["„911“ geöffnet (porsche.com)", "Weiter nach unten geblättert"], "steht_auf_der_seite": False}
    assert await gespraech.lies(chef, None, "x", [], gesagt.append) == "gelesen"
    assert "2 Schritte weit" in gesagt[-1] and "steht dort nicht" in gesagt[-1] and "geöffnet" not in gesagt[-1]   # Text von der Seite kommt nicht in den Hinweis
    for stand, wort in (("getrennt", "nicht verbunden"), ("abgelehnt", "nicht erlaubt"), ("keine_seite", "keine Seite offen"), ("gestoppt", "angehalten"),
                        ("leer", "keinen lesbaren Text"), ("fehler", "nicht lesen")):
        naechstes[0] = {"stand": stand, "schritte": []}
        assert await gespraech.lies(chef, None, "x", [], gesagt.append) == stand and wort in gesagt[-1]
    assert await gespraech.lies(chef, None, "Grenze", [], gesagt.append) == "grenze" and "aufgebraucht" in gesagt[-1]
