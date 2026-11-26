import pytest

from server.anbieter import tuer as anbieter
from server.anbieter.tuer import Mitschriftstueck
from server.meetings import stimmprobe


def test_vergleich_zaehlt_richtige_stimmen_wortweise():
    erwartet = [(0, "Guten Morgen zusammen."), (1, "Gern, bei mir ist alles fertig."), (0, "Sehr gut.")]
    perfekt = [(5, "Guten Morgen zusammen."), (2, "Gern, bei mir ist alles fertig."), (5, "Sehr gut.")]
    ergebnis = stimmprobe.vergleiche(erwartet, perfekt)          # Nummern dürfen anders heißen, Hauptsache getrennt
    assert ergebnis == {"personen": 2, "stimmen_erkannt": 2, "woerter": 11, "woerter_erkannt": 11, "richtige_stimme": 11, "anteil_richtig": 1.0}
    vermischt = stimmprobe.vergleiche(erwartet, [(0, "Guten Morgen zusammen. Gern, bei mir ist alles fertig. Sehr gut.")])
    assert vermischt["stimmen_erkannt"] == 1 and vermischt["richtige_stimme"] == 6 and vermischt["anteil_richtig"] == 0.545
    assert stimmprobe.vergleiche(erwartet, [])["anteil_richtig"] == 0.0
    luecke = stimmprobe.vergleiche(erwartet, [(0, "Guten Morgen."), (1, "Gern, bei mir alles fertig.")])
    assert luecke["woerter_erkannt"] == 7 and luecke["anteil_richtig"] == 1.0


class FalscherSprecher:
    abtastrate = 16000

    def __init__(self, stimme):
        self.stimme = stimme

    async def sprich(self, stuecke, zaehler=None):
        async for text in stuecke:
            FalscherMitschreiber.gesprochen.append((self.stimme, text))
            yield b"\x01\x00" * 1600


class FalscherMitschreiber:
    gesprochen: list = []

    def __init__(self):
        self.gesendet, self.beendet = 0, False

    async def verbinde(self): ...
    async def sende(self, ton): self.gesendet += len(ton)
    async def beende(self): self.beendet = True
    async def schliesse(self): ...

    async def stuecke(self):
        yield Mitschriftstueck(0, "Zwischenstand", False)
        for nr, (person, text) in enumerate(stimmprobe.GESPRAECH):
            yield Mitschriftstueck(person + 3, text, True)


async def test_probe_erzeugt_ton_spielt_ihn_vor_und_wertet_aus(monkeypatch):
    async def stimmen():
        return [{"id": "a"}, {"id": "b"}, {"id": "c"}, {"id": "d"}]

    async def baue_sprecher(stimme, modell, laufend=True):
        return FalscherSprecher(stimme)

    leitung = FalscherMitschreiber()
    FalscherMitschreiber.gesprochen = []
    monkeypatch.setattr(anbieter, "stimmen", stimmen)
    monkeypatch.setattr(anbieter, "baue_sprecher", baue_sprecher)
    monkeypatch.setattr(anbieter, "baue_mitschreiber", lambda abtastrate: leitung)
    monkeypatch.setattr(stimmprobe, "STUECK_SEKUNDEN", 0.5)
    ergebnis = await stimmprobe.pruefe()
    assert {stimme for stimme, _ in FalscherMitschreiber.gesprochen} == {"a", "b", "c"}
    assert leitung.beendet and leitung.gesendet > 0
    assert ergebnis["anteil_richtig"] == 1.0 and ergebnis["stimmen_erkannt"] == 3 and ergebnis["personen"] == 3
    assert len(ergebnis["mitschrift"]) == len(stimmprobe.GESPRAECH) and ergebnis["sekunden_ton"] > 5


async def test_probe_braucht_zwei_stimmen(monkeypatch):
    async def stimmen():
        return [{"id": "a"}]

    monkeypatch.setattr(anbieter, "stimmen", stimmen)
    with pytest.raises(anbieter.AnbieterFehler, match="zwei Stimmen"):
        await stimmprobe.pruefe()
