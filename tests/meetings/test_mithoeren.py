import asyncio
import os
import time
import wave

import pytest
from fastapi.testclient import TestClient

from server.anbieter import tuer as anbieter
from server.anbieter.tuer import Mitschriftstueck
from server.app import app
from server.kern import protokoll
from server.meetings import ablage, hintergrund, mithoeren

TON = b"\x01\x00" * 16000          # eine Sekunde


class FalscherMitschreiber:
    modell = "nova-3"

    def __init__(self, stuecke):
        self.vorrat, self.gesendet, self.zu = list(stuecke), 0, asyncio.Event()

    async def verbinde(self): ...
    async def sende(self, ton): self.gesendet += len(ton)
    async def beende(self): self.zu.set()
    async def schliesse(self): self.zu.set()

    async def stuecke(self):
        for stueck in self.vorrat:
            yield stueck
        await self.zu.wait()


def test_aufnahme_ist_eine_wav_datei_und_laesst_sich_loeschen():
    aufnahme = mithoeren.Aufnahme()
    aufnahme.schreibe(TON)
    aufnahme.schreibe(TON)
    assert aufnahme.sekunden == 2.0
    aufnahme.schliesse()
    with wave.open(aufnahme.pfad) as datei:
        assert (datei.getframerate(), datei.getnchannels(), datei.getnframes()) == (16000, 1, 32000)
    aufnahme.loesche()
    aufnahme.loesche()                                   # zweimal schadet nicht
    assert not os.path.exists(aufnahme.pfad)


def test_mitschrift_fasst_gleiche_stimme_zusammen():
    assert mithoeren.als_mitschrift([(0, "Guten Morgen."), (0, "Los geht's."), (1, "Gern."), (0, "Gut.")]) == [
        {"wer": "Stimme 1", "text": "Guten Morgen. Los geht's."}, {"wer": "Stimme 2", "text": "Gern."}, {"wer": "Stimme 1", "text": "Gut."}]


@pytest.fixture
def aufbau(personen, monkeypatch):
    teile = {"live": [Mitschriftstueck(0, "Guten", False), Mitschriftstueck(0, "Guten Morgen.", True), Mitschriftstueck(0, "Ich schicke die Liste.", True)],
             "am_stueck": [Mitschriftstueck(0, "Guten Morgen.", True), Mitschriftstueck(1, "Ich schicke die Liste.", True)],
             "sortiert": [], "dateien": []}

    def baue(abtastrate):
        teile["mitschreiber"] = FalscherMitschreiber(teile["live"])
        return teile["mitschreiber"]

    async def schreibe_datei_mit(pfad):
        teile["dateien"].append((pfad, os.path.getsize(pfad)))
        teile["schritte"] = list(hintergrund._schritt.values())
        if teile["am_stueck"] is None:
            raise anbieter.AnbieterFehler("Deepgram 500")
        return teile["am_stueck"]

    async def sortiere_sicher(konto, meeting_id):
        teile["sortiert"].append(meeting_id)

    monkeypatch.setattr(anbieter, "baue_mitschreiber", baue)
    monkeypatch.setattr(anbieter, "schreibe_datei_mit", schreibe_datei_mit)
    monkeypatch.setattr(hintergrund, "sortiere_sicher", sortiere_sicher)
    return teile


async def lauf(konto, nachrichten):
    gemeldet, vorrat = [], list(nachrichten)

    async def empfange():
        await asyncio.sleep(0.01)
        return vorrat.pop(0) if vorrat else None

    async def melde(meldung):
        gemeldet.append(meldung)

    nummer = await mithoeren.hoere_mit(konto, empfange, melde)
    await asyncio.gather(*list(hintergrund._laufend))
    return nummer, gemeldet


