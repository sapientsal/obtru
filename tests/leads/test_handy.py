import asyncio

import pytest

from server.anbieter.form import AnbieterFehler
from server.kern import protokoll
from server.leads import anrufe, funde, handy
from tests.leads.test_anrufe import lage  # noqa: F401


@pytest.fixture
def anbieter(monkeypatch):
    """Ein Anbieter, der beim zweiten Nachsehen antwortet. antworten: die Nummern oder ein Fehler."""
    stand = {"antwort": ["+49 171 2345678"], "gefragt": [], "nachgesehen": 0}

    async def starte(vorname, nachname, domain, firma):
        stand["gefragt"].append((vorname, nachname, domain, firma))
        if isinstance(stand["antwort"], Exception):
            raise stand["antwort"]
        return "abc-1"

    async def ergebnis(kennung):
        stand["nachgesehen"] += 1
        return stand["antwort"] if stand["nachgesehen"] % 2 == 0 else None

    monkeypatch.setattr(handy.anbieter.fullenrich, "starte", starte)
    monkeypatch.setattr(handy.anbieter.fullenrich, "ergebnis", ergebnis)
    monkeypatch.setattr(handy, "WARTEN_SEKUNDEN", 0.01)
    return stand


def schalte_ein(monkeypatch):
    monkeypatch.setenv("OBTRU_HANDYNUMMERN", "ja")
    monkeypatch.setenv("FULLENRICH_API_KEY", "geheim")


def test_namen_und_schalter(monkeypatch):
    assert handy.namensteile("Dr.-Ing. Maria Muster-Schmidt") == ("Maria", "Muster-Schmidt") and handy.namensteile("Prof. Dr. Karl von Stein") == ("Karl", "von Stein")
    assert handy.namensteile("Muster") == ("", "") and not handy.freigegeben()
    monkeypatch.setenv("OBTRU_HANDYNUMMERN", "ja")
    assert not handy.freigegeben()                      # ohne Schlüssel des Anbieters bleibt es aus
    monkeypatch.setenv("FULLENRICH_API_KEY", "geheim")
    assert handy.freigegeben() and handy.stand() == {"an": True, "kosten": handy.KOSTEN_TEXT, "anbieter": "FullEnrich"}


async def test_aus_bis_freigeschaltet_dann_nur_fuer_gepruefte_personen(lage, anbieter, monkeypatch):  # noqa: F811
    personen, _, n = lage
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    person = funde.hole(chef, n["erste"])["kontakte"][0]
    with pytest.raises(handy.NichtMoeglich, match="noch nicht freigeschaltet"):
        handy.pruefe(chef, person["id"])
    schalte_ein(monkeypatch)
    with pytest.raises(handy.NichtMoeglich, match="nicht \\(mehr\\)"):
        handy.pruefe(kollege, person["id"])
    handy.starte(chef, person["id"])
    assert funde.hole(chef, n["erste"])["kontakte"][0]["handy_stand"] == "laeuft"
    with pytest.raises(handy.NichtMoeglich, match="schon nachgefragt"):
        handy.pruefe(chef, person["id"])
    for _ in range(200):
        if funde.hole(chef, n["erste"])["kontakte"][0]["handy_stand"] != "laeuft":
            break
        await asyncio.sleep(0.02)
    jetzt = funde.hole(chef, n["erste"])["kontakte"][0]
    assert (jetzt["handy"], jetzt["handy_stand"]) == ("+49 171 2345678", "gefunden") and jetzt["handy_am"]
    assert anbieter["gefragt"] == [("Maria", "Muster", "erste.de", "Erste GmbH")]
    eintrag = protokoll.lies(chef)[0]
    assert eintrag["aktion"] == "handynummer_angefragt" and eintrag["kosten_mikro"] == handy.KOSTEN_MIKRO
    assert handy.zahlen(kollege) == {"gefragt": 1, "gefunden": 1} and handy.zahlen(personen["sued_inhaber"]) == {"gefragt": 0, "gefunden": 0}
    # die bezahlte Nummer bleibt, wenn die Kontaktdaten neu gesucht werden
    funde.speichere_kontakt(chef, n["erste"], {"zentrale": "", "zentrale_geprueft": False, "gespraechseinstieg": "", "personen": [
        {**{k: jetzt[k] for k in ("name", "rolle", "abteilung", "telefon", "telefon_geprueft", "email", "email_stufe", "name_geprueft", "quelle_url", "zitat")}}]})
    assert funde.hole(chef, n["erste"])["kontakte"][0]["handy"] == "+49 171 2345678"


async def test_nichts_gefunden_fehler_ungeprueft_und_sperrliste(lage, anbieter, monkeypatch):  # noqa: F811
    personen, _, n = lage
    chef = personen["nord_inhaber"]
    schalte_ein(monkeypatch)
    fund = funde.hole(chef, n["erste"])
    person = fund["kontakte"][0]
    anbieter["antwort"] = []
    assert await handy.suche(chef, fund, person) == "nichts" and protokoll.lies(chef)[0]["kosten_mikro"] == 0
    anbieter["antwort"] = AnbieterFehler("weg")
    assert await handy.suche(chef, fund, person) == "fehler" and handy.zahlen(chef) == {"gefragt": 2, "gefunden": 0}
    handy._setze(chef, person["id"], "laeuft")
    assert handy.halte_an() == 1 and funde.hole(chef, n["erste"])["kontakte"][0]["handy_stand"] == "fehler"
    funde.speichere_kontakt(chef, n["zweite"], {"zentrale": "", "zentrale_geprueft": False, "gespraechseinstieg": "", "personen": [
        {**{k: person[k] for k in ("rolle", "abteilung", "telefon", "telefon_geprueft", "email", "email_stufe", "quelle_url", "zitat")}, "name": "Karl Unlesbar", "name_geprueft": False}]})
    with pytest.raises(handy.NichtMoeglich, match="nicht auf der Website"):
        handy.pruefe(chef, funde.hole(chef, n["zweite"])["kontakte"][0]["id"])
    anrufe.halte_fest(chef, n["erste"], "nicht_mehr_anrufen")
    with pytest.raises(handy.NichtMoeglich, match="Sperrliste"):
        handy.pruefe(chef, person["id"])
