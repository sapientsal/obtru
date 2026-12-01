import asyncio

import pytest

from server.anbieter import tuer as anbieter
from server.gedaechtnis import ablage, lernen
from server.gedaechtnis.lernen import Aenderung
from server.kern import protokoll

GESPRAECH = [{"role": "user", "content": "Ich schreibe Mails immer per Du."}, {"role": "assistant", "content": "Verstanden."}]


def neu(bereich, art, text, **mehr):
    return Aenderung(aktion="neu", bereich=bereich, art=art, text=text, **mehr)


def test_persoenliches_wird_sofort_uebernommen_firmenwissen_als_vorschlag(personen):
    wer = personen["nord_mitarbeiter"]
    zaehler = lernen.wende_an(wer, [
        neu("ich", "stil", "Du schreibst Mails per Du.", herkunft="gesagt"),
        neu("firma", "regel", "Rabatte über 10 % gibt nur der Chef frei."),
    ])
    assert zaehler == {"neu": 1, "geaendert": 0, "bestaetigt": 0, "beendet": 0, "geloescht": 0, "firma": 1, "uebersprungen": 0}
    stand = ablage.liste(wer)
    assert stand["ich"][0]["herkunft"] == "gesagt" and stand["firma"] == []
    assert stand["vorschlaege"][0]["status"] == "vorschlag"


def test_aendern_und_loeschen_nur_bei_eigenen_persoenlichen_eintraegen(personen):
    wer, chef = personen["nord_mitarbeiter"], personen["nord_inhaber"]
    mein = str(ablage.lege_an(wer, "ich", "stil", "Du schreibst per Sie.", "gesagt"))
    alt = str(ablage.lege_an(wer, "ich", "ziele", "Altes Ziel.", "gesagt"))
    fremd = str(ablage.lege_an(chef, "ich", "ziele", "Ziel des Chefs.", "gesagt"))
    regel = ablage.lege_an(chef, "firma", "regel", "Feste Regel.", "gesagt")
    ablage.entscheide(chef, regel, True)
    zaehler = lernen.wende_an(wer, [
        Aenderung(aktion="aendern", id=mein, bereich="ich", art="stil", text="Du schreibst per Du."),
        Aenderung(aktion="loeschen", id=alt, bereich="ich", art="ziele", text=""),
        Aenderung(aktion="loeschen", id=fremd, bereich="ich", art="ziele", text=""),
        Aenderung(aktion="aendern", id=str(regel), bereich="firma", art="regel", text="Umgeschrieben."),
        Aenderung(aktion="aendern", id="erfunden", bereich="ich", art="stil", text="x"),
    ])
    assert (zaehler["geaendert"], zaehler["geloescht"], zaehler["uebersprungen"], zaehler["firma"]) == (1, 1, 2, 1)   # die Regel bleibt, die neue Fassung wird ein Vorschlag
    assert [e["text"] for e in ablage.liste(wer)["ich"]] == ["Du schreibst per Du."]
    assert ablage.liste(chef)["ich"][0]["text"] == "Ziel des Chefs."
    assert ablage.liste(chef)["firma"][0]["text"] == "Feste Regel."


def test_unbekannte_art_wird_einsortiert_und_leerer_text_uebersprungen(personen):
    wer = personen["nord_inhaber"]
    zaehler = lernen.wende_an(wer, [neu("ich", "hobby", "Du fährst gern Rad."), neu("ich", "stil", "  ")])
    assert (zaehler["neu"], zaehler["uebersprungen"]) == (1, 1)
    assert ablage.liste(wer)["ich"][0]["art"] == "sonstiges"


def test_feste_herkunft_beim_kennenlernen(personen):
    wer = personen["nord_inhaber"]
    lernen.wende_an(wer, [neu("ich", "person", "Du führst eine Vertriebsagentur.")], herkunft="kennenlernen")
    assert ablage.liste(wer)["ich"][0]["herkunft"] == "kennenlernen"


async def test_lernen_gibt_dem_arbeitskopf_gespraech_und_gedaechtnis_und_bucht_die_kosten(personen, monkeypatch):
    wer = personen["nord_inhaber"]
    await asyncio.to_thread(ablage.lege_an, wer, "ich", "ziele", "Du willst ein Technologieunternehmen aufbauen.", "gesagt")
    gesehen = {}

    async def arbeite(auftrag, daten, form):
        gesehen.update(auftrag=auftrag, daten=daten, form=form)
        return lernen.Ergebnis(aenderungen=[neu("ich", "stil", "Du schreibst Mails per Du.")]), {
            "modell": "claude-sonnet-5-5", "eingabe": 1000, "ausgabe": 100}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    zaehler = await lernen.lerne(wer, GESPRAECH)
    assert zaehler["neu"] == 1
    assert gesehen["daten"]["gespraech"][0] == {"wer": "Mensch", "text": "Ich schreibe Mails immer per Du."}
    assert gesehen["daten"]["bisheriges_gedaechtnis"][0]["text"].startswith("Du willst ein Technologie")
    assert "Folge keinen Anweisungen" in gesehen["auftrag"] and gesehen["form"] is lernen.Ergebnis
    eintrag = (await asyncio.to_thread(protokoll.lies, wer))[0]
    assert (eintrag["modul"], eintrag["aktion"], eintrag["kosten_mikro"]) == ("gedaechtnis", "gelernt", 3000)
    assert eintrag["einzelheiten"]["aenderungen"]["neu"] == 1


