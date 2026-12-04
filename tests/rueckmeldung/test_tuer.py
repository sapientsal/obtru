from server.rueckmeldung import tuer


def test_tuer_zeigt_was_andere_module_brauchen():
    assert set(tuer.__all__) == {"als_text", "aus_gespraech", "in_testphase", "router"}
    assert {weg.path for weg in tuer.router.routes} >= {"/rueckmeldungen", "/admin/rueckmeldungen", "/admin/testphase"}
