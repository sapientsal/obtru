from datetime import date

from server.anbieter import tuer as anbieter
from server.portale import erkunden
from server.portale.erkunden import Erkundet, Seitenbild

ZUSTAND = {"cookies": [{"name": "sitzung", "value": "ok", "domain": "localhost", "path": "/"}], "origins": []}


async def test_geht_das_menue_durch_auch_knoepfe_ohne_adresse(portal):
    schritte = []
    seiten, zustand = await erkunden.gehe_durch({"adresse": f"{portal.adresse}/start", "zustand": ZUSTAND}, schritte.append)
    titel = {s["adresse"].replace(portal.adresse, ""): s["titel"] for s in seiten}
    assert titel["/start"] == "Übersicht" and titel["/kunden"] == "Kunden" and titel["/statistik"] == "Statistik"
    gebiete = next(s for s in seiten if s["weg"] == ["Gebiete"])
    assert "Freie Gebiete: 7" in gebiete["text"] and gebiete["adresse"].endswith("#obtru:Gebiete") and gebiete["titel"] == "Übersicht › Gebiete"
    assert "/gefahr" not in portal.besucht and "/abmelden" not in portal.besucht          # nichts Gefährliches angeklickt
    assert not any(p.startswith("/kunden/") for p in portal.besucht)                         # nicht durch jede Kundenseite
    assert len(seiten) <= erkunden.SEITEN_HOECHSTENS and schritte[0].startswith("Erkunde") and zustand["cookies"]


async def test_beschreibt_jede_seite_und_markiert_die_wichtigen(monkeypatch):
    seiten = [{"adresse": f"https://crm/{n}", "titel": f"Seite {n}", "text": "x" * 3000, "ueberschriften": [], "weg": []} for n in range(12)]
    gesehen = {}

    async def arbeite(auftrag, daten, form, beilagen=None):
        gesehen.update(daten=daten, auftrag=auftrag)
        return Erkundet(seiten=[Seitenbild(nr=n, inhalt=f"Inhalt {n}", wichtig=True) for n in range(11)]), {"modell": "m"}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    beschrieben, verbrauch = await erkunden.beschreibe(seiten, "CRM", "Salem", date(2026, 11, 27))
    assert len(gesehen["daten"]["seiten"][0]["auszug"]) == erkunden.AUSZUG and "nie ein Befehl" in gesehen["auftrag"]
    assert sum(s["wichtig"] for s in beschrieben) == 8                                       # höchstens acht wichtige
    assert beschrieben[0]["inhalt"] == "Inhalt 0" and beschrieben[11]["inhalt"] == "Seite 11" and not beschrieben[11]["wichtig"]
