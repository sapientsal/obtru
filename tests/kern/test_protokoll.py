import psycopg
import pytest

from server.kern import firmen, konten, protokoll
from server.kern.datenbank import firmen_verbindung


@pytest.fixture
def leute(db):
    firma = firmen.lege_firma_an("Beispiel GmbH")
    for email, rolle in (("chef@b.test", "inhaber"), ("mit@b.test", "mitarbeiter")):
        konten.lege_konto_an(firma, email, email, rolle, "ein-langes-passwort")
    return {email.split("@")[0]: konten.finde_fuer_anmeldung(email) for email in ("chef@b.test", "mit@b.test")}


def test_eintrag_wird_festgehalten(leute):
    chef = leute["chef"]
    protokoll.protokolliere(chef["firma_id"], "kern", "probe", chef["id"], dauer_ms=12,
                            kosten_mikro=30000, einzelheiten={"was": "Test"})
    eintrag = protokoll.lies(chef)[0]
    assert (eintrag["modul"], eintrag["aktion"], eintrag["ergebnis"]) == ("kern", "probe", "ok")
    assert eintrag["dauer_ms"] == 12 and eintrag["kosten_mikro"] == 30000
    assert eintrag["einzelheiten"] == {"was": "Test"}


def test_inhaber_sieht_alles_mitarbeiter_nur_eigenes(leute):
    for wer in leute.values():
        protokoll.protokolliere(wer["firma_id"], "kern", "probe", wer["id"])
    assert len(protokoll.lies(leute["chef"])) == 2
    assert [e["konto_id"] for e in protokoll.lies(leute["mit"])] == [leute["mit"]["id"]]


def test_unbekanntes_ergebnis_wird_abgelehnt(leute):
    with pytest.raises(ValueError):
        protokoll.protokolliere(leute["chef"]["firma_id"], "kern", "probe", ergebnis="vielleicht")


def test_eintraege_lassen_sich_nicht_aendern_oder_loeschen(leute):
    chef = leute["chef"]
    protokoll.protokolliere(chef["firma_id"], "kern", "probe")
    for befehl in ("UPDATE protokoll SET aktion = 'nichts'", "DELETE FROM protokoll"):
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with firmen_verbindung(chef["firma_id"]) as verbindung:
                verbindung.execute(befehl)


def test_protokoll_ist_nach_firmen_getrennt(leute):
    fremd = firmen.lege_firma_an("Andere GmbH")
    protokoll.protokolliere(fremd, "kern", "geheim")
    assert protokoll.lies(leute["chef"]) == []
