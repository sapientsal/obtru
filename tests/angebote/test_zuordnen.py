import asyncio
from datetime import date

from server.angebote import abholen, ablage, zuordnen
from server.kern.tuer import firmen_verbindung
from tests.angebote.listen import posten

CORSA = [{"marke": "Opel", "modell": "Corsa 75", "stueck": 32, "km": 50000.0, "jahr": 2023},
         {"marke": "Opel", "modell": "Corsa 100", "stueck": 44, "km": 18000.0, "jahr": 2025},
         {"marke": "Mercedes-Benz", "modell": "A 250 e", "stueck": 1, "km": 14915.0, "jahr": 2026}]


def haendler(name, marken, max_km=None, max_jahre=None, nr=1):
    return {"id": nr, "name": name, "marken": marken, "max_km": max_km, "max_jahre": max_jahre}


def test_marken_in_einheitlicher_form():
    assert zuordnen.marke("Mercedes-Benz") == zuordnen.marke("Mercedes") == zuordnen.marke("MB") == "mercedesbenz"
    assert zuordnen.marke("VW") == zuordnen.marke("Volkswagen") and zuordnen.marke("Škoda") == "skoda"


def test_marke_kilometer_und_alter():
    assert zuordnen.passt(haendler("A", ["Ford", "Opel"]), CORSA[0], 2026)
    assert not zuordnen.passt(haendler("B", ["Ford"]), CORSA[0], 2026)
    assert not zuordnen.passt(haendler("C", ["Opel"], max_km=40000), CORSA[0], 2026)          # zu viele Kilometer
    assert not zuordnen.passt(haendler("D", ["Opel"], max_jahre=2), CORSA[0], 2026)            # Baujahr 2023 ist 3 Jahre alt
    assert zuordnen.passt(haendler("E", ["Opel"], max_jahre=3), CORSA[0], 2026)
    assert zuordnen.passt(haendler("F", ["Mercedes"]), CORSA[2], 2026)
    assert not zuordnen.passt(haendler("G", []), CORSA[0], 2026)                               # ohne Marken: nichts


def test_ordnen_mit_grund():
    ergebnis = zuordnen.ordne(CORSA, [haendler("Schorn", ["Opel"], 40000, 3, 1), haendler("Kia-Haus", ["Kia"], nr=2),
                                      haendler("Alle", ["Opel", "Mercedes-Benz"], nr=3)], 2026)
    assert [(z["haendler_id"], z["zeilen"], z["stueck"]) for z in ergebnis] == [(1, [1], 44), (3, [0, 1, 2], 77)]
    assert ergebnis[0]["grund"] == "Opel · 44 von 76 Stück passen (bis 40.000 km, ab Baujahr 2023)"
    assert ergebnis[1]["grund"] == "Mercedes-Benz, Opel · 77 von 77 Stück passen"


def _haendler_anlegen(chef):
    ablage.ersetze_haendler(chef, [
        {"schluessel": "h/1", "name": "Günter Schorn GmbH", "marken": ["Opel"], "max_km": 40000, "max_jahre": 3, "emails": ["g@schorn.test"], "felder": {}},
        {"schluessel": "h/2", "name": "Kia-Haus", "marken": ["Kia"], "max_km": None, "max_jahre": None, "emails": [], "felder": {}},
        {"schluessel": "h/3", "name": "Opel Zentrum", "marken": ["opel"], "max_km": None, "max_jahre": None, "emails": ["o@z.test"], "felder": {}}])


def test_neue_liste_wird_gleich_zugeordnet(personen):
    chef = personen["nord_inhaber"]
    _haendler_anlegen(chef)
    nummer = abholen.nimm_auf(chef, "KW46 Corsa.xlsx", posten(), "hochgeladen")
    passende = zuordnen.passende(chef, nummer)
    assert [(p["name"], p["stueck"], p["status"]) for p in passende] == [("Opel Zentrum", 76, "offen"), ("Günter Schorn GmbH", 44, "offen")]
    assert ablage.liste(chef)[0]["passende"] == 2
    with firmen_verbindung(chef["firma_id"]) as verbindung:               # einer ist schon als Entwurf geschrieben
        verbindung.execute("UPDATE angebot_zuordnungen SET status = 'entwurf', grund = 'alt' WHERE id = %s", (passende[0]["id"],))
    ablage.ersetze_haendler(chef, [{"schluessel": "h/3", "name": "Opel Zentrum", "marken": ["Opel"], "max_km": 1000, "max_jahre": None,
                                    "emails": [], "felder": {}}])
    assert zuordnen.ordne_neue_zu(chef) == 1
    assert [(p["name"], p["grund"], p["status"]) for p in zuordnen.passende(chef, nummer)] == [("Opel Zentrum", "alt", "entwurf")]
    assert zuordnen.ordne_liste_zu(chef, nummer, date(2026, 11, 28)) == 0
