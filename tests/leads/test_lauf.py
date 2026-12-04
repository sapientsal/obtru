import asyncio

import pytest

from server.agenten import ablage as agenten_ablage
from server.agenten import stopp
from server.kern import protokoll
from server.leads import ablage, finder, funde, lauf
from server.recherche import tuer as recherche
from tests.leads.test_funde import fund, quelle

AUFTRAG = {"ziel": "Netzbetreiber finden, die Vertriebspartner suchen.", "sucht": "firmen", "land": "Deutschland", "regionen": [], "signale": [],
           "pflichtfelder": ["firma"], "ausschluesse": []}
PLAN = {"sucher": [{"quellenart": art, "wozu": "", "anfragen": ["x"]} for art in ("presse", "firmenwebsites", "gemeinden", "ausschreibungen")]}


@pytest.fixture
def gemeldet(monkeypatch):
    liste = []
    monkeypatch.setattr(lauf.mitteilungen, "melde", lambda konto, art, titel, text, ziel, kennung: liste.append((art, titel, text, ziel)))
    return liste


def bestaetigt(konto, stufe):
    eintrag = ablage.lege_an(konto, "Wer sucht Partner?", AUFTRAG, PLAN, [])
    return ablage.bestaetige(konto, eintrag["id"], stufe)


def test_ergebnis_in_einem_satz():
    belegt = {**fund(), "stufe": "belegt"}
    assert lauf.satz([belegt, {**fund(art="ort"), "stufe": "einfach"}]) == "1 Firma und 1 Ort gefunden, 1 davon doppelt belegt."
    assert lauf.satz([], 2) == "Nichts gefunden, das zum Auftrag passt und aktuell ist. 2 Stellen haben nicht geklappt."


async def test_schnell_sucht_drei_stellen_speichert_und_meldet(personen, monkeypatch, gemeldet):
    chef, gesucht = personen["nord_inhaber"], []

    async def suche(konto, auftrag, stelle, stufe, bekannt):
        gesucht.append((stelle["quellenart"], stufe, bekannt))
        if stelle["quellenart"] == "gemeinden":
            raise RuntimeError("Seite weg")
        return {"funde": [fund(name=f"Firma {stelle['quellenart']}", website=f"{stelle['quellenart']}.de"),
                          fund(quellen=[quelle(f"https://{stelle['quellenart']}.de/meldung")])], "verworfen": ["Alt GmbH: zu alt (01.10.2026)"], "kosten_mikro": 30_000}

    monkeypatch.setattr(finder, "suche", suche)
    eintrag = bestaetigt(chef, "schnell")
    assert await lauf.fuehre_aus(chef, eintrag) == "fertig"
    assert sorted(g[0] for g in gesucht) == ["firmenwebsites", "gemeinden", "presse"] and all(g[1:] == ("schnell", []) for g in gesucht)
    stand = ablage.hole(chef, eintrag["id"])
    assert stand["status"] == "fertig" and stand["kosten_mikro"] == 60_000
    assert stand["ergebnis"] == ("3 Firmen gefunden, 1 davon doppelt belegt. 2 aussortiert (zu alt, gesperrte Quelle oder "
                                 "unvollständig). 1 Stelle hat nicht geklappt.")
    assert funde.liste(chef, eintrag["id"])[0]["stufe"] == "belegt"                 # dieselbe Firma aus zwei Stellen: zusammengeführt
    assert gemeldet == [("antworten", "Lead-Recherche fertig", stand["ergebnis"], "leads")]
    letzter = agenten_ablage.laeufe(chef)[0]
    assert (letzter["agent"], letzter["status"], letzter["ergebnis"]) == ("recherche", "fertig", stand["ergebnis"])
    assert protokoll.lies(chef)[0]["aktion"] == "recherche_fertig"


