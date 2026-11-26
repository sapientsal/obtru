import pytest

from server.freigaben import ablage
from server.kern import protokoll
from server.werkzeuge import ausfuehrung, verzeichnis
from tests.werkzeuge.test_form import baue


def test_lesendes_werkzeug_laeuft_sofort_und_steht_im_protokoll(personen, mit_vorlage):
    wer = personen["nord_inhaber"]
    verzeichnis.melde_an(baue(ausfuehren=lambda kontext, eingabe: {"firma": str(kontext.firma_id)}))
    antwort = ausfuehrung.rufe_auf(wer, "probe_lesen", {})
    assert antwort == {"status": "erledigt", "ergebnis": {"firma": str(wer["firma_id"])}}
    eintrag = protokoll.lies(wer)[0]
    assert eintrag["aktion"] == "ausgefuehrt" and eintrag["einzelheiten"]["werkzeug"] == "probe_lesen"
    assert eintrag["dauer_ms"] is not None


def test_werkzeug_mit_freigabe_wird_nicht_sofort_ausgefuehrt(personen, mit_vorlage):
    wer = personen["nord_inhaber"]
    antwort = ausfuehrung.rufe_auf(wer, "vorlage", {"text": "Hallo"})
    assert antwort["status"] == "wartet_auf_freigabe"
    assert ablage.liste(wer)[0]["status"] == "offen"
    assert [e["aktion"] for e in protokoll.lies(wer)] == ["freigabe_beantragt"]


def test_fehler_steht_im_protokoll(personen, mit_vorlage):
    def kaputt(kontext, eingabe):
        raise RuntimeError("geht nicht")

    wer = personen["nord_inhaber"]
    verzeichnis.melde_an(baue(ausfuehren=kaputt))
    with pytest.raises(RuntimeError):
        ausfuehrung.rufe_auf(wer, "probe_lesen", {})
    eintrag = protokoll.lies(wer)[0]
    assert eintrag["ergebnis"] == "fehler" and eintrag["einzelheiten"]["fehler"] == "geht nicht"


def test_unbekanntes_werkzeug(personen, mit_vorlage):
    with pytest.raises(ausfuehrung.UnbekanntesWerkzeug):
        ausfuehrung.rufe_auf(personen["nord_inhaber"], "gibt_es_nicht", {})
