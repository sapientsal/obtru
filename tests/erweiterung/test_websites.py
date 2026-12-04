import pytest

from server.erweiterung import websites


def test_allein_nur_fuer_die_eigene_person(personen):
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    assert websites.modus(chef, "airbnb.de") == "fragen" and websites.allein(chef) == []
    websites.setze(chef, "airbnb.de", "allein")
    websites.setze(chef, "airbnb.de", "allein")
    assert websites.modus(chef, "airbnb.de") == "allein" and websites.allein(chef) == ["airbnb.de"]
    assert websites.modus(kollege, "airbnb.de") == "fragen" and websites.allein(personen["sued_inhaber"]) == []
    websites.setze(chef, "airbnb.de", "fragen")
    assert websites.allein(chef) == []
    for bereich, modus in (("airbnb.de", "immer"), ("x", "allein")):
        with pytest.raises(ValueError):
            websites.setze(chef, bereich, modus)
