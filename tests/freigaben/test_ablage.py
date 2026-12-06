import uuid

from server.freigaben import ablage


def test_freigabe_gehoert_nur_dem_eigenen_konto(personen):
    wer = personen["nord_mitarbeiter"]
    nummer = ablage.beantrage(wer, "vorlage", "Probe", {"text": "Hallo"})
    assert [f["id"] for f in ablage.liste(wer)] == [nummer]
    assert ablage.liste(personen["nord_inhaber"]) == []
    assert ablage.liste(personen["sued_inhaber"]) == []


def test_fremde_koennen_nicht_entscheiden(personen):
    nummer = ablage.beantrage(personen["nord_mitarbeiter"], "vorlage", "Probe", {})
    assert ablage.entscheide(personen["nord_inhaber"], nummer, True) is None
    assert ablage.entscheide(personen["sued_inhaber"], nummer, True) is None
    assert ablage.liste(personen["nord_mitarbeiter"])[0]["status"] == "offen"


def test_entschieden_wird_genau_einmal(personen):
    wer = personen["nord_mitarbeiter"]
    nummer = ablage.beantrage(wer, "vorlage", "Probe", {})
    assert ablage.entscheide(wer, nummer, True)["status"] == "freigegeben"
    assert ablage.entscheide(wer, nummer, True) is None
    assert ablage.entscheide(wer, nummer, False) is None
    assert ablage.entscheide(wer, uuid.uuid4(), True) is None


def test_abschluss_haelt_das_ergebnis_fest(personen):
    wer = personen["nord_mitarbeiter"]
    nummer = ablage.beantrage(wer, "vorlage", "Probe", {})
    ablage.entscheide(wer, nummer, True)
    ablage.schliesse_ab(wer, nummer, True, {"gesendet": "x"})
    fertig = ablage.liste(wer, nur_offene=False)[0]
    assert fertig["status"] == "ausgefuehrt" and fertig["ergebnis"] == {"gesendet": "x"}
    assert ablage.liste(wer) == []