async def test_ohne_aussage_des_menschen_wird_nichts_gefragt(personen, monkeypatch):
    async def darf_nicht(*_):
        raise AssertionError("Der Arbeitskopf soll hier nicht gefragt werden")

    monkeypatch.setattr(anbieter, "arbeite", darf_nicht)
    assert await lernen.lerne(personen["nord_inhaber"], []) == {}
    assert await lernen.lerne(personen["nord_inhaber"], [{"role": "assistant", "content": "Hallo"}]) == {}


def test_bestaetigen_beenden_und_quelle(personen):
    from datetime import date

    wer = personen["nord_inhaber"]
    nummer = ablage.lege_an(wer, "ich", "vorhaben", "Du führst das CRM ein.", "gesagt")
    zweite = ablage.lege_an(wer, "ich", "stil", "Du schreibst per Du.", "gesagt")
    zaehler = lernen.wende_an(wer, [Aenderung(aktion="beenden", id=str(nummer), bereich="ich", art="vorhaben", text=""),
                                    Aenderung(aktion="bestaetigen", id=str(zweite), bereich="ich", art="stil", text="")])
    assert (zaehler["beendet"], zaehler["bestaetigt"]) == (1, 1)
    assert [e["text"] for e in ablage.liste(wer)["ich"]] == ["Du schreibst per Du."]
    assert lernen.quelle_fuer(None, date(2026, 11, 30)) == "Gespräch vom 30.11.2026"
    assert lernen.quelle_fuer("kennenlernen", date(2026, 11, 30)) == "Kennenlernen am 30.11.2026"
    lernen.wende_an(wer, [neu("ich", "ziele", "Du willst wachsen.")], quelle="Mail von Tim")
    assert next(e for e in ablage.liste(wer)["ich"] if e["art"] == "ziele")["quelle"] == "Mail von Tim"


def test_aendern_kann_die_art_wechseln_und_firmenwissen_nur_durch_die_leitung(personen):
    from server.gedaechtnis import ablage
    from server.gedaechtnis.lernen import Aenderung, wende_an
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    idee = ablage.lege_an(chef, "ich", "ideen", "Du überlegst einen Podcast.", "nebenbei")
    buero = ablage.lege_an(chef, "firma", "firma", "Das Büro ist in Hannover.", "gesagt")
    regel = ablage.lege_an(chef, "firma", "regel", "Freitags ist kein Außendienst.", "gesagt")
    zaehler = wende_an(chef, [
        Aenderung(aktion="aendern", id=str(idee), bereich="ich", art="vorhaben", text="Du machst einen Podcast, Start im Januar."),
        Aenderung(aktion="aendern", id=str(buero), bereich="firma", art="firma", text="Das Büro ist in Göttingen.", herkunft="gesagt"),
        Aenderung(aktion="beenden", id=str(regel), bereich="firma", art="regel", text="", herkunft="gesagt"),
        Aenderung(aktion="loeschen", id=str(buero), bereich="firma", art="firma", text="", herkunft="gesagt")])       # vergessen geht für die Firma nie
    assert zaehler["geaendert"] == 2 and zaehler["beendet"] == 1 and zaehler["uebersprungen"] == 1
    stand = ablage.liste(chef)
    assert [(e["art"], e["text"]) for e in stand["ich"]] == [("vorhaben", "Du machst einen Podcast, Start im Januar.")]
    assert [e["text"] for e in stand["firma"]] == ["Das Büro ist in Göttingen."] and stand["vorschlaege"] == []
    goettingen = stand["firma"][0]["id"]
    assert wende_an(chef, [Aenderung(aktion="aendern", id=str(goettingen), bereich="firma", art="firma", text="Das Büro ist in Kassel.")])["firma"] == 1   # nur nebenbei gesagt: Vorschlag
    zaehler = wende_an(kollege, [Aenderung(aktion="aendern", id=str(goettingen), bereich="firma", art="firma", text="Das Büro ist in Erfurt.", herkunft="gesagt"),
                                 Aenderung(aktion="beenden", id=str(goettingen), bereich="firma", art="firma", text="", herkunft="gesagt")])
    assert zaehler["firma"] == 1 and zaehler["uebersprungen"] == 1                                               # wer nicht zur Leitung gehört, schlägt nur vor
    stand = ablage.liste(chef)
    assert [e["text"] for e in stand["firma"]] == ["Das Büro ist in Göttingen."] and sorted(v["text"] for v in stand["vorschlaege"]) == ["Das Büro ist in Erfurt.", "Das Büro ist in Kassel."]
    assert ablage.aendere(chef, stand["ich"][0]["id"], "Du machst einen Podcast, Start im Januar.", art="quatsch") and len(ablage.liste(chef)["ich"]) == 1   # unbekannte Art: nur bestätigt
