import asyncio

from server.erweiterung import ablage, leitung
from server.kern import protokoll


def chrome(konto, antwort="", stumm=False, seite=None):
    """Ein nachgestellter Chrome: bestätigt jeden Auftrag (oder schweigt) und merkt sich, was er öffnen oder lesen sollte."""
    geoeffnet, nummer = [], __import__("uuid").uuid4()

    async def sende(auftrag):
        geoeffnet.append((auftrag["art"], auftrag["adresse"]))
        if not stumm:
            asyncio.get_running_loop().call_soon(leitung.bestaetige, auftrag["nr"], antwort, seite if auftrag["art"] == "lies" else None)

    leitung.melde_an(konto["id"], nummer, sende)
    return geoeffnet, nummer


async def test_oeffnen_wenn_chrome_verbunden_ist(personen):
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    assert not leitung.verbunden(chef)
    geoeffnet, nummer = chrome(chef)
    try:
        assert leitung.verbunden(chef) and not leitung.verbunden(kollege)
        assert await leitung.oeffne(chef, "https://porsche.com/") == "geoeffnet" and geoeffnet == [("oeffne", "https://porsche.com/")]
        assert await leitung.oeffne(kollege, "https://porsche.com/") == "wartet" and len(geoeffnet) == 1        # der Chrome des Chefs gehört nur ihm
        eintrag = (await asyncio.to_thread(protokoll.lies, chef))[0]
        assert (eintrag["modul"], eintrag["aktion"]) == ("erweiterung", "oeffne") and ablage.wartende(chef) == []
    finally:
        leitung.melde_ab(chef["id"], nummer)
    assert not leitung.verbunden(chef) and leitung._verbunden == {}


async def test_ist_chrome_zu_wartet_der_auftrag_und_laeuft_spaeter(personen):
    chef = personen["nord_inhaber"]
    assert await leitung.oeffne(chef, "https://porsche.com/") == "wartet" and await leitung.oeffne(chef, "https://airbnb.de/") == "wartet"
    geoeffnet, nummer = chrome(chef)
    try:
        assert await leitung.hole_nach(chef) == 2 and [a for _, a in geoeffnet] == ["https://porsche.com/", "https://airbnb.de/"]
        assert ablage.wartende(chef) == [] and await leitung.hole_nach(chef) == 0
    finally:
        leitung.melde_ab(chef["id"], nummer)


async def test_fehler_und_schweigen_der_erweiterung(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    geoeffnet, nummer = chrome(chef, antwort="Tab ließ sich nicht öffnen")
    assert await leitung.oeffne(chef, "https://porsche.com/") == "fehler"
    leitung.melde_ab(chef["id"], nummer)
    monkeypatch.setattr(leitung, "FRIST_SEKUNDEN", 0.05)
    _, stumm = chrome(chef, stumm=True)
    try:
        assert await leitung.oeffne(chef, "https://porsche.com/") == "fehler" and leitung._offen == {}
        leitung.bestaetige("gibt-es-nicht")                                     # eine späte oder fremde Bestätigung stört nicht
    finally:
        leitung.melde_ab(chef["id"], stumm)
