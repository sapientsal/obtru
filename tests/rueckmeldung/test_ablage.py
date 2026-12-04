import pytest

from server.rueckmeldung import ablage


def test_testphase_je_konto_oder_firma_und_rueckmeldungen_nur_fuer_die_person(personen):
    chef, kollege, fremd = personen["nord_inhaber"], personen["nord_mitarbeiter"], personen["sued_inhaber"]
    assert not ablage.in_testphase(chef) and ablage.setze_testphase(email="niemand@nirgends.test") == []
    assert ablage.setze_testphase(email=" Inhaber@Nord.test ") == ["inhaber@nord.test"] and ablage.setze_testphase(email="inhaber@nord.test") == ["inhaber@nord.test"]
    assert ablage.in_testphase(chef) and not ablage.in_testphase(kollege) and not ablage.in_testphase(fremd)
    assert len(ablage.setze_testphase(firma="Firma nord")) >= 2 and ablage.in_testphase(kollege) and not ablage.in_testphase(fremd)
    nummer = ablage.speichere(chef, "  Das war   falsch, es heißt Unfold Sales ", {"gespraech": [{"wer": "person", "text": "Anvollzelts"}]})
    assert [(r["text"], r["status"]) for r in ablage.liste(chef)] == [("Das war falsch, es heißt Unfold Sales", "neu")]
    assert ablage.liste(kollege) == [] and ablage.liste(fremd) == [] and ablage.loesche(kollege, nummer) is False
    alle = ablage.alle()
    assert alle[0]["firma"] == "Firma nord" and alle[0]["ausschnitt"]["gespraech"][0]["text"] == "Anvollzelts" and ablage.alle("erledigt") == []
    assert ablage.setze_status(nummer, "erledigt", "  Namen werden  jetzt abgeglichen ") and ablage.liste(chef)[0]["notiz"] == "Namen werden jetzt abgeglichen"
    with pytest.raises(ValueError):
        ablage.setze_status(nummer, "egal")
    assert ablage.loesche(chef, nummer) and ablage.liste(chef) == []
    ablage.setze_testphase(firma="Firma nord", an=False)
    assert not ablage.in_testphase(chef) and not ablage.in_testphase(kollege)
