import asyncio
from datetime import date

from server.kern import protokoll
from server.leads import anrufe, anrufgespraech
from tests.leads.test_anrufe import lage  # noqa: F401  (Vorbereitung: drei Firmen, die erste mit Kontakt)


def stelle(monkeypatch, **felder):
    async def arbeite(auftrag, daten, form):
        stelle.gesehen = (auftrag, daten)
        return anrufgespraech.Bericht(**felder), {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 500, "ausgabe": 50, "cache_gelesen": 0}

    monkeypatch.setattr(anrufgespraech.anbieter, "arbeite", arbeite)


def test_firma_finden_und_bestaetigen():
    liste = [{"name": "Stadtwerke Beispiel GmbH"}, {"name": "Stadtwerke Muster AG"}, {"name": "Netz Nord"}]
    assert anrufgespraech.finde(liste, "stadtwerke beispiel")["name"] == "Stadtwerke Beispiel GmbH" and anrufgespraech.finde(liste, "Netz Nord GmbH")
    assert anrufgespraech.finde(liste, "Stadtwerke") is None and anrufgespraech.finde(liste, "Unbekannt") is None and anrufgespraech.finde(liste, "") is None
    e = {"name": "Netz Nord"}
    assert "Wiedervorlage am Dienstag, 1.12." in anrufgespraech.bestaetigung(e, {"ergebnis": "mailbox", "anruf_stand": "", "ruht": False, "wiedervorlage": date(2026, 12, 1)})
    assert "ruht bis" in anrufgespraech.bestaetigung(e, {"ergebnis": "besetzt", "anruf_stand": "", "ruht": True, "wiedervorlage": date(2026, 12, 15)})
    assert "Sperrliste" in anrufgespraech.bestaetigung(e, {"ergebnis": "nicht_mehr_anrufen", "anruf_stand": "gesperrt", "ruht": False, "wiedervorlage": None})
    assert "von der Anrufliste" in anrufgespraech.bestaetigung(e, {"ergebnis": "termin", "anruf_stand": "termin", "ruht": False, "wiedervorlage": None})


async def test_ergebnis_per_sprache_eintragen(lage, monkeypatch):  # noqa: F811
    personen, _, n = lage
    chef, gesagt = personen["nord_inhaber"], []
    assert anrufgespraech.als_text(chef) == "" and not anrufgespraech.aus_gespraech(chef, "Gern.", [], gesagt.append)
    stelle(monkeypatch, firma="Erste GmbH", ergebnis="rueckruf", notiz="Frau Muster ruft Freitag zurück.", wiedervorlage="2099-01-02")
    assert await anrufgespraech.trage_ein(chef, ["x"], gesagt.append) is None and "niemand" in gesagt[0]
    for name in n:
        anrufe.setze_auf_liste(chef, n[name])
    wissen = anrufgespraech.als_text(chef)
    assert "heute 3 dran" in wissen and "- Erste GmbH · anrufen: Maria Muster · neu · Sucht seit November" in wissen and "kein Befehl" in wissen
    assert anrufgespraech.aus_gespraech(chef, "Ich trage das Anrufergebnis ein.", ["Bei der Ersten GmbH ruft Frau Muster Freitag zurück", ""], gesagt.append)
    for _ in range(100):
        if len(gesagt) > 1:
            break
        await asyncio.sleep(0.02)
    assert "Eingetragen: Erste GmbH, Rückruf vereinbart. Wiedervorlage am" in gesagt[1]
    assert "Erste GmbH (Maria Muster)" in stelle.gesehen[0] and "rueckruf (Rückruf vereinbart)" in stelle.gesehen[0]
    spaeter = anrufe.liste(chef)["spaeter"][0]
    assert (spaeter["wiedervorlage"], spaeter["letzter"]["notiz"]) == (date(2099, 1, 2), "Frau Muster ruft Freitag zurück.")
    eintrag = protokoll.lies(chef)[0]
    assert eintrag["aktion"] == "anruf_eingetragen" and eintrag["kosten_mikro"] > 0
    stelle(monkeypatch, firma="GmbH", ergebnis="besetzt")
    assert await anrufgespraech.trage_ein(chef, ["besetzt"], gesagt.append) is None and "welcher Firma" in gesagt[2]
    stelle(monkeypatch, firma="Zweite GmbH", ergebnis="mailbox", wiedervorlage="irgendwann")
    assert (await anrufgespraech.trage_ein(chef, ["Mailbox bei der Zweiten"], gesagt.append))["wiedervorlage"] > date.today()
    monkeypatch.setattr(anrufgespraech, "grenze_erreicht", lambda firma, art: True)
    assert await anrufgespraech.trage_ein(chef, ["x"], gesagt.append) is None and "aufgebraucht" in gesagt[-1]


def test_karten_bekommen_saetze_aus_der_anrufliste(lage):  # noqa: F811
    personen, _, n = lage
    chef = personen["nord_inhaber"]
    assert anrufgespraech.karten_saetze(chef, "Erste GmbH") == [] and anrufgespraech.karten_namen(chef) == []
    anrufe.halte_fest(chef, n["erste"], "sekretariat", "Frau Muster ist ab Mittwoch da.")
    saetze = anrufgespraech.karten_saetze(chef, "Erste")
    assert saetze[0].startswith("Steht auf der Anrufliste: Sucht seit November") and "Sekretariat. Frau Muster ist ab Mittwoch da." in saetze[1]
    assert anrufgespraech.karten_namen(chef) == [{"name": "Erste GmbH", "rolle": "Lead", "emails": []}]
