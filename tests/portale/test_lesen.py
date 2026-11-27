from datetime import date

import pytest

from server.anbieter import tuer as anbieter
from server.portale import anmelden, lesen
from server.portale.browser import PortalFehler
from tests.portale.hilfe import kopf


async def sitzung(portal):
    ergebnis = await anmelden.melde_an(f"{portal.adresse}/login", "salem@unfold.test", "richtig")
    return {"adresse": ergebnis["nach_dem_login"], "zustand": ergebnis["zustand"]}


async def test_findet_die_zahl_lernt_den_weg_und_passt_sich_an(portal, monkeypatch):
    aufrufe, schritte, karte, vergessen = [], [], {}, []
    monkeypatch.setattr(anbieter, "arbeite", kopf(aufrufe))

    def merke(adresse, titel, inhalt, ueberschriften, weg=None):
        karte[adresse] = {"adresse": adresse, "titel": titel, "inhalt": inhalt}

    angemeldet = await sitzung(portal)
    ergebnis = await lesen.beantworte(angemeldet, "Wie viele Verträge gestern?", "Salem", "CRM", [], date(2026, 11, 27), schritte.append, merke)
    assert ergebnis["antwort"] == "Gestern wurden 12 Verträge gemacht." and ergebnis["quelle"] == f"{portal.adresse}/statistik"
    assert len(aufrufe) == 2 and len(ergebnis["verbrauch"]) == 2 and ergebnis["bild"][:2] == b"\xff\xd8"
    assert schritte == ["Öffne CRM …", "Lese „Übersicht“ …", "Lese „Statistik“ …"]
    assert aufrufe[0]["frage"] == "Wie viele Verträge gestern?" and aufrufe[0]["seite"]["verweise"][2]["text"] == "Statistik"
    assert karte[f"{portal.adresse}/statistik"]["inhalt"] == "Verträge pro Tag und Woche"
    assert ergebnis["zustand"]["cookies"][0]["name"] == "sitzung"

    aufrufe.clear()                                       # beim zweiten Mal geht er direkt zur gelernten Seite
    ergebnis = await lesen.beantworte(angemeldet, "Und gestern?", "Salem", "CRM", list(karte.values()), date(2026, 11, 27), schritte.append, merke)
    assert ergebnis["antwort"].endswith("12 Verträge gemacht.") and len(aufrufe) == 2

    portal.version = 2                                    # ein Update: die Statistik heißt jetzt Auswertungen
    aufrufe.clear()
    ergebnis = await lesen.beantworte(angemeldet, "Verträge gestern?", "Salem", "CRM", list(karte.values()), date(2026, 11, 27), schritte.append,
                                      merke, vergessen.append)
    assert vergessen == [f"{portal.adresse}/statistik"] and "Neu suchen" in str(aufrufe[-1]["bisher"])
    assert ergebnis["quelle"] == f"{portal.adresse}/auswertung/vertraege" and "12" in ergebnis["antwort"]
    assert "/abmelden" not in portal.besucht


async def test_nicht_gefunden_und_abgemeldet(portal, monkeypatch):
    monkeypatch.setattr(anbieter, "arbeite", kopf([]))
    angemeldet = await sitzung(portal)
    portal.version = 3                                    # weder Statistik noch Auswertungen
    with pytest.raises(PortalFehler, match="nicht sicher gefunden"):
        await lesen.beantworte(angemeldet, "Verträge?", "Salem", "CRM", [], date(2026, 11, 27), lambda t: None, lambda *a: None)
    with pytest.raises(PortalFehler, match="neu sehen"):
        await lesen.beantworte({"adresse": f"{portal.adresse}/start", "zustand": None}, "Verträge?", "Salem", "CRM", [],
                               date(2026, 11, 27), lambda t: None, lambda *a: None)


async def test_was_der_kopf_nicht_findet_sagt_er(portal, monkeypatch):
    from server.portale.lesen import Schritt
    from tests.portale.hilfe import VERBRAUCH

    async def ratlos(auftrag, daten, form, beilagen=None):
        return Schritt(art="nicht_gefunden", antwort="Ich sehe nur Kunden."), VERBRAUCH

    monkeypatch.setattr(anbieter, "arbeite", ratlos)
    with pytest.raises(PortalFehler, match="nur Kunden"):
        await lesen.beantworte(await sitzung(portal), "Verträge?", "Salem", "CRM", [], date(2026, 11, 27), lambda t: None, lambda *a: None)
