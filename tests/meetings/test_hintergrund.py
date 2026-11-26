import asyncio

from server.kern import protokoll
from server.meetings import ablage, hintergrund, sortieren


async def test_nacherzaehltes_wird_meeting_und_sortiert(personen, monkeypatch):
    wer, gesehen = personen["nord_inhaber"], []

    async def sortiere(konto, meeting_id):
        gesehen.append(meeting_id)

    monkeypatch.setattr(sortieren, "sortiere", sortiere)
    assert hintergrund.starte_nacherzaehltes(wer, [{"role": "assistant", "content": "Erzähl."}]) is None
    await hintergrund.starte_nacherzaehltes(wer, [{"role": "assistant", "content": "Erzähl."},
                                                  {"role": "user", "content": "Wir haben beschlossen, zu warten."}])
    meeting = (await asyncio.to_thread(ablage.liste, wer))[0]
    assert gesehen == [meeting["id"]] and meeting["art"] == "nacherzaehlt"
    voll = await asyncio.to_thread(ablage.hole, wer, meeting["id"])
    assert voll["mitschrift"] == [{"wer": "Obtru", "text": "Erzähl."}, {"wer": "inhaber nord", "text": "Wir haben beschlossen, zu warten."}]


async def test_fehler_beim_sortieren_behaelt_die_mitschrift(personen, monkeypatch):
    wer = personen["nord_inhaber"]

    async def kaputt(konto, meeting_id):
        raise RuntimeError("Arbeitskopf nicht erreichbar")

    monkeypatch.setattr(sortieren, "sortiere", kaputt)
    nummer = await asyncio.to_thread(ablage.lege_an, wer, "vor_ort", [{"wer": "x", "text": "y"}])
    await hintergrund.starte_sortieren(wer, nummer)
    meeting = await asyncio.to_thread(ablage.hole, wer, nummer)
    assert meeting["status"] == "fehler" and meeting["mitschrift"] == [{"wer": "x", "text": "y"}]
    eintrag = (await asyncio.to_thread(protokoll.lies, wer))[0]
    assert (eintrag["modul"], eintrag["ergebnis"]) == ("meetings", "fehler") and "nicht erreichbar" in eintrag["einzelheiten"]["fehler"]


async def test_schritt_zeigt_woran_gearbeitet_wird(personen, monkeypatch):
    wer, gesehen, weiter = personen["nord_inhaber"], [], asyncio.Event()

    async def sortiere(konto, meeting_id):
        gesehen.append(hintergrund.schritt(meeting_id))
        await weiter.wait()

    monkeypatch.setattr(sortieren, "sortiere", sortiere)
    nummer = await asyncio.to_thread(ablage.lege_an, wer, "vor_ort", [{"wer": "x", "text": "y"}])
    assert hintergrund.schritt(nummer) is None
    aufgabe = hintergrund.starte_sortieren(wer, nummer)
    assert hintergrund.schritt(nummer) == "sortieren"            # sofort, noch bevor die Arbeit anläuft
    await asyncio.sleep(0.01)
    weiter.set()
    await aufgabe
    assert gesehen == ["sortieren"] and hintergrund.schritt(nummer) is None
