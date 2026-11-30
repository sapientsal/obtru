import asyncio

from fastapi.testclient import TestClient

from server.anbieter import tuer as anbieter
from server.angebote import abholen, marktpreis
from server.angebote.marktpreis import Inserat, Inserate
from server.app import app
from server.recherche import tuer as recherche
from tests.angebote.listen import posten

FAHRZEUGE = [{"marke": "Opel", "modell": "Corsa", "jahr": 2025, "km": 18000, "preis": 11300, "stueck": 44, "kraftstoff": "Benzin"},
             {"marke": "Opel", "modell": "Corsa", "jahr": 2025, "km": 22000, "preis": 11500, "stueck": 2},
             {"marke": "BYD", "modell": "Seal", "jahr": 2024, "km": 9000, "preis": 28000, "stueck": 3},
             {"marke": "", "modell": "x", "preis": 1, "stueck": 99}]


def test_gruppen_und_bewertung():
    g = marktpreis.gruppen(FAHRZEUGE)
    assert [(x["marke"], x["modell"], x["stueck"], x["listenpreis"], x["km"]) for x in g] == [
        ("Opel", "Corsa", 46, 11400, 20000), ("BYD", "Seal", 3, 28000, 9000)]
    assert marktpreis.frage_fuer(g[0]) == "Fahrzeug: Opel Corsa, Erstzulassung 2025, etwa 20.000 km, Benzin"
    inserate = [Inserat(preis=p) for p in (14000, 15400, 16900, 100)]
    assert marktpreis.bewerte(11400, inserate) == {"anzahl": 3, "von": 14000, "bis": 16900, "mitte": 15400, "abstand": -26,
                                                  "urteil": "deutlich unter Markt"}
    assert marktpreis.bewerte(15000, inserate)["urteil"] == "marktüblich"
    assert marktpreis.bewerte(11400, inserate[:2])["urteil"] == "zu wenige Vergleichsangebote"


def test_zusammenfassung():
    gruppen = [{"marke": "Opel", "modell": "Corsa", "abstand": -26}, {"marke": "BYD", "modell": "Seal", "abstand": 3},
               {"marke": "VW", "modell": "Golf", "abstand": None}]
    assert marktpreis.zusammenfassung("KW48", gruppen) == "„KW48“: 1 von 2 Modellen liegen unter dem Marktpreis, am deutlichsten Opel Corsa mit 26 % unter Markt."
    assert "zu wenige" in marktpreis.zusammenfassung("KW48", [gruppen[2]])


