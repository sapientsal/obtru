import asyncio
from datetime import datetime

import pytest

from server.agenten import ablage, plan
from server.anbieter import tuer as anbieter

VERBRAUCH = {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 800, "ausgabe": 120, "cache_gelesen": 0}


@pytest.fixture
def schritte(monkeypatch):
    getan = []
    monkeypatch.setattr(plan, "_arten", {})

    async def holen(konto, angaben, umgebung):
        getan.append(("holen", angaben))
        return "2 neue Listen, 18 Mails bereit"

    async def erinnern(konto, angaben, umgebung):
        getan.append(("erinnern", angaben))
        return f"Aufgabe für {angaben['wann']} angelegt"

    async def kaputt(konto, angaben, umgebung):
        raise ValueError("Zu „König“ finde ich keinen eindeutigen Entwurf")

    plan.registriere_schritt("listen_holen", "Listen holen", "", holen)
    plan.registriere_schritt("erinnern", "erinnern", "text, wann", erinnern)
    plan.registriere_schritt("haendler_weglassen", "weglassen", "haendler", kaputt)
    return getan


def test_ohne_schritte_kein_plan(monkeypatch):
    monkeypatch.setattr(plan, "_arten", {})
    assert plan.als_text({}) == "" and not plan.aus_gespraech({}, "Ich lege einen Plan an.", [], print, print)


def test_plan_zerlegen_vorlesen_abarbeiten(personen, schritte, monkeypatch):
    chef = personen["nord_inhaber"]
    erhalten = []

    async def arbeite(auftrag, daten, form, beilagen=None):
        erhalten.append((auftrag, daten))
        return form(schritte=[
            plan.Schritt(art="listen_holen", titel="Listen holen und Mails vorbereiten"),
            plan.Schritt(art="haendler_weglassen", titel="König weglassen", haendler="König"),
            plan.Schritt(art="senden", titel="Alles senden"),                                      # gibt es nicht: fällt weg
            plan.Schritt(art="erinnern", titel="Morgen an Händler ohne Antwort erinnern", text="Händler ohne Antwort nachfassen",
                         wann="2026-11-29")], nicht_moeglich=["Senden geht nur mit deinem Ja"]), VERBRAUCH

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    gesprochen = []
    gesagt = ["Hol die Listen, lass König weg, schick alles raus und erinner mich morgen an die ohne Antwort"]
    ergebnis = asyncio.run(plan.fuehre_aus(chef, gesagt, gesprochen.append, print))
    assert "- listen_holen: Listen holen" in erhalten[0][0] and erhalten[0][1] == {"gesagt": gesagt}
    assert [s["status"] for s in ergebnis["schritte"]] == ["fertig", "fehler", "fertig"]
    assert schritte[1] == ("erinnern", {"haendler": "", "wunsch": "", "text": "Händler ohne Antwort nachfassen", "wann": "2026-11-29"})
    assert "1. Listen holen und Mails vorbereiten; 2. König weglassen; 3. Morgen" in gesprochen[0] and "Nicht möglich: Senden" in gesprochen[0]
    assert "hat nicht geklappt (Zu „König“" in gesprochen[-1]
    gespeichert = ablage.plaene(chef)[0]
    assert gespeichert["status"] == "fertig" and gespeichert["auftrag"] == gesagt[0] and len(gespeichert["schritte"]) == 3


def test_nichts_brauchbares(personen, schritte, monkeypatch):
    async def arbeite(auftrag, daten, form, beilagen=None):
        return form(schritte=[], nicht_moeglich=["Kaffee kochen"]), VERBRAUCH

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    gesprochen = []
    assert asyncio.run(plan.fuehre_aus(personen["nord_inhaber"], ["Koch Kaffee"], gesprochen.append, print)) is None
    assert "Kaffee kochen" in gesprochen[0]


def test_erkennen_und_wissen(personen, schritte, monkeypatch):
    gestartet = []

    async def fuehre_aus(konto, gesagt, sprich, zeige):
        gestartet.append(gesagt)

    monkeypatch.setattr(plan, "fuehre_aus", fuehre_aus)

    async def ablauf():
        assert plan.aus_gespraech(personen["nord_inhaber"], "Ich lege einen Plan an. Moment.", ["a", " ", "b"], print, print)
        assert not plan.aus_gespraech(personen["nord_inhaber"], "Ich hole die Listen.", ["a"], print, print)
        await asyncio.sleep(0.05)

    asyncio.run(ablauf())
    assert gestartet == [["a", "b"]] and "„Ich lege einen Plan an.“" in plan.als_text({})
    assert plan.WOCHENTAGE[datetime(2026, 11, 28).weekday()] == "Samstag"
