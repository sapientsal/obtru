from datetime import date, timedelta

from server.briefing import ablage

TAG = date(2026, 11, 29)


def test_speichern_ersetzen_gehoert_und_nur_eigene(personen):
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    assert ablage.vom_tag(chef, TAG) is None and not ablage.merke_gehoert(chef, TAG)
    ablage.speichere(chef, TAG, "Guten Morgen.", [{"bereich": "Aufgaben", "text": "x"}], "vorlage")
    assert ablage.merke_gehoert(chef, TAG) and ablage.vom_tag(chef, TAG)["gehoert_am"]
    neu = ablage.speichere(chef, TAG, "Neu.", [], "ki")
    assert (neu["text"], neu["quelle"], neu["gehoert_am"]) == ("Neu.", "ki", None)          # ein neues Briefing ist wieder ungehört
    assert ablage.vom_tag(kollege, TAG) is None


def test_altes_wird_aufgeraeumt(personen):
    chef = personen["nord_inhaber"]
    ablage.speichere(chef, TAG - timedelta(days=40), "Alt.", [], "vorlage")
    ablage.speichere(chef, TAG, "Heute.", [], "vorlage")
    assert ablage.vom_tag(chef, TAG - timedelta(days=40)) is None
