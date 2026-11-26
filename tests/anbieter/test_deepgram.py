import pytest

from server.anbieter import deepgram
from server.anbieter.form import ENDE, FAST_ENDE, AnbieterFehler


def test_adresse_fuer_deutsch():
    adresse = deepgram.adresse(voreilig=False)
    assert adresse.startswith("wss://api.deepgram.com/v2/listen?")
    for teil in ("model=flux-general-multi", "encoding=linear16", "sample_rate=16000", "language_hint=de"):
        assert teil in adresse
    assert "eager_eot_threshold" not in adresse
    assert "eager_eot_threshold=0.5" in deepgram.adresse(voreilig=True)


def test_nachrichten_werden_uebersetzt():
    ende = deepgram.deute({"type": "TurnInfo", "event": "EndOfTurn", "transcript": "Was ist heute wichtig?"})
    assert (ende.art, ende.text) == (ENDE, "Was ist heute wichtig?")
    assert deepgram.deute({"type": "TurnInfo", "event": "EagerEndOfTurn", "transcript": "x"}).art == FAST_ENDE
    assert deepgram.deute({"type": "Connected"}) is None
    assert deepgram.deute({"type": "TurnInfo", "event": "NeuUndUnbekannt"}) is None


def test_fehler_vom_anbieter_wird_gemeldet():
    with pytest.raises(AnbieterFehler, match="Deepgram"):
        deepgram.deute({"type": "Error", "description": "kaputt"})


async def test_ohne_schluessel_keine_verbindung(monkeypatch):
    monkeypatch.delenv("DEEPGRAM_API_KEY", raising=False)
    with pytest.raises(AnbieterFehler, match="DEEPGRAM_API_KEY"):
        await deepgram.DeepgramZuhoerer().verbinde()
