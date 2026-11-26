from server.gedaechtnis import arten


def test_themen_des_kennenlernens_sind_arten_des_persoenlichen_gedaechtnisses():
    assert len(arten.THEMEN) == 6
    assert all(thema in arten.ICH for thema, _ in arten.THEMEN)


def test_gueltige_und_ungueltige_arten():
    assert arten.gueltig("ich", "stil") and arten.gueltig("firma", "regel")
    assert not arten.gueltig("ich", "regel") and not arten.gueltig("anders", "stil")
