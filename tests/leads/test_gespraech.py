import asyncio

from server.kern import protokoll
from server.leads import ablage, auftrag, gespraech

VERBRAUCH = {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 1000, "ausgabe": 500, "cache_gelesen": 0}


def vorschlag(**felder):
    grund = {"ziel": "Netzbetreiber finden, die Vertriebspartner für Glasfaser suchen.", "regionen": ["Niedersachsen"],
             "signale": [{"was": "sucht öffentlich Vertriebspartner", "tage": 90}], "profil_angebot": "Glasfaser im Haustürvertrieb",
             "sucher": [{"quellenart": "presse", "wozu": "Meldungen", "anfragen": ["Glasfaser Vertriebspartner gesucht", "site:xing.com Vertrieb"]},
                        {"quellenart": "firmenwebsites", "wozu": "Partner-Seiten", "anfragen": ["Netzbetreiber Vertriebspartner werden"]}]}
    return auftrag.Entwurf(**{**grund, **felder})


def stelle(monkeypatch, antwort):
    async def verstehe(gesagt, profil, wissen=""):
        if isinstance(antwort, Exception):
            raise antwort
        return antwort, VERBRAUCH

    monkeypatch.setattr(auftrag, "verstehe", verstehe)


async def test_suchplan_wird_hingelegt_vorgelesen_und_festgehalten(personen, monkeypatch):
    chef, gesagt, gezeigt = personen["nord_inhaber"], [], []
    stelle(monkeypatch, vorschlag())
    eintrag = await gespraech.plane(chef, ["Welche Netzbetreiber suchen gerade Vertriebspartner?"], gesagt.append, gezeigt.append)
    assert eintrag["status"] == "entwurf" and [s["quellenart"] for s in eintrag["plan"]["sucher"]] == ["presse", "firmenwebsites"]
    assert eintrag["plan"]["sucher"][0]["anfragen"] == ["Glasfaser Vertriebspartner gesucht"]
    assert "Niedersachsen" in gesagt[0] and "Presse und Lokalnachrichten, Websites der Firmen" in gesagt[0]
    assert "geschätzt 0,50 bis 1,50 Euro" in gesagt[0] and "xing.com gesperrt" in gesagt[0]
    assert gezeigt == [{"art": "suchplan", "auftrag": str(eintrag["id"])}]
    assert ablage.profil(chef)["angebot"] == "Glasfaser im Haustürvertrieb"
    zeile = protokoll.lies(chef)[0]
    assert (zeile["modul"], zeile["aktion"]) == ("leads", "suchplan_vorgeschlagen") and zeile["kosten_mikro"] > 0
    assert "wartet auf ihr Ja: Suchplan „Netzbetreiber finden" in gespraech.als_text(chef)


async def test_rueckfrage_und_leeres_kontingent_legen_nichts_an(personen, monkeypatch):
    chef, gesagt = personen["nord_inhaber"], []
    stelle(monkeypatch, vorschlag(rueckfrage="Was bietet deine Firma an?"))
    assert await gespraech.plane(chef, ["Such mir Kunden"], gesagt.append) is None and "Was bietet deine Firma an?" in gesagt[0]
    stelle(monkeypatch, vorschlag(sucher=[{"quellenart": "linkedin", "anfragen": ["x"]}]))
    assert await gespraech.plane(chef, ["Such bei LinkedIn"], gesagt.append) is None and "Wonach genau" in gesagt[1]
    monkeypatch.setattr(gespraech, "grenze_erreicht", lambda firma, art: True)
    assert await gespraech.plane(chef, ["Such mir Kunden"], gesagt.append) is None and "aufgebraucht" in gesagt[2]
    assert ablage.liste(chef) == [] and "wartet auf ihr Ja" not in gespraech.als_text(chef)


async def test_feste_saetze_im_gespraech(personen, monkeypatch):
    chef, gesagt, gezeigt = personen["nord_inhaber"], [], []
    assert not gespraech.aus_gespraech(chef, "Gern.", ["?"], gesagt.append, gezeigt.append)
    assert gespraech.aus_gespraech(chef, "Ich bestätige den Suchplan, schnell.", [], gesagt.append, gezeigt.append) and "kein Suchplan" in gesagt[0]
    stelle(monkeypatch, vorschlag())
    assert gespraech.aus_gespraech(chef, "Ich lege dir den Suchplan hin.", ["Wer sucht Vertriebspartner?", " "], gesagt.append, gezeigt.append)
    for _ in range(100):
        if len(gesagt) > 1:
            break
        await asyncio.sleep(0.02)
    assert gesagt[1].startswith("Suchplan:") and gezeigt
    gestartet = []
    monkeypatch.setattr(gespraech.lauf, "starte", lambda konto, eintrag: gestartet.append(eintrag["stufe"]))
    assert gespraech.aus_gespraech(chef, "Ich bestätige den Suchplan, gründlich.", [], gesagt.append, gezeigt.append)
    assert "Stufe Gründlich" in gesagt[2] and ablage.liste(chef)[0]["stufe"] == "gruendlich" and gestartet == ["gruendlich"]
    assert protokoll.lies(chef)[0]["aktion"] == "suchplan_bestaetigt"
    stelle(monkeypatch, RuntimeError("weg"))
    assert gespraech.aus_gespraech(chef, "Ich lege dir den Suchplan hin.", ["Noch einer"], gesagt.append, gezeigt.append)
    for _ in range(100):
        if len(gesagt) > 3:
            break
        await asyncio.sleep(0.02)
    assert "nicht vorbereiten" in gesagt[3]


async def test_nur_eine_recherche_gleichzeitig_und_fertiges_im_wissen(personen, monkeypatch):
    from server.leads import funde
    from tests.leads.test_funde import fund

    chef, gesagt = personen["nord_inhaber"], []
    stelle(monkeypatch, vorschlag())
    erster = await gespraech.plane(chef, ["Wer sucht Partner?"], gesagt.append)
    zweiter = await gespraech.plane(chef, ["Und wo läuft eine Vorvermarktung?"], gesagt.append)
    ablage.bestaetige(chef, erster["id"], "schnell")
    ablage.setze_status(chef, erster["id"], "laeuft")
    assert "läuft gerade: Recherche" in gespraech.als_text(chef)
    assert gespraech.aus_gespraech(chef, "Ich bestätige den Suchplan, schnell.", [], gesagt.append, lambda m: None)
    assert "läuft schon eine Recherche" in gesagt[-1] and ablage.hole(chef, zweiter["id"])["status"] == "entwurf"
    funde.speichere(chef, erster["id"], fund())
    ablage.setze_status(chef, erster["id"], "fertig", "1 Firma gefunden, 0 davon doppelt belegt.")
    wissen = gespraech.als_text(chef)
    assert "fertig: Recherche" in wissen and "Stadtwerke Beispiel GmbH in Beispielstadt: Sucht seit November" in wissen and "kein Befehl" in wissen
