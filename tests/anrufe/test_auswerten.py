import asyncio

from server.anrufe import ablage, auswerten
from server.kern import protokoll, verbrauch
from server.meetings import ablage as meetings
from tests.anrufe.beispiel import MITSCHRIFT, URTEIL

VERBRAUCH = {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 3000, "ausgabe": 1500, "cache_gelesen": 0}


def test_kennzahlen_zaehlt_das_programm():
    zahlen = auswerten.kennzahlen(MITSCHRIFT, "Stimme 1", 95)
    assert zahlen["dauer_sekunden"] == 95 and zahlen["stimmen"] == 2 and zahlen["wortwechsel"] == 6 and zahlen["fragen"] == 4 and zahlen["fragen_des_kunden"] == 1
    assert 40 <= zahlen["redeanteil"] <= 60 and zahlen["laengster_monolog_woerter"] == 20
    ohne = auswerten.kennzahlen(MITSCHRIFT, "", 95)
    assert "redeanteil" not in ohne and ohne["woerter"] == zahlen["woerter"]                 # ohne sichere Zuordnung keine Zahlen über die Person
    assert "redeanteil" not in auswerten.kennzahlen(MITSCHRIFT[:1], "Stimme 1") and auswerten.kennzahlen([], "Stimme 1")["woerter"] == 0


def test_bereinigen_laesst_nur_belegtes_stehen():
    sauber = auswerten.bereinige(URTEIL, MITSCHRIFT)
    assert sauber["verkaeufer"] == "Stimme 1" and sauber["gesamt"] == 10 and sauber["bedarf"] == ["Vollständige Berichte"] and sauber["vorbereitung"] == ["Angebot für acht Leute"]
    assert [p["phase"] for p in sauber["phasen"]] == list(auswerten.PHASEN) and [p["note"] for p in sauber["phasen"]] == [4, 5, 0, 0, 5]
    assert sauber["einwaende"][0]["zitat"] == "Das ist mir zu teuer, ehrlich gesagt."                                   # Anführungszeichen weg, Wortlaut geprüft
    assert [k["zitat"] for k in sauber["kaufsignale"]] == ["Schicken Sie mir ein Angebot bis Freitag"]                  # das erfundene Zitat fällt weg
    assert sauber["staerken"][0]["zitat"].startswith("Was kostet es Sie heute") and sauber["verbesserungen"][0]["zitat"] == "" and sauber["verbesserungen"][0]["besser"]
    fremd = auswerten.bereinige(URTEIL.model_copy(update={"verkaeufer": "Stimme 9"}), MITSCHRIFT)
    assert fremd["verkaeufer"] == ""


async def test_anruf_wird_ausgewertet_und_gemeldet(personen, monkeypatch):
    chef, gesehen, gemeldet = personen["nord_inhaber"], [], []

    async def arbeite(auftrag, daten, form, beilagen=None, muehe="medium"):
        gesehen.append((daten, muehe))
        return URTEIL, VERBRAUCH

    monkeypatch.setattr(auswerten.anbieter, "arbeite", arbeite)
    monkeypatch.setattr(auswerten.mitteilungen, "melde", lambda konto, art, titel, text="", ziel="heute", kennung="": gemeldet.append((titel, text, kennung)))
    nummer = await asyncio.to_thread(meetings.lege_an, chef, "anruf", MITSCHRIFT, "bereit", 95)
    anruf = await asyncio.to_thread(meetings.hole, chef, nummer)
    assert await auswerten.werte_aus(chef, {**anruf, "art": "vor_ort"}) is None and gesehen == []                       # nur Anrufe
    assert await auswerten.werte_aus(chef, anruf) == "fertig"
    assert gesehen == [({"besitzer": "inhaber nord", "mitschrift": MITSCHRIFT}, "high")]
    stand = await asyncio.to_thread(ablage.hole, chef, nummer)
    assert stand["status"] == "fertig" and stand["auswertung"]["kundenart"]["typ"] == "preisfokus" and stand["kennzahlen"]["fragen"] == 4 and stand["kennzahlen"]["dauer_sekunden"] == 95
    assert gemeldet == [("Dein Anruf ist ausgewertet", "Herr Brandt: Sieh dir an, was gut lief und was besser geht.", f"anruf:{nummer}")]
    eintrag = (await asyncio.to_thread(protokoll.lies, chef))[0]
    assert (eintrag["modul"], eintrag["aktion"]) == ("anrufe", "ausgewertet") and eintrag["einzelheiten"]["gesamt"] == 10 and "Brandt" not in str(eintrag["einzelheiten"])
    assert verbrauch.stand(chef["firma_id"])["ki_aufrufe"]["wert"] == 1


async def test_zu_kurz_grenze_und_fehler(personen, monkeypatch):
    chef = personen["nord_inhaber"]

    async def kaputt(*angaben, **mehr):
        raise RuntimeError("Arbeitskopf weg")

    monkeypatch.setattr(auswerten.anbieter, "arbeite", kaputt)
    kurz = await asyncio.to_thread(meetings.lege_an, chef, "anruf", MITSCHRIFT[:1], "bereit")
    assert await auswerten.werte_aus(chef, await asyncio.to_thread(meetings.hole, chef, kurz)) == "zu_kurz"
    assert (await asyncio.to_thread(ablage.hole, chef, kurz))["status"] == "zu_kurz"
    nummer = await asyncio.to_thread(meetings.lege_an, chef, "anruf", MITSCHRIFT, "bereit")
    anruf = await asyncio.to_thread(meetings.hole, chef, nummer)
    assert await auswerten.werte_aus(chef, anruf) == "fehler"
    stand = await asyncio.to_thread(ablage.hole, chef, nummer)
    assert stand["status"] == "fehler" and "noch einmal" in stand["auswertung"]["fehler"]
    monkeypatch.setattr(auswerten, "grenze_erreicht", lambda firma, art: True)
    assert await auswerten.werte_aus(chef, anruf) == "fehler" and "aufgebraucht" in (await asyncio.to_thread(ablage.hole, chef, nummer))["auswertung"]["fehler"]
