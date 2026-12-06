from datetime import date

from server.hinweise import ablage, briefing


def test_hinweise_im_briefing(personen):
    chef = personen["nord_inhaber"]
    assert briefing.briefing(chef) is None
    ablage.ersetze(chef, date(2026, 11, 29), [{"art": "wartet", "titel": "Zusage wartet", "text": "Du wolltest bei WOBCOM nachfassen."}])
    teil = briefing.briefing(chef)
    assert teil.zeilen == ["Mir ist aufgefallen: Du wolltest bei WOBCOM nachfassen."]
    assert teil.daten["aufgefallen"][0]["titel"] == "Zusage wartet"
