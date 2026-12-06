import asyncio

import pytest

from server.erweiterung import aufgaben, leitung, rueckfragen
from tests.erweiterung.test_leitung import chrome


@pytest.fixture
def ablauf(monkeypatch):
    """schritte.erledige, nachgestellt: meldet Plan und Schritt, stellt eine Rückfrage und endet mit dem vorbereiteten Ergebnis."""
    ende, gemeldet = [{"stand": "gelesen", "antwort": "312 Unterkünfte gefunden.", "steht_auf_der_seite": True, "schritte": []}], []

    async def erledige(konto, frage, adresse=None, vorher=None, handeln=False, frag=None, melde=None, nachtrag=None):
        assert handeln
        if isinstance(ende[0], Exception):
            raise ende[0]
        melde({"liest": "airbnb.de"})
        melde({"plan": ["Ort eintragen", "Suchen"]})
        antwort = await frag("ja", "Soll ich auf „Suchen“ klicken?", "airbnb.de")
        melde({"schritt": f"„Suchen“ angeklickt ({antwort})"})
        return ende[0]

    monkeypatch.setattr(aufgaben.schritte, "erledige", erledige)
    monkeypatch.setattr(aufgaben.mitteilungen, "melde", lambda *werte: gemeldet.append(werte[1:4]))
    aufgaben._stand.clear()
    return ende, gemeldet


async def warte_auf(bedingung):
    for _ in range(300):
        if bedingung():
            return
        await asyncio.sleep(0.01)
    raise AssertionError("darauf wurde vergeblich gewartet")


async def test_aufgabe_von_anfang_bis_ende(personen, ablauf):
    chef, (ende, gemeldet), gesagt, gezeigt = personen["nord_inhaber"], ablauf, [], []
    assert aufgaben.stand(chef) is None and aufgaben.starte(chef, "Such auf Airbnb") == "getrennt" and not aufgaben.stoppe(chef)

    async def sende(meldung):
        gezeigt.append(meldung)

    leitung.melde_an(chef["id"], "geraet", sende)
    try:
        assert aufgaben.starte(chef, "  Such auf   Airbnb nach Hamburg ", sag=gesagt.append) == "" and aufgaben.starte(chef, "Such auf Airbnb nach Hamburg bitte") == "laeuft"      # dieselbe Bitte noch einmal: läuft schon
        await warte_auf(lambda: rueckfragen.offene(chef))
        stand = aufgaben.stand(chef)
        assert stand["stand"] == "fragt" and stand["text"] == "Such auf Airbnb nach Hamburg" and stand["plan"] == ["Ort eintragen", "Suchen"]
        assert stand["rueckfrage"]["text"] == "Soll ich auf „Suchen“ klicken?" and stand["liest"] == "airbnb.de"
        await warte_auf(lambda: gesagt)
        assert "Soll ich auf „Suchen“ klicken?" in gesagt[0] and gemeldet[0][:2] == ("braucht_dich", "Obtru braucht dich im Browser")
        assert not aufgaben.antworte(personen["nord_mitarbeiter"], "ja") and aufgaben.antworte(chef, "ja", stand["rueckfrage"]["id"])
        await warte_auf(lambda: not aufgaben.laeuft(chef))
        stand = aufgaben.stand(chef)
        assert stand["stand"] == "fertig" and stand["erledigt"] and stand["antwort"] == "312 Unterkünfte gefunden." and stand["rueckfrage"] is None
        assert stand["schritte"] == ["„Suchen“ angeklickt (ja)"] and "312" in gesagt[1] and "zu Ende" in gesagt[1]
        await asyncio.sleep(0.02)
        assert gezeigt[0]["art"] == "stand" and gezeigt[-1]["aufgabe"]["stand"] == "fertig" and any(m["aufgabe"]["stand"] == "fragt" for m in gezeigt)
    finally:
        leitung.melde_ab(chef["id"], "geraet")


async def test_stoppen_und_pannen(personen, ablauf):
    chef, (ende, _) = personen["nord_inhaber"], ablauf
    _, nummer = chrome(chef)
    try:
        assert aufgaben.starte(chef, "Such auf Airbnb") == ""
        await warte_auf(lambda: rueckfragen.offene(chef))
        assert aufgaben.stoppe(chef)
        await warte_auf(lambda: not aufgaben.laeuft(chef))
        assert aufgaben.stand(chef)["stand"] == "gestoppt" and aufgaben.stand(chef)["antwort"] == "Angehalten." and rueckfragen.offene(chef) is None
        for panne, stand, wort in ((aufgaben.schritte.GrenzeErreicht("leer"), "grenze", "aufgebraucht"), (RuntimeError("kaputt"), "fehler", "nicht geklappt")):
            ende[0] = panne
            assert aufgaben.starte(chef, "Such auf Airbnb") == ""
            await warte_auf(lambda: not aufgaben.laeuft(chef))
            assert aufgaben.stand(chef)["stand"] == stand and wort in aufgaben.stand(chef)["antwort"] and not aufgaben.stand(chef)["erledigt"]
        ende[0] = {"stand": "abgesagt", "schritte": []}
        aufgaben.starte(chef, "Such auf Airbnb")
        await warte_auf(lambda: rueckfragen.offene(chef))
        aufgaben.antworte(chef, "nein")
        await warte_auf(lambda: not aufgaben.laeuft(chef))
        assert aufgaben.stand(chef)["stand"] == "abgesagt" and "nichts getan" in aufgaben.stand(chef)["antwort"]
    finally:
        leitung.melde_ab(chef["id"], nummer)


