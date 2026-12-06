from server.anbieter.saetze import in_saetze, schneide


async def strom(*stuecke):
    for stueck in stuecke:
        yield stueck


async def saetze(*stuecke):
    return [satz async for satz in in_saetze(strom(*stuecke))]


def test_noch_kein_satzende():
    assert schneide("Das ist noch", erstes=True) == (None, "Das ist noch")


def test_schneidet_am_satzende():
    assert schneide("Drei Dinge. Erstens", erstes=False) == ("Drei Dinge.", "Erstens")


def test_erstes_stueck_darf_am_komma_enden_spaetere_nicht():
    text = "Partner A hat seit sechs Tagen nicht geantwortet, und drei"
    assert schneide(text, erstes=True)[0] == "Partner A hat seit sechs Tagen nicht geantwortet,"
    assert schneide(text, erstes=False)[0] is None
    assert schneide("Ja, klar und", erstes=True)[0] is None


def test_zahlen_und_uhrzeiten_bleiben_ganz():
    assert schneide("Um 14.30 Uhr oder 4.750 Euro", erstes=False)[0] is None


async def test_stuecke_werden_zu_saetzen():
    assert await saetze("Gu", "ten Mor", "gen. Dein Ter", "min ist um 14 Uhr") == [
        "Guten Morgen.", "Dein Termin ist um 14 Uhr"]


async def test_leere_antwort():
    assert await saetze(" ", "") == []
