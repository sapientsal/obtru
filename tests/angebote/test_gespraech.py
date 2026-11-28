import asyncio

from server.angebote import abholen, ablage, entwerfen, gespraech, haendler
from tests.angebote.listen import posten


def test_ohne_listen_und_haendler_kein_wissen(personen):
    assert gespraech.als_text(personen["nord_inhaber"]) == ""


def test_wissen_mit_stand_und_auftraegen(personen):
    chef = personen["nord_inhaber"]
    ablage.ersetze_haendler(chef, [
        {"schluessel": "h/1", "name": "Opel Zentrum", "marken": ["Opel"], "max_km": None, "max_jahre": None, "emails": ["o@z.test"], "felder": {}},
        {"schluessel": "h/2", "name": "Ohne Mail", "marken": ["Kia"], "max_km": None, "max_jahre": None, "emails": [], "felder": {}}])
    abholen.nimm_auf(chef, "2trde_KW46_Corsa.xlsx", posten(), "hochgeladen")
    text = gespraech.als_text(chef)
    assert "KW 46: 2trde_KW46_Corsa.xlsx, 76 Stück (Opel), passt zu 1 Händlern" in text
    assert "Händler: 2, davon 1 ohne E-Mail-Adresse" in text
    assert "„Ich hole die Listen und bereite die Mails vor.“" in text and "Senden kannst du nicht selbst" in text
    assert "- Opel Zentrum: Opel" in text and "- Ohne Mail: Kia, ohne E-Mail" in text            # die Händler beim Namen


def test_auftraege_aus_dem_gespraech(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    getan, gesprochen, geoeffnet = [], [], []

    async def hole_ab(konto, sichtbar=False):
        getan.append("holen")
        return {"status": "abgerufen", "neu": 2, "mails": 2}

    async def erstelle(konto, neu_schreiben=False, wuensche_jetzt=None):
        getan.append(("schreiben", neu_schreiben, tuple(wuensche_jetzt or ())))
        return {"status": "geschrieben", "entwuerfe": 5}

    async def lies(konto):
        getan.append("haendler")
        return {"status": "gelesen", "haendler": 9}

    monkeypatch.setattr(abholen, "hole_ab", hole_ab)
    monkeypatch.setattr(entwerfen, "erstelle", erstelle)
    monkeypatch.setattr(haendler, "lies", lies)

    async def ablauf():
        sprich, oeffne = gesprochen.append, geoeffnet.append
        gesagt = ["Schreib die Mails an Händler bitte kürzer", "Hol mir die aktuellen Listen"]
        assert gespraech.aus_gespraech(chef, "Ich hole die Listen und bereite die Mails vor. Einen Moment.", gesagt, sprich, oeffne)
        assert gespraech.aus_gespraech(chef, "Ich lese die Händler neu.", gesagt, sprich, oeffne)
        assert gespraech.aus_gespraech(chef, "Ich schreibe die Mails neu.", gesagt, sprich, oeffne)
        assert gespraech.aus_gespraech(chef, "Ich öffne dir die Mails. Tipp dort auf …", gesagt, sprich, oeffne)
        assert not gespraech.aus_gespraech(chef, "Gern, ich hole dir gleich einen Kaffee.", gesagt, sprich, oeffne)
        await asyncio.sleep(0.2)

    asyncio.run(ablauf())
    assert getan[0] == "holen" and getan[1] == ("schreiben", False, ("Schreib die Mails an Händler bitte kürzer", "Hol mir die aktuellen Listen"))
    assert "haendler" in getan and any(g[:2] == ("schreiben", True) for g in getan if isinstance(g, tuple))
    assert geoeffnet == [{"art": "oeffne", "ziel": "angebote"}]
    assert any("2 neue Listen geholt" in s for s in gesprochen) and any("5 Mails neu geschrieben" in s for s in gesprochen)


def test_ohne_gmail_sagt_obtru_warum(personen, monkeypatch):
    async def hole_ab(konto, sichtbar=False):
        return {"status": "kein_gmail"}

    monkeypatch.setattr(abholen, "hole_ab", hole_ab)
    gesprochen = []

    async def ablauf():
        gespraech.aus_gespraech(personen["nord_inhaber"], "Ich hole die Listen.", [], gesprochen.append, lambda meldung: None)
        await asyncio.sleep(0.1)

    asyncio.run(ablauf())
    assert "Gmail ist nicht verbunden" in gesprochen[0]
