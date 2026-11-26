import asyncio

from server.gedaechtnis import hintergrund, lernen
from server.kern import protokoll


async def test_lernen_laeuft_im_hintergrund_und_meldet_ob_es_noch_laeuft(personen, monkeypatch):
    wer, bereit, gesehen = personen["nord_inhaber"], asyncio.Event(), []

    async def lerne(konto, gespraech, herkunft=None):
        gesehen.append((gespraech, herkunft))
        await bereit.wait()

    monkeypatch.setattr(lernen, "lerne", lerne)
    assert not hintergrund.lernt(wer["id"])
    hintergrund.starte_lernen(wer, ["erstes"], "kennenlernen")
    hintergrund.starte_lernen(wer, ["zweites"])
    await asyncio.sleep(0)
    assert hintergrund.lernt(wer["id"]) and gesehen == [(["erstes"], "kennenlernen")]     # nacheinander
    bereit.set()
    await hintergrund._laufend[wer["id"]]
    assert not hintergrund.lernt(wer["id"]) and gesehen[1] == (["zweites"], None)


async def test_fehler_beim_lernen_wird_festgehalten_und_stoert_nichts(personen, monkeypatch):
    wer = personen["nord_inhaber"]

    async def kaputt(konto, gespraech, herkunft=None):
        raise RuntimeError("Arbeitskopf nicht erreichbar")

    monkeypatch.setattr(lernen, "lerne", kaputt)
    hintergrund.starte_lernen(wer, ["x"])
    await hintergrund._laufend[wer["id"]]
    eintrag = (await asyncio.to_thread(protokoll.lies, wer))[0]
    assert (eintrag["aktion"], eintrag["ergebnis"]) == ("gelernt", "fehler")
    assert "nicht erreichbar" in eintrag["einzelheiten"]["fehler"]
