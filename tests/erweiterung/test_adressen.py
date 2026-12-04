from server.erweiterung import adressen


def test_nur_https_und_oeffentliche_adressen():
    assert adressen.bereinige("porsche.com") == "https://porsche.com/"
    assert adressen.bereinige(" „www.Porsche.de/modelle?x=1“. ") == "https://www.porsche.de/modelle?x=1"
    assert adressen.bereinige("https://www.airbnb.de/s/Hamburg") == "https://www.airbnb.de/s/Hamburg"
    for boese in ("http://porsche.com", "javascript:alert(1)", "file:///etc/passwd", "https://127.0.0.1/", "https://10.0.0.5/x", "localhost",
                  "https://nutzer:pass@bank.de/", "https://bank.de:8443/", "intern.local", "crm.internal", "porsche", "", "zwei wörter.de",
                  "chrome://extensions", "https://[::1]/"):
        assert adressen.bereinige(boese) is None, boese
    assert adressen.bereich("https://www.porsche.com/modelle") == "porsche.com"
