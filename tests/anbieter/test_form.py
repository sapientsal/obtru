from server.anbieter import form


def test_ereignis_hat_art_und_text():
    ereignis = form.Zuhoerereignis(form.ENDE, "Hallo")
    assert (ereignis.art, ereignis.text) == ("ende", "Hallo")
    assert len({form.BEGINN, form.ZWISCHEN, form.FAST_ENDE, form.WEITER, form.ENDE}) == 5
