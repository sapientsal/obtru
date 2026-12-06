from datetime import datetime

from server.termine import ablage
from tests.termine.conftest import wunsch


def test_anlegen_aendern_abschliessen_und_nur_eigene(personen):
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    v = ablage.lege_an(chef, wunsch(), "outlook", [{"titel": "Jour fixe"}])
    assert (v["status"], v["kalender"], v["teilnehmer"], v["ueberschneidungen"]) == ("wartet", "outlook", ["tim@unfold.test"], [{"titel": "Jour fixe"}])
    assert ablage.hole(kollege, v["id"]) is None and ablage.liste(kollege) == []
    neu = ablage.aendere(chef, v["id"], {"beginn": datetime(2026, 12, 4, 14, 0), "ende": datetime(2026, 12, 4, 15, 0), "status": "eingetragen"})
    assert neu["beginn"] == datetime(2026, 12, 4, 14, 0) and neu["status"] == "wartet"            # status lässt sich so nicht ändern
    ablage.schliesse_ab(chef, v["id"], "fehler", fehler="Microsoft 503")
    assert ablage.hole(chef, v["id"])["erledigt_am"] is None
    ablage.schliesse_ab(chef, v["id"], "eingetragen", fremd_id="ev1")
    fertig = ablage.hole(chef, v["id"])
    assert (fertig["status"], fertig["fremd_id"], fertig["fehler"]) == ("eingetragen", "ev1", "") and fertig["erledigt_am"]
    assert ablage.aendere(chef, v["id"], {"titel": "zu spät"}) is None
