import asyncio
from datetime import UTC, datetime

from server.anbieter import tuer as anbieter
from server.archiv import ablage, aufnehmen
from server.archiv.aufnehmen import Kurzfassung

JETZT = datetime(2026, 11, 30, 9, 0, tzinfo=UTC)
GESPRAECH = [{"wer": "Du", "text": "Tim bekommt die Preisliste für die Corsa bis Freitag."}, {"wer": "Obtru", "text": "Gut."}]


async def test_aufnehmen_mit_kurzfassung(personen, monkeypatch):
    chef = personen["nord_inhaber"]

    async def arbeite(auftrag, daten, form):
        assert daten["gespraech"] == GESPRAECH and form is Kurzfassung
        return Kurzfassung(titel="Preisliste für Tim", zusammenfassung="Du hast Tim die Preisliste zugesagt."), {"eingabe": 100}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    nummer = await aufnehmen.nimm_auf(chef, "gespraech", GESPRAECH, JETZT)
    gespraech = ablage.hole(chef, nummer)
    assert (gespraech["titel"], gespraech["zusammenfassung"]) == ("Preisliste für Tim", "Du hast Tim die Preisliste zugesagt.")


async def test_zu_kurz_oder_ohne_ki(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    assert await aufnehmen.nimm_auf(chef, "gespraech", [{"wer": "Du", "text": "Hallo"}, {"wer": "Obtru", "text": "x" * 500}], JETZT) is None

    async def kaputt(*a, **k):
        raise anbieter.AnbieterFehler("weg")

    monkeypatch.setattr(anbieter, "arbeite", kaputt)
    nummer = await aufnehmen.nimm_auf(chef, "meeting", GESPRAECH, JETZT, "Jour fixe")
    assert ablage.hole(chef, nummer)["titel"] == "Jour fixe"                                    # gespeichert, nur ohne Kurzfassung


async def test_starten_im_hintergrund(personen, monkeypatch):
    chef, gesehen = personen["nord_inhaber"], []

    async def nimm_auf(konto, art, eintraege, beginn, titel="", bezug_id=None):
        gesehen.append((art, eintraege))

    monkeypatch.setattr(aufnehmen, "nimm_auf", nimm_auf)
    aufnehmen.starte(chef, "gespraech", [{"role": "user", "content": "Hallo Obtru"}], JETZT)
    await asyncio.sleep(0.01)
    assert gesehen == [("gespraech", [{"wer": "Du", "text": "Hallo Obtru"}])]
