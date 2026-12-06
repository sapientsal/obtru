import asyncio

from server.anbieter import tuer as anbieter
from server.kontakte import ablage, lernen
from server.kontakte.lernen import Aenderung, Ergebnis


async def test_aus_dem_gespraech_auf_die_karten(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    k = await asyncio.to_thread(ablage.lege_karte_an, chef, "Autohaus König", "firma", "Händler")
    offen = await asyncio.to_thread(ablage.lege_fakt_an, chef, k["id"], "offen", "Wartet auf die Lieferzeit.")
    gesehen = {}

    async def arbeite(auftrag, daten, form):
        gesehen.update(daten)
        return Ergebnis(aenderungen=[
            Aenderung(aktion="neu", karte="König", art="vorliebe", text="Will per Sie angeschrieben werden."),
            Aenderung(aktion="beenden", karte="König", id=str(offen)),
            Aenderung(aktion="neu", karte="Tim Becker", karten_art="person", rolle="Kunde", gehoert_zu="Unfold", art="vereinbart",
                      text="Bekommt die Preisliste bis Freitag."),
            Aenderung(aktion="aendern", karte="X", id="erfunden", text="x"),
        ]), {"eingabe": 1}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    zaehler = await lernen.lerne(chef, [{"role": "user", "content": "König will per Sie, und Tim bekommt die Preisliste bis Freitag."}])
    assert zaehler == {"neu": 2, "geaendert": 0, "beendet": 1, "karten": 1, "uebersprungen": 1}
    assert gesehen["bisherige_karten"][0]["fakten"][0]["text"] == "Wartet auf die Lieferzeit."
    tim = ablage.finde(chef, "Tim")
    assert (tim["rolle"], tim["gehoert_zu"]) == ("Kunde", "Unfold")
    assert [f["text"] for f in ablage.fakten(chef, k["id"])] == ["Will per Sie angeschrieben werden."]
    assert await lernen.lerne(chef, [{"role": "assistant", "content": "Hallo"}]) == {}


def test_vorschlag_aus_einer_mail(personen):
    chef = personen["nord_inhaber"]
    nummer = lernen.schlage_vor(chef, "Autohaus König", "Interessiert an 5× Corsa.", "Mail vom 27.11.2026", "offen", "k@h.test", "Händler")
    karte = ablage.finde(chef, email="k@h.test")
    assert karte["rolle"] == "Händler" and ablage.fakten(chef, karte["id"])[0]["id"] == nummer
    assert ablage.fakten(chef, karte["id"])[0]["status"] == "vorschlag"
    assert lernen.schlage_vor(chef, "  ", "x", "q") is None                         # wirft nie


async def test_starten_im_hintergrund(personen, monkeypatch):
    gesehen = []

    async def lerne(konto, gespraech):
        gesehen.append(gespraech)

    monkeypatch.setattr(lernen, "lerne", lerne)
    lernen.starte(personen["nord_inhaber"], [{"role": "user", "content": "x"}])
    await asyncio.sleep(0.01)
    assert gesehen == [[{"role": "user", "content": "x"}]]
