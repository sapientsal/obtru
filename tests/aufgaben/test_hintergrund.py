import asyncio

from server.aufgaben import erkennen, hintergrund
from server.kern import protokoll


async def test_erkennen_laeuft_im_hintergrund_nacheinander(personen, monkeypatch):
    wer, bereit, gesehen = personen["nord_inhaber"], asyncio.Event(), []

    async def erkenne(konto, gespraech):
        gesehen.append(gespraech)
        await bereit.wait()

    monkeypatch.setattr(erkennen, "erkenne", erkenne)
    assert not hintergrund.sortiert(wer["id"])
    hintergrund.starte_erkennen(wer, ["erstes"])
    hintergrund.starte_erkennen(wer, ["zweites"])
    await asyncio.sleep(0)
    assert hintergrund.sortiert(wer["id"]) and gesehen == [["erstes"]]
    bereit.set()
    await hintergrund._laufend[wer["id"]]
    assert not hintergrund.sortiert(wer["id"]) and gesehen[1] == ["zweites"]


async def test_fehler_wird_festgehalten_und_stoert_nichts(personen, monkeypatch):
    wer = personen["nord_inhaber"]

    async def kaputt(konto, gespraech):
        raise RuntimeError("Arbeitskopf nicht erreichbar")

    monkeypatch.setattr(erkennen, "erkenne", kaputt)
    hintergrund.starte_erkennen(wer, ["x"])
    await hintergrund._laufend[wer["id"]]
    eintrag = (await asyncio.to_thread(protokoll.lies, wer))[0]
    assert (eintrag["modul"], eintrag["aktion"], eintrag["ergebnis"]) == ("aufgaben", "erkannt", "fehler")
    assert "nicht erreichbar" in eintrag["einzelheiten"]["fehler"]