async def test_mithoeren_zeigt_live_und_wertet_danach_am_stueck_aus(aufbau, personen):
    wer = personen["nord_inhaber"]
    nummer, gemeldet = await lauf(wer, [TON, TON, TON, {"art": "ende"}])
    assert gemeldet[0]["art"] == "bereit" or gemeldet[1]["art"] == "bereit"
    assert {"art": "zeile", "text": "Guten", "fertig": False} in gemeldet
    assert aufbau["mitschreiber"].gesendet == 3 * len(TON)
    meeting = await asyncio.to_thread(ablage.hole, wer, nummer)
    assert (meeting["art"], meeting["status"], meeting["dauer_sekunden"]) == ("vor_ort", "wird_sortiert", 3)
    # Die genauere Auswertung am Stück ersetzt die Live-Mitschrift: jetzt sind es zwei Stimmen.
    assert meeting["mitschrift"] == [{"wer": "Stimme 1", "text": "Guten Morgen."}, {"wer": "Stimme 2", "text": "Ich schicke die Liste."}]
    pfad, groesse = aufbau["dateien"][0]
    assert groesse == 3 * len(TON) + 44 and not os.path.exists(pfad)           # der Ton ist danach gelöscht
    assert aufbau["sortiert"] == [nummer]
    assert aufbau["schritte"] == ["stimmen"]                                    # währenddessen sichtbar als Arbeitsschritt
    eintrag = next(e for e in await asyncio.to_thread(protokoll.lies, wer) if e["aktion"] == "mitgehoert")
    assert eintrag["einzelheiten"]["minuten"] == 0.05 and eintrag["kosten_mikro"] > 0


async def test_scheitert_die_auswertung_bleibt_die_live_mitschrift_und_der_ton_wird_trotzdem_geloescht(aufbau, personen):
    wer = personen["nord_inhaber"]
    aufbau["am_stueck"] = None
    nummer, _ = await lauf(wer, [TON, TON])                                    # Verbindung reißt einfach ab
    meeting = await asyncio.to_thread(ablage.hole, wer, nummer)
    assert meeting["mitschrift"] == [{"wer": "Stimme 1", "text": "Guten Morgen. Ich schicke die Liste."}]
    assert not os.path.exists(aufbau["dateien"][0][0]) and aufbau["sortiert"] == [nummer]
    assert any(e["aktion"] == "ausgewertet" and e["ergebnis"] == "fehler" for e in await asyncio.to_thread(protokoll.lies, wer))


async def test_ohne_ton_entsteht_kein_meeting_und_stille_wird_nicht_sortiert(aufbau, personen):
    wer = personen["nord_inhaber"]
    nummer, _ = await lauf(wer, [{"art": "ende"}])
    assert nummer is None and await asyncio.to_thread(ablage.liste, wer) == [] and aufbau["dateien"] == []
    aufbau["live"], aufbau["am_stueck"] = [], []
    nummer, _ = await lauf(wer, [TON, TON, TON])
    meeting = await asyncio.to_thread(ablage.hole, wer, nummer)
    assert (meeting["status"], meeting["titel"], meeting["punkte"]) == ("bereit", "Meeting ohne Sprache", []) and aufbau["sortiert"] == []


def test_verbindung_meldet_an_und_liefert_das_meeting(aufbau, personen):
    web = TestClient(app)
    schluessel = web.post("/anmelden", json={"email": "inhaber@nord.test", "passwort": "ein-langes-passwort"}).json()["schluessel"]
    with web.websocket_connect("/meetings/mithoeren") as leitung:
        leitung.send_json({"schluessel": "erfunden"})
        assert leitung.receive_json() == {"art": "fehler", "text": "Nicht angemeldet"}
    with web.websocket_connect("/meetings/mithoeren") as leitung:
        leitung.send_json({"schluessel": schluessel})
        meldungen = [leitung.receive_json()]
        for _ in range(3):
            leitung.send_bytes(TON)
        leitung.send_json({"art": "ende"})
        while meldungen[-1]["art"] != "ende":
            meldungen.append(leitung.receive_json())
        ende = time.monotonic() + 3                  # die Auswertung läuft im Hintergrund weiter
        while not aufbau["sortiert"] and time.monotonic() < ende:
            time.sleep(0.02)
    bereit = next(m for m in meldungen if m["art"] == "bereit")
    assert meldungen[-1]["meeting"] == bereit["meeting"] and bereit["hoechstens_sekunden"] == 5400
    assert [str(n) for n in aufbau["sortiert"]] == [bereit["meeting"]]
    assert ablage.liste(personen["nord_inhaber"])[0]["art"] == "vor_ort"


