import asyncio

import pytest

from server.anbieter import tuer as anbieter
from server.anbindungen import verbindung
from server.kern import protokoll, tresor
from server.post import ablage, entwerfen, entwuerfe
from server.post.entwerfen import Bitte, Bitten
from tests.post.hilfe import mail

GESPRAECH = [{"role": "user", "content": "Schreib Brandt bitte, dass die Laufzeit passt."}, {"role": "assistant", "content": "Bereite ich vor."}]


@pytest.fixture
def verbunden(personen, monkeypatch):
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())
    chef = personen["nord_inhaber"]
    verbindung.speichere(chef, "outlook", "Salem", "salem@unfold.test", {"zugang": "zu", "erneuerung": "er", "laeuft_ab": 2e9})
    ablage.speichere_mails(chef, [mail("m1", faden="f1", vor_tagen=2, offen=True, betreff="Vertrag"),
                                  mail("s1", "gesendet", faden="f2", vor_tagen=4, offen=True, betreff="Preisliste", an=["tim@unfold.test"])])
    return chef


def test_empfaenger_kommen_aus_der_bezugsmail():
    eingang = {"ordner": "eingang", "von_email": "brandt@wobcom.test", "von_name": "Herr Brandt", "an": ["salem@unfold.test"]}
    gesendet = {"ordner": "gesendet", "von_email": "salem@unfold.test", "von_name": "Salem", "an": ["tim@unfold.test"]}
    assert entwerfen.empfaenger(eingang, "antwort") == (["brandt@wobcom.test"], "Herr Brandt")
    assert entwerfen.empfaenger(gesendet, "antwort") == (["tim@unfold.test"], "tim@unfold.test")     # Nachfassen geht an die damaligen Empfänger
    assert entwerfen.empfaenger(eingang, "nachfassen") == (["salem@unfold.test"], "salem@unfold.test")
    assert entwerfen.empfaenger(None, "antwort") == ([], "")


def test_vorbereiten_nimmt_den_bezug_und_kennt_keine_fremde_mail(verbunden, personen):
    mail_id = ablage.warten_auf_mich(verbunden)[0]["id"]
    nummer = entwerfen.bereite_vor(verbunden, "Laufzeit passt", mail_id)
    entwurf = entwuerfe.hole(verbunden, nummer)
    assert (entwurf["an"], entwurf["an_name"], entwurf["bezug_fremd_id"], entwurf["status"]) == (["brandt@wobcom.test"], "Herr Brandt", "m1", "wird_geschrieben")
    with pytest.raises(LookupError):
        entwerfen.bereite_vor(personen["nord_mitarbeiter"], "x", mail_id)
    neu = entwuerfe.hole(verbunden, entwerfen.bereite_vor(verbunden, "Hallo", None, ["tim@unfold.test"], "Tim"))
    assert (neu["an"], neu["an_name"], neu["bezug_fremd_id"]) == (["tim@unfold.test"], "Tim", "")


async def test_bitten_aus_dem_gespraech_werden_entwuerfe_ohne_erfundene_adressen(verbunden, monkeypatch):
    gesehen, gestartet = {}, []
    wartet = (await asyncio.to_thread(ablage.warten_auf_mich, verbunden))[0]["id"]
    er_wartet = (await asyncio.to_thread(ablage.ich_warte_auf, verbunden))[0]["id"]

    async def arbeite(auftrag, daten, form, beilagen=None):
        gesehen.update(auftrag=auftrag, daten=daten)
        return Bitten(bitten=[
            Bitte(art="antwort", mail_id=str(wartet), an_name="Brandt", anlass="Laufzeit passt."),
            Bitte(art="nachfassen", mail_id=str(er_wartet), an_name="Tim", anlass="Preisliste nachfragen."),
            Bitte(art="neu", an_email="erfunden@fremd.test", an_name="Frau Petersen", anlass="Termin bestätigen."),
            Bitte(art="antwort", mail_id="erfunden", an_name="Wer", anlass="x"),
        ]), {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 1000, "ausgabe": 100, "cache_gelesen": 0}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    monkeypatch.setattr(entwerfen, "starte_schreiben", lambda konto, nummer: gestartet.append(nummer))
    assert await entwerfen.erkenne_aus_gespraech(verbunden, GESPRAECH) == 3                     # höchstens drei
    daten = gesehen["daten"]
    assert daten["gespraech"][0]["wer"] == "Sprecher" and daten["wartet_auf_ihn"][0]["betreff"] == "Vertrag"
    assert daten["er_wartet"][0]["an"] == "tim@unfold.test" and {k["email"] for k in daten["kontakte"]} == {"brandt@wobcom.test", "tim@unfold.test"}
    angelegt = {e["anlass"]: e for e in await asyncio.to_thread(entwuerfe.liste, verbunden)}
    assert angelegt["Laufzeit passt."]["an"] == ["brandt@wobcom.test"] and angelegt["Preisliste nachfragen."]["an"] == ["tim@unfold.test"]
    assert angelegt["Termin bestätigen."]["an"] == [] and angelegt["Termin bestätigen."]["an_name"] == "Frau Petersen"   # keine erfundene Adresse
    assert len(gestartet) == 3
    assert (await asyncio.to_thread(protokoll.lies, verbunden))[0]["aktion"] == "erkannt"