async def test_vergleich_als_agent_mit_bericht_und_mitteilung(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    nummer = await asyncio.to_thread(abholen.nimm_auf, chef, "KW48 Corsa.xlsx", posten(), "hochgeladen")
    gesucht, gemeldet, gesagt = [], [], []

    async def recherchiere(konto, auftrag, frage, hoechstens, wozu, max_tokens):
        gesucht.append(frage)
        return {"text": "Inserate: 14.000 €, 15.400 €, 16.900 €", "quellen": [{"url": "https://www.mobile.de/x", "titel": "mobile.de"}]}

    async def arbeite(auftrag, daten, form):
        return Inserate(inserate=[Inserat(preis=p, quelle="mobile.de") for p in (14000, 15400, 16900)]), {"modell": "claude-sonnet-5-5"}

    monkeypatch.setattr(recherche, "recherchiere", recherchiere)
    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    monkeypatch.setattr(marktpreis.mitteilungen, "melde", lambda *a: gemeldet.append(a[1:4]))
    ergebnis = await marktpreis.vergleiche(chef, nummer, gesagt.append)
    bericht = marktpreis.letzter(chef, nummer)
    assert bericht["status"] == "fertig" and bericht["ergebnis"]["hinweis"].startswith("Schätzung")
    assert all(g["mitte"] == 15400 and g["quellen"][0]["titel"] == "mobile.de" for g in bericht["ergebnis"]["gruppen"])
    assert gesucht and gemeldet[0][:2] == ("antworten", "Marktpreis-Vergleich fertig") and ergebnis["satz"] in gesagt[0]
    assert marktpreis.letzter(personen["nord_mitarbeiter"], nummer) is None


async def test_fehler_bleibt_am_bericht(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    nummer = await asyncio.to_thread(abholen.nimm_auf, chef, "KW48 Corsa.xlsx", posten(), "hochgeladen")

    async def kaputt(*a, **k):
        raise anbieter.AnbieterFehler("Websuche: weg")

    monkeypatch.setattr(recherche, "recherchiere", kaputt)
    gesagt = []
    marktpreis.starte(chef, nummer, gesagt.append)
    for _ in range(100):
        if gesagt:
            break
        await asyncio.sleep(0.02)
    assert "nicht geklappt" in gesagt[0] and marktpreis.letzter(chef, nummer)["status"] == "fehler"


def test_wege(personen, monkeypatch):
    chef, web = personen["nord_inhaber"], TestClient(app)
    nummer = abholen.nimm_auf(chef, "KW48 Corsa.xlsx", posten(), "hochgeladen")
    kopf = {"Authorization": f"Bearer {web.post('/anmelden', json={'email': 'inhaber@nord.test', 'passwort': 'ein-langes-passwort'}).json()['schluessel']}"}
    gestartet = []
    monkeypatch.setattr(marktpreis, "starte", lambda konto, liste_id, sprich=None: gestartet.append(liste_id))
    assert web.get(f"/angebote/{nummer}/marktpreise", headers=kopf).json() == {}
    assert web.post(f"/angebote/{nummer}/marktpreise", headers=kopf).json() == {"status": "laeuft"} and gestartet == [nummer]


async def test_zwischenstand_einzelfehler_und_nie_doppelt(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    nummer = await asyncio.to_thread(abholen.nimm_auf, chef, "KW48 Corsa.xlsx", posten(), "hochgeladen")
    gruppen = marktpreis.gruppen((await asyncio.to_thread(marktpreis.ablage.hole, chef, nummer))["fahrzeuge"])
    weiter, zwischen = asyncio.Event(), []
    aufrufe = []

    async def recherchiere(konto, auftrag, frage, *a):
        aufrufe.append(frage)
        if len(aufrufe) == 1:
            raise anbieter.AnbieterFehler("Websuche: Request timed out")
        if len(aufrufe) == 2:
            zwischen.append(marktpreis.letzter(chef, nummer))
            assert not marktpreis.starte(chef, nummer)                 # läuft schon: kein zweiter Vergleich
            await weiter.wait()
        return {"text": "x", "quellen": []}

    async def arbeite(auftrag, daten, form):
        return Inserate(inserate=[Inserat(preis=p) for p in (14000, 15400, 16900)]), {"modell": "claude-sonnet-5-5"}

    monkeypatch.setattr(recherche, "recherchiere", recherchiere)
    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    monkeypatch.setattr(marktpreis.mitteilungen, "melde", lambda *a: None)
    assert marktpreis.starte(chef, nummer)
    for _ in range(200):
        if zwischen:
            break
        await asyncio.sleep(0.02)
    stand = zwischen[0]
    assert stand["status"] == "laeuft" and stand["ergebnis"]["gesamt"] == len(gruppen) and len(stand["ergebnis"]["gruppen"]) == 1
    text = marktpreis.stand_text(stand)
    assert text.startswith("Läuft noch") and f"1 von {len(gruppen)} Modellen" in text and "nicht ermittelt" in text
    weiter.set()
    for _ in range(200):
        if marktpreis.letzter(chef, nummer)["status"] == "fertig":
            break
        await asyncio.sleep(0.02)
    fertig = marktpreis.letzter(chef, nummer)
    assert fertig["status"] == "fertig" and len(fertig["ergebnis"]["gruppen"]) == len(gruppen)
    assert "Marktpreis-Vergleiche" in marktpreis.als_text(chef) and "Fertig am" in marktpreis.als_text(chef)


def test_haengender_lauf_gilt_als_abgebrochen(personen):
    chef = personen["nord_inhaber"]
    nummer = abholen.nimm_auf(chef, "KW48 Corsa.xlsx", posten(), "hochgeladen")
    with marktpreis.firmen_verbindung(chef["firma_id"]) as verbindung:
        verbindung.execute("INSERT INTO angebot_marktvergleiche (firma_id, konto_id, liste_id, erstellt_am) VALUES (%s, %s, %s, now() - interval '2 hours')",
                           (chef["firma_id"], chef["id"], nummer))
    assert marktpreis.letzter(chef, nummer)["status"] == "fehler" and not marktpreis.laeuft(chef, nummer)
    assert marktpreis.als_text(personen["nord_mitarbeiter"]) == ""
