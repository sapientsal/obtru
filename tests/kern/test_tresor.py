import pytest

from server.kern import tresor


def test_ohne_schluessel_ist_der_tresor_nicht_bereit(monkeypatch):
    monkeypatch.delenv("OBTRU_TRESOR_SCHLUESSEL", raising=False)
    assert tresor.bereit() is False
    with pytest.raises(tresor.TresorFehler, match="fehlt"):
        tresor.verschliesse("geheim")
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", "zu-kurz")
    assert tresor.bereit() is False


def test_verschliessen_und_oeffnen(monkeypatch):
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())
    assert tresor.bereit()
    verschlossen = tresor.verschliesse("Zugangsmarke 123")
    assert "Zugangsmarke" not in verschlossen and tresor.oeffne(verschlossen) == "Zugangsmarke 123"
    assert tresor.oeffne(verschlossen, hoechstens_sekunden=60) == "Zugangsmarke 123"
    with pytest.raises(tresor.TresorFehler):
        tresor.oeffne(verschlossen[:-4] + "abcd")                       # verändert
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())
    with pytest.raises(tresor.TresorFehler):
        tresor.oeffne(verschlossen)                                     # anderer Schlüssel
