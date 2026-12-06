import pytest

from server.anbieter.form import AnbieterFehler
from server.kern import protokoll
from server.leads import anrufe, telefon
from tests.leads.test_anrufe import lage  # noqa: F401


@pytest.fixture
def tresor(monkeypatch):
    from server.kern import tresor as t

    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", t.neuer_schluessel())


async def test_verbinden_anrufen_und_grenzen(lage, tresor, monkeypatch):  # noqa: F811
    personen, _, n = lage
    chef, kollege, gewaehlt, fehler = personen["nord_inhaber"], personen["nord_mitarbeiter"], [], []

    async def rufe_an(schluessel_id, geheimnis, agent_id, nummer):
        if fehler:
            raise AnbieterFehler(fehler.pop())
        gewaehlt.append((schluessel_id, geheimnis, agent_id, nummer))

    monkeypatch.setattr(telefon.anbieter.cloudtalk, "rufe_an", rufe_an)
    assert telefon.stand(chef) == {"verbunden": False, "name": "CloudTalk", "agent": ""}
    with pytest.raises(telefon.NichtMoeglich, match="keine Telefonanlage"):
        await telefon.rufe_an(chef, n["erste"])
    with pytest.raises(telefon.NichtMoeglich, match="Zahl"):
        telefon.verbinde(chef, "kennung", "geheim", "Maria")
    assert telefon.verbinde(chef, " kennung ", "geheim", "4711") == {"verbunden": True, "name": "CloudTalk", "agent": "Agent 4711"}
    assert not telefon.stand(kollege)["verbunden"]
    assert (await telefon.rufe_an(chef, n["erste"]))["status"] == "klingelt" and gewaehlt == [("kennung", "geheim", "4711", "0551 3010-25")]
    await telefon.rufe_an(chef, n["erste"], "0551 3010")
    assert gewaehlt[-1][3] == "0551 3010" and protokoll.lies(chef)[0]["aktion"] == "anruf_aufgebaut"
    for nummer, grund in (("0900 123456", "diese Nummer nicht"), ("", "")):
        if grund:
            with pytest.raises(telefon.NichtMoeglich, match=grund):
                await telefon.rufe_an(chef, n["erste"], nummer)
    with pytest.raises(telefon.NichtMoeglich, match="diese Nummer nicht"):
        await telefon.rufe_an(chef, n["zweite"])                      # ohne Kontakt gibt es keine Nummer
    with pytest.raises(telefon.NichtMoeglich, match="nicht \\(mehr\\)"):
        await telefon.rufe_an(kollege, n["erste"])
    fehler.append("Du bist in CloudTalk gerade nicht online.")
    with pytest.raises(telefon.NichtMoeglich, match="nicht online"):
        await telefon.rufe_an(chef, n["erste"])
    anrufe.halte_fest(chef, n["erste"], "nicht_mehr_anrufen")
    with pytest.raises(telefon.NichtMoeglich, match="Sperrliste"):
        await telefon.rufe_an(chef, n["erste"])
    assert len(gewaehlt) == 2 and telefon.trenne(chef) and not telefon.trenne(chef) and not telefon.stand(chef)["verbunden"]