async def test_etwas_neues_ersetzt_die_wartende_aufgabe(personen, monkeypatch):
    """Entscheidung 046: Eine Aufgabe, die auf die Person wartet, weist Neues nicht ab. Die alte endet still, die neue beginnt."""
    chef, gesagt, gestartet = personen["nord_inhaber"], [], []
    warten = asyncio.Event()

    async def erledige(konto, text, adresse, vorher, handeln=False, frag=None, melde=None, nachtrag=None):
        gestartet.append(text)
        if len(gestartet) == 1:
            await warten.wait()                        # die erste Aufgabe hängt
        return {"stand": "gelesen", "antwort": f"Fertig: {text}", "steht_auf_der_seite": True, "schritte": []}

    async def sende(meldung):
        pass

    monkeypatch.setattr(aufgaben.schritte, "erledige", erledige)
    leitung.melde_an(chef["id"], "geraet", sende)
    try:
        assert aufgaben.starte(chef, "Geh auf Recruiting und dann auf Akquise", sag=gesagt.append) == ""
        await asyncio.sleep(0.01)
        assert aufgaben.starte(chef, "Öffne Booking und zeig mir meine Buchungen", "https://www.booking.com", sag=gesagt.append) == ""
        await warte_auf(lambda: not aufgaben.laeuft(chef))
        assert gestartet == ["Geh auf Recruiting und dann auf Akquise", "Öffne Booking und zeig mir meine Buchungen"]
        assert aufgaben.stand(chef)["antwort"] == "Fertig: Öffne Booking und zeig mir meine Buchungen"
        assert len(gesagt) == 1 and "Booking" in gesagt[0]                       # über die abgelöste Aufgabe sagt Obtru nichts mehr
    finally:
        leitung.melde_ab(chef["id"], "geraet")
    assert aufgaben.gleiche("Such auf Airbnb nach Hamburg", "such auf airbnb nach hamburg bitte") and not aufgaben.gleiche("Öffne Booking", "Geh ins CRM")


async def test_ein_zwischenruf_ergaenzt_die_laufende_aufgabe(personen, monkeypatch):
    """Aus dem Gespräch vom 03.12.2026: Jeder weitere Satz startete die Suche in den Mails von vorn."""
    chef, gestartet, bekommen = personen["nord_inhaber"], [], []
    warten = asyncio.Event()

    async def erledige(konto, text, adresse, vorher, handeln=False, frag=None, melde=None, nachtrag=None):
        gestartet.append(text)
        melde({"liest": "mail.google.com"})
        await warten.wait()
        bekommen.extend(nachtrag())
        return {"stand": "gelesen", "antwort": "Fertig.", "steht_auf_der_seite": True, "schritte": []}

    async def sende(meldung):
        pass

    monkeypatch.setattr(aufgaben.schritte, "erledige", erledige)
    leitung.melde_an(chef["id"], "geraet", sende)
    try:
        assert aufgaben.starte(chef, "Geh meine gesendeten Mails vom Oktober durch", "https://mail.google.com") == ""
        await asyncio.sleep(0.01)
        assert aufgaben.starte(chef, "Sieh auch Anfang Oktober nach und frag nicht mehr") == "ergaenzt"            # keine Website genannt
        assert aufgaben.starte(chef, "Nimm den 14. bis 29. Oktober", "https://mail.google.com/mail") == "ergaenzt"  # dieselbe Website
        assert gestartet == ["Geh meine gesendeten Mails vom Oktober durch"] and aufgaben.laeuft(chef)
        assert aufgaben.laufende(chef) == "Geh meine gesendeten Mails vom Oktober durch"
        warten.set()
        await warte_auf(lambda: not aufgaben.laeuft(chef))
        assert bekommen == ["Sieh auch Anfang Oktober nach und frag nicht mehr", "Nimm den 14. bis 29. Oktober"]
        assert aufgaben.nachtraege(chef) == [] and aufgaben.laufende(chef) == ""
    finally:
        leitung.melde_ab(chef["id"], "geraet")
