from server.mitteilungen import ablage
from tests.mitteilungen.conftest import abo


def test_abos_einstellungen_und_nur_eigene(personen):
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    eins = abo(1)
    ablage.speichere_abo(chef, eins["endpunkt"], eins["p256dh"], eins["auth"], "iPhone")
    ablage.speichere_abo(chef, eins["endpunkt"], eins["p256dh"], eins["auth"], "iPhone neu")      # dasselbe Gerät noch einmal
    assert [a["geraet"] for a in ablage.abos(chef)] == ["iPhone neu"] and ablage.abos(kollege) == []
    assert not ablage.loesche_abo(kollege, eins["endpunkt"]) and ablage.loesche_abo(chef, eins["endpunkt"])
    assert ablage.einstellungen(chef) == {"aus": [], "ruhe_ab": 21, "ruhe_bis": 7}
    assert ablage.setze_einstellungen(chef, ["fehler", "unsinn", "fehler"], 22, 6) == {"aus": ["fehler"], "ruhe_ab": 22, "ruhe_bis": 6}
    assert ablage.einstellungen(chef)["aus"] == ["fehler"] and ablage.einstellungen(kollege)["aus"] == []


def test_dasselbe_ereignis_nur_einmal(personen):
    chef = personen["nord_inhaber"]
    assert ablage.halte_fest(chef, "briefing", "Dein Briefing", "x", "heute", "briefing:2026-11-30", "gesendet")
    assert not ablage.halte_fest(chef, "briefing", "Dein Briefing", "x", "heute", "briefing:2026-11-30", "gesendet")
    assert ablage.gesendet_seit(chef, 60) == 1
    assert [m["titel"] for m in ablage.letzte(chef)] == ["Dein Briefing"]
