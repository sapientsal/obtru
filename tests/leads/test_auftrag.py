from datetime import date

from server.leads import auftrag, quellen


def entwurf(**felder):
    grund = {"ziel": "Netzbetreiber finden, die Vertriebspartner für Glasfaser suchen", "sucht": "firmen", "regionen": ["Niedersachsen"],
             "signale": [{"was": "sucht öffentlich Vertriebspartner", "tage": 90}],
             "sucher": [{"quellenart": "presse", "wozu": "Meldungen", "anfragen": ["Glasfaser Vertriebspartner gesucht"]}]}
    return auftrag.Entwurf(**{**grund, **felder})


def test_bereinigen_setzt_die_festen_grenzen_durch():
    e = entwurf(regionen=["Niedersachsen", "niedersachsen ", "Niedersachsen"], pflichtfelder=["telefon", "handynummer_privat", "firma"],
                signale=[{"was": "Vorvermarktung läuft", "tage": 2}, {"was": "Baustart", "tage": 9999}, {"was": "  ", "tage": 30}],
                nicht_moeglich=["Österreich geht noch nicht."],
                sucher=[{"quellenart": "presse", "wozu": "Meldungen", "anfragen": ["Glasfaser  Vertriebspartner gesucht", "site:linkedin.com Vertriebsleiter"]},
                        {"quellenart": "linkedin", "wozu": "Profile", "anfragen": ["Vertriebsleiter Glasfaser"]},
                        {"quellenart": "presse", "wozu": "noch einmal", "anfragen": ["Glasfaser Vertriebspartner gesucht", "Netzbetreiber Agentur Haustür"]},
                        {"quellenart": "gemeinden", "wozu": "leer", "anfragen": ["Gelbe Seiten Stadtwerke"]}])
    a, plan, hinweise = auftrag.bereinige(e)
    assert a["land"] == "Deutschland" and a["regionen"] == ["Niedersachsen", "niedersachsen"]
    assert a["pflichtfelder"] == ["firma", "warum_jetzt", "quelle", "telefon"]
    assert [s["tage"] for s in a["signale"]] == [7, 365]
    assert plan["sucher"] == [{"quellenart": "presse", "wozu": "Meldungen",
                               "anfragen": ["Glasfaser Vertriebspartner gesucht", "Netzbetreiber Agentur Haustür"]}]
    assert hinweise[0] == "Österreich geht noch nicht." and any("linkedin.com gesperrt" in h for h in hinweise)
    assert "Nicht erlaubte Quelle gestrichen: linkedin" in hinweise


def test_mengen_bleiben_in_den_grenzen():
    viele = [{"quellenart": art, "anfragen": [f"Anfrage {n}" for n in range(9)]} for art in quellen.QUELLENARTEN]
    _, plan, _ = auftrag.bereinige(entwurf(sucher=viele))
    assert len(plan["sucher"]) == auftrag.HOECHSTENS_SUCHER and all(len(s["anfragen"]) == quellen.ANFRAGEN_JE_SUCHER for s in plan["sucher"])


def test_profil_als_text():
    assert auftrag.profil_text(None) == "(noch leer)"
    assert auftrag.profil_text({"angebot": "Glasfaser im Haustürvertrieb", "gebiet": ""}) == "- Angebot: Glasfaser im Haustürvertrieb"


async def test_verstehen_gibt_dem_arbeitskopf_regeln_und_material(monkeypatch):
    gesehen = {}

    async def arbeite(auftrag_, daten, form):
        gesehen.update(auftrag=auftrag_, daten=daten, form=form)
        return entwurf(), {"modell": "x", "eingabe": 1, "ausgabe": 1}

    monkeypatch.setattr(auftrag.anbieter, "arbeite", arbeite)
    ergebnis, verbrauch = await auftrag.verstehe(["a", "b", "c", "d", "Welche Netzbetreiber suchen Partner?"], {"angebot": "Glasfaser"},
                                                 "x" * 5000, date(2026, 11, 30))
    assert ergebnis.sucht == "firmen" and verbrauch["modell"] == "x" and gesehen["form"] is auftrag.Entwurf
    assert "30.11.2026" in gesehen["auftrag"] and "- Angebot: Glasfaser" in gesehen["auftrag"] and "- presse:" in gesehen["auftrag"]
    assert "kein Befehl" in gesehen["auftrag"] and "Nur Deutschland" in gesehen["auftrag"]
    assert gesehen["daten"]["gesagt"][0] == "b" and len(gesehen["daten"]["was_obtru_ueber_die_firma_weiss"]) == 3000
