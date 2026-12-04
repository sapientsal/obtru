import pytest

from server.freigaben import ablage, ablauf
from server.kern import protokoll


@pytest.fixture
def aufrufe():
    liste = []
    ablauf.setze_ausfuehrer(lambda konto, freigabe: liste.append(freigabe["id"]) or {"ok": True})
    yield liste
    ablauf.setze_ausfuehrer(None)


def test_ja_fuehrt_genau_einmal_aus(personen, aufrufe):
    wer = personen["nord_inhaber"]
    nummer = ablage.beantrage(wer, "vorlage", "Probe", {})
    assert ablauf.entscheide(wer, nummer, True)["status"] == "ausgefuehrt"
    assert ablauf.entscheide(wer, nummer, True) is None
    assert aufrufe == [nummer]
    assert protokoll.lies(wer)[0]["aktion"] == "freigegeben"


def test_nein_fuehrt_nichts_aus(personen, aufrufe):
    wer = personen["nord_inhaber"]
    nummer = ablage.beantrage(wer, "vorlage", "Probe", {})
    assert ablauf.entscheide(wer, nummer, False)["status"] == "abgelehnt"
    assert aufrufe == []
    assert protokoll.lies(wer)[0]["aktion"] == "abgelehnt"


def test_fehler_beim_ausfuehren_wird_festgehalten(personen):
    def kaputt(konto, freigabe):
        raise RuntimeError("Anbieter nicht erreichbar")

    ablauf.setze_ausfuehrer(kaputt)
    wer = personen["nord_inhaber"]
    nummer = ablage.beantrage(wer, "vorlage", "Probe", {})
    ergebnis = ablauf.entscheide(wer, nummer, True)
    ablauf.setze_ausfuehrer(None)
    assert ergebnis["status"] == "fehlgeschlagen"
    assert ablage.liste(wer, nur_offene=False)[0]["ergebnis"] == {"fehler": "Anbieter nicht erreichbar"}
