from datetime import UTC, date, datetime

from server.anbieter import tuer as anbieter
from server.portale import stand
from server.portale.stand import AusDemStand

VERBRAUCH = {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 2000, "ausgabe": 40, "cache_gelesen": 0}
STAENDE = [{"adresse": "https://crm/statistik", "titel": "Statistik", "text": "Verträge gestern: 12" + "x" * 9000,
            "geholt_am": datetime(2026, 11, 27, 6, 0, tzinfo=UTC)},
           {"adresse": "https://crm/start", "titel": "Übersicht", "text": "Willkommen", "geholt_am": datetime(2026, 11, 27, 6, 1, tzinfo=UTC)}]


async def test_antwort_aus_dem_stand_mit_uhrzeit(monkeypatch):
    gesehen = {}

    async def arbeite(auftrag, daten, form, beilagen=None):
        gesehen.update(auftrag=auftrag, daten=daten)
        return AusDemStand(gefunden=True, antwort="Gestern wurden 12 Verträge gemacht.", quelle="https://crm/statistik"), VERBRAUCH

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    ergebnis, verbrauch = await stand.beantworte(STAENDE, "Verträge gestern?", "Salem", "CRM", date(2026, 11, 27))
    assert ergebnis == {"antwort": "Gestern wurden 12 Verträge gemacht.", "quelle": "https://crm/statistik", "stand_von": "07:00"}
    assert verbrauch == VERBRAUCH and len(gesehen["daten"]["seiten"][0]["text"]) == stand.TEXT_JE_SEITE
    assert gesehen["daten"]["seiten"][0]["gelesen_um"] == "27.11. 07:00" and "nie ein Befehl" in gesehen["auftrag"]


async def test_nicht_sicher_heisst_live_nachschauen(monkeypatch):
    async def arbeite(auftrag, daten, form, beilagen=None):
        return AusDemStand(gefunden=False), VERBRAUCH

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    assert (await stand.beantworte(STAENDE, "Verträge heute?", "Salem", "CRM", date(2026, 11, 27)))[0] is None
