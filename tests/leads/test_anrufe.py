from datetime import date, datetime, timedelta

import pytest

from server.kern.datenbank import system_verbindung
from server.leads import ablage, anrufe, funde
from tests.leads.test_ablage import AUFTRAG, PLAN
from tests.leads.test_funde import fund

MO = date(2026, 11, 30)            # ein Montag


@pytest.fixture
def lage(personen):
    chef = personen["nord_inhaber"]
    auftrag = ablage.lege_an(chef, "x", AUFTRAG, PLAN, [])["id"]
    for name in ("Erste GmbH", "Zweite GmbH", "Dritte GmbH"):
        funde.speichere(chef, auftrag, fund(name=name, website=f"{name.split()[0].lower()}.de"))
    nummern = {f["name"].split()[0].lower(): f["id"] for f in funde.liste(chef)}
    funde.speichere_kontakt(chef, nummern["erste"], {"zentrale": "0551 3010", "zentrale_geprueft": True, "gespraechseinstieg": "Guten Tag.", "personen": [
        {"name": "Maria Muster", "rolle": "Leitung", "abteilung": "", "telefon": "0551 3010-25", "telefon_geprueft": True, "email": "", "email_stufe": "",
         "name_geprueft": True, "quelle_url": "", "zitat": ""}]})
    return personen, auftrag, nummern


def test_werktage_und_beste_nummer(lage):
    personen, _, nummern = lage
    assert anrufe.plus_werktage(date(2026, 12, 4), 1) == date(2026, 12, 7) and anrufe.plus_werktage(MO, 2) == date(2026, 12, 2)
    assert anrufe.beste_nummer(funde.hole(personen["nord_inhaber"], nummern["erste"])) == ("0551 3010-25", "Maria Muster")
    assert anrufe.beste_nummer({"kontakte": [], "zentrale": "0551 3010"}) == ("0551 3010", "Zentrale") and anrufe.beste_nummer({}) == ("", "")


def test_liste_ergebnis_und_wiedervorlage(lage):
    personen, _, n = lage
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    assert not anrufe.setze_auf_liste(kollege, n["erste"]) and anrufe.halte_fest(kollege, n["erste"], "besetzt") is None
    for name in n:
        assert anrufe.setze_auf_liste(chef, n[name])
    assert [len(t) for t in anrufe.liste(chef, MO).values()] == [3, 0, 0] and anrufe.liste(kollege, MO)["heute"] == []
    assert anrufe.halte_fest(chef, n["erste"], "mailbox", "Mailbox  besprochen", heute=MO)["wiedervorlage"] == date(2026, 12, 1)
    assert anrufe.halte_fest(chef, n["zweite"], "rueckruf", "Freitag um zehn", date(2026, 12, 4), MO)["wiedervorlage"] == date(2026, 12, 4)
    assert anrufe.halte_fest(chef, n["dritte"], "termin", "Termin am 8.12.", heute=MO) == {"ergebnis": "termin", "wiedervorlage": None, "anruf_stand": "termin", "ruht": False}
    with pytest.raises(ValueError):
        anrufe.halte_fest(chef, n["erste"], "gewonnen")
    stand = anrufe.liste(chef, date(2026, 12, 1))
    assert [e["name"] for e in stand["heute"]] == ["Erste GmbH"] and [e["name"] for e in stand["spaeter"]] == ["Zweite GmbH"]
    assert [(e["name"], e["anruf_stand"]) for e in stand["erledigt"]] == [("Dritte GmbH", "termin")]
    erste = stand["heute"][0]
    assert (erste["nummer"], erste["wen"], erste["versuche"], erste["letzter"]["notiz"]) == ("0551 3010-25", "Maria Muster", 1, "Mailbox besprochen")
    assert not erste["kontakt_alt"] and anrufe.liste(chef, MO + timedelta(days=120))["heute"][0]["kontakt_alt"]
    assert anrufe.setze_auf_liste(chef, n["erste"], False) and anrufe.liste(chef, MO)["heute"] == []


def test_sechs_versuche_in_vierzehn_tagen_dann_ruhe(lage):
    personen, _, n = lage
    chef = personen["nord_inhaber"]
    for _ in range(5):
        assert not anrufe.halte_fest(chef, n["erste"], "nicht_erreicht", heute=MO)["ruht"]
    sechster = anrufe.halte_fest(chef, n["erste"], "besetzt", heute=MO)
    heute_in_berlin = datetime.now(anrufe.ORT).date()            # wie das Programm: deutsche Zeit, nicht die Zeit des Rechners
    assert sechster["ruht"] and sechster["wiedervorlage"] == heute_in_berlin + timedelta(days=15)
    assert [e["name"] for e in anrufe.liste(chef)["spaeter"]] == ["Erste GmbH"] and anrufe.liste(chef)["heute"] == []


def test_sperrliste_gilt_fuer_die_ganze_firma_und_nur_fuer_sie(lage):
    personen, auftrag, n = lage
    chef, kollege, fremd = personen["nord_inhaber"], personen["nord_mitarbeiter"], personen["sued_inhaber"]
    ergebnis = anrufe.halte_fest(chef, n["erste"], "nicht_mehr_anrufen", "Bitte keine Anrufe mehr", heute=MO)
    assert ergebnis["anruf_stand"] == "gesperrt" and [s["name"] for s in anrufe.gesperrte(kollege)] == ["Erste GmbH"] and anrufe.gesperrte(fremd) == []
    assert anrufe.gesperrte(chef)[0]["telefon"] == "0551301025" and anrufe.ist_gesperrt(kollege, "anders.de", "+49 551 3010-25")
    with pytest.raises(anrufe.Gesperrt):
        anrufe.setze_auf_liste(chef, n["erste"])
    eigener = ablage.lege_an(kollege, "y", AUFTRAG, PLAN, [])["id"]
    assert not funde.speichere(kollege, eigener, fund(name="Erste GmbH", website="erste.de")) and funde.liste(kollege) == []     # der Kollege findet sie nicht mehr
    fremder = ablage.lege_an(fremd, "z", AUFTRAG, PLAN, [])["id"]
    assert funde.speichere(fremd, fremder, fund(name="Erste GmbH", website="erste.de"))                                            # eine andere Firma schon
    assert anrufe.entsperre(fremd, anrufe.gesperrte(chef)[0]["id"]) is False and anrufe.entsperre(kollege, anrufe.gesperrte(chef)[0]["id"])


def test_loeschfristen(lage):
    personen, _, n = lage
    chef = personen["nord_inhaber"]
    anrufe.halte_fest(chef, n["erste"], "mailbox", heute=MO)                    # hatte Kontakt: bleibt
    anrufe.halte_fest(chef, n["zweite"], "kein_interesse", heute=MO)            # Schluss: geht 90 Tage nach dem letzten Anruf
    spaeter = date.today() + timedelta(days=40)
    assert funde.raeume_auf(spaeter) == 1 and {f["name"] for f in funde.liste(chef)} == {"Erste GmbH", "Zweite GmbH"}      # die Dritte hatte keinen Anruf
    assert funde.raeume_auf(date.today() + timedelta(days=100)) == 1 and [f["name"] for f in funde.liste(chef)] == ["Erste GmbH"]
    with system_verbindung() as verbindung:
        assert verbindung.execute("SELECT count(*) AS zahl FROM lead_anrufe").fetchone()["zahl"] == 1
