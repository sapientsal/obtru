import pytest

from server.anbieter import mitschreiber
from server.anbieter.form import AnbieterFehler
from server.anbieter.mitschreiber import Mitschriftstueck


def test_adresse_fuer_deutsch_mit_stimmen():
    adresse = mitschreiber.adresse()
    assert adresse.startswith("wss://api.deepgram.com/v1/listen?")
    for teil in ("model=nova-3", "language=de", "diarize=true", "encoding=linear16", "sample_rate=16000", "interim_results=true"):
        assert teil in adresse
    assert "sample_rate=24000" in mitschreiber.adresse(24000)


def wort(text, stimme, mit_zeichen=None):
    return {"word": text, "punctuated_word": mit_zeichen or text, "speaker": stimme}


def test_woerter_werden_je_stimme_zusammengefasst():
    nachricht = {"type": "Results", "is_final": True, "channel": {"alternatives": [{"words": [
        wort("passt", 0, "Passt."), wort("ich", 1, "Ich"), wort("schlage", 1), wort("vor", 1, "vor."), wort("gut", 0, "Gut.")]}]}}
    assert mitschreiber.deute(nachricht) == [
        Mitschriftstueck(0, "Passt.", True), Mitschriftstueck(1, "Ich schlage vor.", True), Mitschriftstueck(0, "Gut.", True)]
    vorlaeufig = {"type": "Results", "is_final": False, "channel": {"alternatives": [{"words": [{"word": "hallo"}]}]}}
    assert mitschreiber.deute(vorlaeufig) == [Mitschriftstueck(0, "hallo", False)]


def test_anderes_wird_uebergangen_und_fehler_gemeldet():
    assert mitschreiber.deute({"type": "Metadata"}) == []
    assert mitschreiber.deute({"type": "Results", "is_final": True, "channel": {"alternatives": [{"transcript": "", "words": []}]}}) == []
    assert mitschreiber.deute({"type": "Results"}) == []
    with pytest.raises(AnbieterFehler, match="Deepgram"):
        mitschreiber.deute({"type": "Error", "description": "kaputt"})


async def test_ohne_schluessel_keine_verbindung(monkeypatch):
    monkeypatch.delenv("DEEPGRAM_API_KEY", raising=False)
    leitung = mitschreiber.DeepgramMitschreiber()
    with pytest.raises(AnbieterFehler, match="DEEPGRAM_API_KEY"):
        await leitung.verbinde()
    await leitung.sende(b"x")          # ohne Verbindung geschieht nichts, auch kein Fehler
    await leitung.beende()
    await leitung.schliesse()
