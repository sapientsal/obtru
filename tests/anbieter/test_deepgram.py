import pytest

from server.anbieter import deepgram
from server.anbieter.form import ENDE, FAST_ENDE, AnbieterFehler


def test_adresse_fuer_deutsch():
    adresse = deepgram.adresse(voreilig=False)
    assert adresse.startswith("wss://api.deepgram.com/v2/listen?")
    for teil in ("model=flux-general-multi", "encoding=linear16", "sample_rate=16000", "language_hint=de"):
        assert teil in adresse
    assert "eager_eot_threshold" not in adresse and "eot_threshold=0.7" in adresse
    assert "eager_eot_threshold=0.4" in deepgram.adresse(voreilig=True)


def test_schwellen_lassen_sich_einstellen_und_bleiben_im_erlaubten_bereich():
    adresse = deepgram.adresse(True, schwelle_ende=0.6, schwelle_frueh=0.35)
    assert "eot_threshold=0.6" in adresse and "eager_eot_threshold=0.35" in adresse
    zu_weit = deepgram.adresse(True, schwelle_ende=5, schwelle_frueh=0.01)
    assert "eot_threshold=0.9" in zu_weit and "eager_eot_threshold=0.3" in zu_weit
    assert "eot_threshold=0.7" in deepgram.adresse(True, schwelle_ende="unsinn")
    # Früh vorbereiten kann nie später greifen als das sichere Ende.
    assert "eager_eot_threshold=0.5" in deepgram.adresse(True, schwelle_ende=0.5, schwelle_frueh=0.8)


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


def test_schluesselwoerter_als_keyterm():
    from server.anbieter import deepgram

    adresse = deepgram.adresse(True, schluesselwoerter=["BYD", "2trde", "BYD", " ", "Allcars-Eu GmbH"])
    assert adresse.endswith("&keyterm=BYD&keyterm=2trde&keyterm=Allcars-Eu")
    assert "keyterm" not in deepgram.adresse(True) and adresse.count("keyterm") == 3
    viele = deepgram.adresse(True, schluesselwoerter=[f"Wort{n}" for n in range(200)])
    assert viele.count("keyterm=") == deepgram.SCHLUESSELWOERTER_HOECHSTENS


def test_schluesselwoerter_bleiben_im_budget():
    assert deepgram.begriffe_fuer_deepgram(["Autohaus König GmbH & Co. KG", "autohaus könig", "Car Center (Yilmaz) UG haftungsbeschränkt"]) == [
        "Autohaus König", "Car Center Yilmaz"]
    lang = deepgram.begriffe_fuer_deepgram([f"Autohaus Mustermann Nummer {n:03d} Süd" for n in range(100)])
    assert all(len(b) <= deepgram.ZEICHEN_JE_BEGRIFF for b in lang) and sum(map(len, lang)) <= deepgram.ZEICHEN_HOECHSTENS
    assert deepgram.begriffe_fuer_deepgram(None) == []


async def test_lehnt_deepgram_die_schluesselwoerter_ab_geht_es_ohne(monkeypatch):
    from websockets.datastructures import Headers
    from websockets.exceptions import InvalidStatus
    from websockets.http11 import Response

    monkeypatch.setenv("DEEPGRAM_API_KEY", "geheim")
    versucht = []

    async def connect(adresse, additional_headers, open_timeout):
        versucht.append(adresse.count("keyterm="))
        if "keyterm=" in adresse:
            raise InvalidStatus(Response(400, "Bad Request", Headers(), b"keyterm too long"))
        return "leitung"

    monkeypatch.setattr(deepgram, "connect", connect)
    zuhoerer = deepgram.DeepgramZuhoerer(schluesselwoerter=["BYD", "2trde"])
    await zuhoerer.verbinde()
    assert zuhoerer._leitung == "leitung" and versucht == [2, 0]
    ohne = deepgram.DeepgramZuhoerer()
    versucht.clear()

    async def immer_400(adresse, additional_headers, open_timeout):
        raise InvalidStatus(Response(400, "Bad Request", Headers(), b""))

    monkeypatch.setattr(deepgram, "connect", immer_400)
    import pytest
    with pytest.raises(deepgram.AnbieterFehler):
        await ohne.verbinde()
