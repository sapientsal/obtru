from datetime import UTC, datetime, timedelta

import pytest

from server.kern.tuer import firmen_verbindung
from server.post import entwuerfe, geplant
from tests.post.test_senden import fertiger_entwurf, postfach  # noqa: F401

JETZT = datetime(2026, 12, 7, 9, 0, tzinfo=UTC)


def test_planen_braucht_einen_fertigen_entwurf_und_einen_zeitpunkt_in_der_zukunft(personen, postfach):
    chef = personen["nord_inhaber"]
    nummer = fertiger_entwurf(chef)
    for falsch in (JETZT, JETZT - timedelta(hours=1), JETZT + timedelta(days=61), datetime(2026, 12, 8, 9, 0)):
        with pytest.raises(ValueError):
            geplant.plane(chef, nummer, falsch, JETZT)
    ohne_adresse = fertiger_entwurf(chef, an=())
    with pytest.raises(ValueError, match="Adresse"):
        geplant.plane(chef, ohne_adresse, JETZT + timedelta(hours=1), JETZT)
    with pytest.raises(LookupError):
        geplant.plane(personen["sued_inhaber"], nummer, JETZT + timedelta(hours=1), JETZT)
    wann = geplant.plane(chef, nummer, JETZT + timedelta(hours=1), JETZT)
    assert entwuerfe.hole(chef, nummer)["senden_am"] == wann and postfach["gesendet"] == []


async def test_zur_geplanten_zeit_geht_die_mail_genau_einmal_hinaus(personen, postfach):
    chef = personen["nord_inhaber"]
    nummer = fertiger_entwurf(chef, betreff="Angebot")
    geplant.plane(chef, nummer, JETZT + timedelta(hours=1), JETZT)
    assert await geplant.sende_faellige(chef, JETZT + timedelta(minutes=59)) == 0 and postfach["gesendet"] == []
    assert await geplant.sende_faellige(personen["sued_inhaber"], JETZT + timedelta(hours=2)) == 0
    assert await geplant.sende_faellige(chef, JETZT + timedelta(hours=1)) == 1
    assert await geplant.sende_faellige(chef, JETZT + timedelta(hours=2)) == 0
    assert [g[0:2] for g in postfach["gesendet"]] == [("neu", "Angebot")] and entwuerfe.hole(chef, nummer)["status"] == "gesendet"
    with firmen_verbindung(chef["firma_id"]) as verbindung:
        aktionen = [z["aktion"] for z in verbindung.execute("SELECT aktion FROM protokoll WHERE modul = 'post' ORDER BY id").fetchall()]
    assert "senden_geplant" in aktionen and aktionen[-1] == "gesendet"


async def test_zuruecknehmen_und_fehler_lassen_den_entwurf_bei_der_person(personen, postfach):
    chef = personen["nord_inhaber"]
    nummer = fertiger_entwurf(chef)
    geplant.plane(chef, nummer, JETZT + timedelta(hours=1), JETZT)
    assert geplant.hebe_auf(chef, nummer) and not geplant.hebe_auf(chef, nummer)
    assert await geplant.sende_faellige(chef, JETZT + timedelta(hours=2)) == 0 and postfach["gesendet"] == []

    geplant.plane(chef, nummer, JETZT + timedelta(hours=1), JETZT)
    postfach["zugang"] = None                                  # die Anmeldung gilt nicht mehr
    assert await geplant.sende_faellige(chef, JETZT + timedelta(hours=2)) == 0
    stand = entwuerfe.hole(chef, nummer)
    assert stand["status"] == "fehler" and stand["senden_am"] is None       # wartet wieder auf die Person, kein stiller neuer Versuch
