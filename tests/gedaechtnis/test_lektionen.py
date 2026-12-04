import asyncio

from server.anbieter import tuer as anbieter
from server.gedaechtnis import ablage, korrekturen, lektionen
from server.gedaechtnis.lernen import Aenderung, Ergebnis
from server.kern import protokoll

VERBRAUCH = {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 900, "ausgabe": 80, "cache_gelesen": 0}


def test_quelle():
    assert lektionen.quelle(3, ["haendler_mail", "termin", "haendler_mail"]) == "Aus 3 Korrekturen (Mails an Händler, Termine)"
    assert lektionen.quelle(1, ["mail"]) == "Aus 1 Korrektur (Mails)"


async def test_aus_korrekturen_wird_eine_lektion(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    stil = await asyncio.to_thread(ablage.lege_an, chef, "ich", "stil", "Du schreibst kurz.", "gesagt")
    for _ in range(2):
        await asyncio.to_thread(korrekturen.halte_fest, chef, "haendler_mail", "geaendert", "Hallo Peter,", "Sehr geehrter Herr König,", "Mail an König")
    gesehen = {}

    async def arbeite(auftrag, daten, form):
        gesehen.update(auftrag=auftrag, daten=daten)
        return Ergebnis(aenderungen=[
            Aenderung(aktion="neu", bereich="ich", art="stil", text="Mails an Händler: Du sprichst sie mit Sie an."),
            Aenderung(aktion="bestaetigen", id=str(stil), bereich="ich", art="stil", text=""),
            Aenderung(aktion="loeschen", id=str(stil), bereich="ich", art="stil", text=""),          # ist hier nicht erlaubt
            Aenderung(aktion="neu", bereich="firma", art="regel", text="Firmenregel aus Korrektur"),  # auch nicht
        ]), VERBRAUCH

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    zaehler = await lektionen.werte_aus(chef)
    assert (zaehler["neu"], zaehler["bestaetigt"], zaehler["geloescht"], zaehler["firma"]) == (1, 1, 0, 0)
    lektion = next(e for e in ablage.liste(chef)["ich"] if e["art"] == "lektion")
    assert (lektion["herkunft"], lektion["quelle"]) == ("korrektur", "Aus 2 Korrekturen (Mails an Händler)")
    assert len(gesehen["daten"]["neue_korrekturen"]) == 2 and gesehen["daten"]["bisheriges_gedaechtnis"][0]["text"] == "Du schreibst kurz."
    assert korrekturen.offene(chef) == [] and len(korrekturen.fruehere(chef)) == 2
    assert any(e["aktion"] == "lektionen" for e in protokoll.lies(chef))
    assert await lektionen.werte_aus(chef) == {}                          # nichts Neues: kein Aufruf


async def test_merken_wertet_ab_drei_im_hintergrund_aus_und_wirft_nie(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    gerufen = []

    async def werte_aus(konto):
        gerufen.append(konto["id"])
        return {}

    monkeypatch.setattr(lektionen, "werte_aus", werte_aus)
    lektionen.merke(chef, "termin", "abgelehnt", worum="a")
    lektionen.merke(chef, "termin", "abgelehnt", worum="b")
    await asyncio.sleep(0)
    assert gerufen == []
    lektionen.merke(chef, "termin", "abgelehnt", worum="c")
    await asyncio.sleep(0.05)
    assert gerufen == [chef["id"]]
    lektionen.merke(chef, "termin", "unsinn")                             # ungültig: festhalten scheitert still
    assert await lektionen.nachts(chef) == {}


def test_ohne_laufende_schleife_bleibt_es_fuer_die_nacht(personen):
    chef = personen["nord_inhaber"]
    for buchstabe in "abc":
        lektionen.merke(chef, "aufgabe", "abgelehnt", worum=buchstabe)
    assert len(korrekturen.offene(chef)) == 3