def test_online_quelle_speichert_als_online_und_ausgeschaltete_quelle_wird_abgelehnt(aufbau, personen):
    from server.anbindungen import ablage as anbindungen

    web = TestClient(app)
    schluessel = web.post("/anmelden", json={"email": "inhaber@nord.test", "passwort": "ein-langes-passwort"}).json()["schluessel"]
    with web.websocket_connect("/meetings/mithoeren") as leitung:
        leitung.send_json({"schluessel": schluessel, "quelle": "rechner"})
        meldungen = [leitung.receive_json()]
        for _ in range(3):
            leitung.send_bytes(TON)
        leitung.send_json({"art": "ende"})
        while meldungen[-1]["art"] != "ende":
            meldungen.append(leitung.receive_json())
    assert ablage.liste(personen["nord_inhaber"])[0]["art"] == "online"
    anbindungen.schalte(personen["nord_inhaber"], "meeting_rechner_ton", False)
    for quelle in ("rechner", "erfunden"):
        with web.websocket_connect("/meetings/mithoeren") as leitung:
            leitung.send_json({"schluessel": schluessel, "quelle": quelle})
            assert leitung.receive_json() == {"art": "fehler", "text": "Dieser Weg ist für deine Firma nicht eingeschaltet"}
    assert web.get("/meetings", headers={"Authorization": f"Bearer {schluessel}"}).json()["quellen"] == ["vor_ort"]


def test_zwei_kanaele_aufnehmen_und_mischen():
    aufnahme = mithoeren.Aufnahme(kanaele=2)
    aufnahme.schreibe(TON)
    assert aufnahme.sekunden == 0.5
    aufnahme.schliesse()
    with wave.open(aufnahme.pfad) as datei:
        assert datei.getnchannels() == 2
    aufnahme.loesche()
    from array import array
    assert array("h", mithoeren.mische(array("h", [100, 300, -200, 0, 7]).tobytes()[:9])).tolist() == [200, -100]
    assert mithoeren.als_mitschrift([(0, "Hallo."), (1, "Tag."), (0, "Gut.")], "Salem") == [
        {"wer": "Salem", "text": "Hallo."}, {"wer": "Stimme 2", "text": "Tag."}, {"wer": "Salem", "text": "Gut."}]


async def test_getrennte_kanaele_die_eigene_stimme_ist_sicher(aufbau, personen, monkeypatch):
    wer, gerufen = personen["nord_inhaber"], []

    async def schreibe_datei_mit(pfad, getrennt=False):
        with wave.open(pfad) as datei:
            gerufen.append((getrennt, datei.getnchannels()))
        return aufbau["am_stueck"]

    async def melde(meldung): pass

    monkeypatch.setattr(anbieter, "schreibe_datei_mit", schreibe_datei_mit)
    vorrat = [TON, TON, TON, TON, TON, TON, {"art": "ende"}]

    async def empfange():
        await asyncio.sleep(0.01)
        return vorrat.pop(0) if vorrat else None

    nummer = await mithoeren.hoere_mit(wer, empfange, melde, "anruf", 2)
    await asyncio.gather(*list(hintergrund._laufend))
    assert gerufen == [(True, 2)] and aufbau["mitschreiber"].gesendet == 3 * len(TON)        # live hört einen gemischten Kanal
    meeting = await asyncio.to_thread(ablage.hole, wer, nummer)
    assert meeting["dauer_sekunden"] == 3 and [z["wer"] for z in meeting["mitschrift"]] == ["inhaber nord", "Stimme 2"]
