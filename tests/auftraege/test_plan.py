import pytest

from server.auftraege import plan


async def nichts(konto):
    return None


def test_anmelden_ersetzen_und_grenzen():
    plan.leere()
    plan.registriere("aufgefallen", 6, nichts)
    plan.registriere("aufgefallen", 7, nichts)
    assert [(a.art, a.ab_stunde) for a in plan.alle()] == [("aufgefallen", 7)]
    with pytest.raises(ValueError):
        plan.registriere("nachts", 24, nichts)
    plan.leere()
    assert plan.alle() == []


def test_takt_auftraege():
    plan.leere()
    plan.registriere_takt("post", 15, nichts)
    assert [(a.art, a.alle_minuten) for a in plan.alle_im_takt()] == [("post", 15)] and plan.alle() == []
    with pytest.raises(ValueError):
        plan.registriere_takt("zu_oft", 0, nichts)
    plan.leere()
    assert plan.alle_im_takt() == []