async def test_ohne_postfach_oder_ohne_aussage_kein_aufruf(personen, verbunden, monkeypatch):
    async def arbeite(auftrag, daten, form, beilagen=None):
        raise AssertionError("darf nicht aufgerufen werden")

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    assert await entwerfen.erkenne_aus_gespraech(personen["nord_mitarbeiter"], GESPRAECH) == 0
    assert await entwerfen.erkenne_aus_gespraech(verbunden, [{"role": "assistant", "content": "Hallo"}]) == 0


async def test_schreiben_im_hintergrund_stellt_zur_freigabe(verbunden, monkeypatch):
    gesehen = []

    async def schreibe(konto, nummer, heute):
        return True

    monkeypatch.setattr(entwerfen.schreiben, "schreibe", schreibe)
    monkeypatch.setattr(entwerfen.senden, "beantrage", lambda konto, nummer: gesehen.append(nummer))
    nummer = await asyncio.to_thread(entwerfen.bereite_vor, verbunden, "x", None, ["tim@unfold.test"], "Tim")
    await entwerfen.starte_schreiben(verbunden, nummer)
    assert gesehen == [nummer]

    async def kaputt(konto, nummer, heute):
        raise RuntimeError("Arbeitskopf nicht erreichbar")

    monkeypatch.setattr(entwerfen.schreiben, "schreibe", kaputt)
    await entwerfen.starte_schreiben(verbunden, nummer)                                       # der Fehler hält nichts auf
    assert any(e["ergebnis"] == "fehler" for e in await asyncio.to_thread(protokoll.lies, verbunden))


async def test_im_blick_aus_dem_gespraech(verbunden, monkeypatch):
    beobachtet, gestartet = [], []
    er_wartet = (await asyncio.to_thread(ablage.ich_warte_auf, verbunden))[0]["id"]
    wartet = (await asyncio.to_thread(ablage.warten_auf_mich, verbunden))[0]["id"]

    async def arbeite(auftrag, daten, form, beilagen=None):
        return Bitten(bitten=[
            Bitte(art="im_blick", mail_id=str(er_wartet), an_name="Tim", frist_tage=2),
            Bitte(art="im_blick", mail_id=str(wartet), an_name="Brandt"),                  # eine eingegangene Mail: nicht erlaubt
            Bitte(art="antwort", mail_id=str(wartet), an_name="Brandt", anlass="Passt.", im_blick=True),
        ]), {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 10, "ausgabe": 10, "cache_gelesen": 0}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    monkeypatch.setattr(entwerfen, "beobachte", lambda konto, mail_id, frist: beobachtet.append((mail_id, frist)))
    monkeypatch.setattr(entwerfen, "starte_schreiben", lambda konto, nummer: gestartet.append(nummer))
    assert await entwerfen.erkenne_aus_gespraech(verbunden, GESPRAECH) == 1
    assert beobachtet == [(er_wartet, 2)]
    entwurf = (await asyncio.to_thread(entwuerfe.liste, verbunden))[0]
    assert entwurf["im_blick"] is True and len(gestartet) == 1


def test_ein_neuer_entwurf_an_denselben_empfaenger_ersetzt_den_bisherigen(personen, monkeypatch):
    from server.post import entwuerfe as ablage_entwuerfe
    from server.post import entwerfen, geplant, tuer
    from tests.post.hilfe import verbinde
    from datetime import UTC, datetime, timedelta
    chef = personen["nord_inhaber"]
    verbinde(monkeypatch, chef)
    monkeypatch.setattr(entwerfen, "starte_schreiben", lambda konto, nummer: None)
    erster = tuer.entwirf(chef, "Zahlen vom November", None, ["tim@unfold.test"], "Tim")
    andere = tuer.entwirf(chef, "Termin", None, ["omar@unfold.test"], "Omar")
    zweiter = tuer.entwirf(chef, "Zahlen vom November, bis Freitag", None, ["tim@unfold.test"], "Tim")
    assert {e["id"] for e in ablage_entwuerfe.liste(chef)} == {andere, zweiter} and erster != zweiter
    ablage_entwuerfe.ist_fertig(chef, zweiter, "Zahlen", "Hallo Tim", [])
    geplant.plane(chef, zweiter, datetime.now(UTC) + timedelta(hours=2))
    dritter = tuer.entwirf(chef, "Noch etwas", None, [], "tim")                   # was schon mit Zeitpunkt freigegeben ist, bleibt
    assert {e["id"] for e in ablage_entwuerfe.liste(chef)} == {andere, zweiter, dritter}


def test_verwerfen_auf_wunsch_nur_wenn_klar_ist_welcher(personen, monkeypatch):
    from server.post import entwuerfe as ablage_entwuerfe
    from server.post import entwerfen, tuer
    chef = personen["nord_inhaber"]
    monkeypatch.setattr(entwerfen, "starte_schreiben", lambda konto, nummer: None)
    tuer.entwirf(chef, "a", None, ["tim@unfold.test"], "Tim Berger")
    tuer.entwirf(chef, "b", None, ["omar@unfold.test"], "Omar")
    assert tuer.verwirf_entwuerfe(chef) == [] and tuer.verwirf_entwuerfe(chef, "Jonas") == []
    assert tuer.verwirf_entwuerfe(personen["sued_inhaber"], "Tim") == []
    assert tuer.verwirf_entwuerfe(chef, "tim") == ["Tim Berger"]
    assert tuer.verwirf_entwuerfe(chef) == ["Omar"] and ablage_entwuerfe.liste(chef) == []
