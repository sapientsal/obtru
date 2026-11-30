import asyncio

from server.erweiterung import ablage, gespraech, leitung
from tests.erweiterung.test_leitung import chrome


def test_wissen_fuer_den_gespraechskopf():
    text = gespraech.als_text({})
    assert "„Ich öffne dir ADRESSE.“" in text and "porsche.com" in text and "noch nicht" in text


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