async def test_gruendlich_macht_lueckenrunden_bis_kaum_neues_kommt(personen, monkeypatch, gemeldet):
    chef, runden = personen["nord_inhaber"], []

    async def suche(konto, auftrag, stelle, stufe, bekannt):
        if stelle["wozu"] == lauf.LUECKE:
            runden.append(sorted(bekannt))
            return {"funde": [fund(name="Noch eine", website="noch-eine.de")], "verworfen": [], "kosten_mikro": 0}
        return {"funde": [fund(name=f"Firma {stelle['quellenart']}", website=f"{stelle['quellenart']}.de")], "verworfen": [], "kosten_mikro": 0}

    monkeypatch.setattr(finder, "suche", suche)
    eintrag = bestaetigt(chef, "gruendlich")
    assert await lauf.fuehre_aus(chef, eintrag) == "fertig"
    assert len(runden) == 1 and len(runden[0]) == 4 and len(funde.liste(chef, eintrag["id"])) == 5      # nur 1 neu: keine zweite Runde


async def test_fehler_kontingent_und_stopp(personen, monkeypatch, gemeldet):
    chef, wie = personen["nord_inhaber"], {"fehler": RuntimeError("alles weg")}

    async def suche(konto, auftrag, stelle, stufe, bekannt):
        if wie["fehler"] is None:
            await asyncio.to_thread(funde.speichere, konto, eintrag["id"], fund())
            await asyncio.sleep(30)
        raise wie["fehler"]

    monkeypatch.setattr(finder, "suche", suche)
    eintrag = bestaetigt(chef, "schnell")
    assert await lauf.fuehre_aus(chef, eintrag) == "fehler" and "alles weg" in ablage.hole(chef, eintrag["id"])["ergebnis"]
    wie["fehler"] = recherche.GrenzeErreicht("leer")
    assert await lauf.fuehre_aus(chef, eintrag) == "fehler" and "aufgebraucht" in ablage.hole(chef, eintrag["id"])["ergebnis"]
    wie["fehler"] = None
    lauf.starte(chef, eintrag)
    for _ in range(200):
        if stopp.laufende(chef) and funde.liste(chef, eintrag["id"]):
            break
        await asyncio.sleep(0.02)
    assert ablage.laeuft(chef) and stopp.stoppe_alle(chef) == 1
    for _ in range(200):
        if not ablage.laeuft(chef):
            break
        await asyncio.sleep(0.02)
    stand = ablage.hole(chef, eintrag["id"])
    assert stand["status"] == "gestoppt" and stand["ergebnis"] == "Gestoppt. 1 Firma gefunden, 0 davon doppelt belegt."
    assert [g for g in gemeldet if g[0] != "fehler"] == [] and len(gemeldet) == 2      # die zwei Fehler meldet der Agent, das Stoppen nicht
    assert protokoll.lies(chef)[0]["aktion"] == "recherche_gestoppt"


async def test_kontakte_fuer_mehrere_firmen(personen, monkeypatch, gemeldet):
    chef = personen["nord_inhaber"]
    eintrag = bestaetigt(chef, "schnell")
    for name in ("Gute GmbH", "Leere GmbH", "Kaputte GmbH"):
        funde.speichere(chef, eintrag["id"], fund(name=name, website=f"{name.split()[0].lower()}.de"))
    funde.speichere(chef, eintrag["id"], fund(art="ort", name="Rosdorf", website=""))

    async def suche(konto, f, auftrag, profil):
        assert auftrag["ziel"] == AUFTRAG["ziel"] and funde.hole(chef, f["id"])["kontakt_stand"] == "laeuft"
        if f["name"].startswith("Kaputte"):
            raise RuntimeError("weg")
        return {"zentrale": "0551 3010" if f["name"].startswith("Gute") else "", "zentrale_geprueft": True, "gespraechseinstieg": "", "personen": [],
                "kosten_mikro": 100_000}

    monkeypatch.setattr(lauf.kontakt, "suche", suche)
    satz = await lauf.suche_kontakte(chef, funde.liste(chef), {eintrag["id"]: eintrag["auftrag"]})
    assert satz == "Kontakt für 1 von 3 Firmen gefunden. 1 hat nicht geklappt."
    assert {f["name"]: f["kontakt_stand"] for f in funde.liste(chef)} == {"Gute GmbH": "gefunden", "Leere GmbH": "nichts", "Kaputte GmbH": "fehler", "Rosdorf": ""}
    assert not ablage.laeuft(chef) and protokoll.lies(chef)[0]["aktion"] == "kontakte_gesucht"
