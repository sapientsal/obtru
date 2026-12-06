import asyncio

from fastapi.testclient import TestClient

from server.angebote import abholen, ablage, entwerfen, kennzahlen
from server.app import app
from server.kern.tuer import firmen_verbindung
from tests.angebote.listen import posten


def test_leer_solange_nichts_da_ist(personen):
    assert kennzahlen.woche(personen["nord_inhaber"]) == {"listen": 0, "gesendet": 0, "antworten": 0, "interessiert": 0, "genutzt": False}


def test_zaehlt_nur_die_letzten_sieben_tage_und_nur_die_eigenen(personen):
    chef = personen["nord_inhaber"]
    ablage.ersetze_haendler(chef, [
        {"schluessel": "h/1", "name": "Autohaus König", "marken": ["Opel"], "max_km": None, "max_jahre": None, "emails": ["k@h.test"], "felder": {}},
        {"schluessel": "h/2", "name": "Opel Zentrum", "marken": ["Opel"], "max_km": None, "max_jahre": None, "emails": ["z@h.test"], "felder": {}}])
    abholen.nimm_auf(chef, "KW46 Corsa.xlsx", posten(), "hochgeladen")
    asyncio.run(entwerfen.erstelle(chef))
    with firmen_verbindung(chef["firma_id"]) as verbindung:
        verbindung.execute("UPDATE angebot_mails SET status = 'gesendet', gesendet_am = now() - interval '1 day'")
        for nr, (art, tage) in enumerate([("interessiert", 1), ("interessiert", 1), ("abwesend", 1), ("frage", 2), ("interessiert", 9)]):
            verbindung.execute(
                "INSERT INTO angebot_antworten (firma_id, konto_id, haendler_name, von, art, message_id, erhalten_am) "
                "VALUES (%s, %s, 'König', %s, %s, %s, now() - make_interval(days => %s))",
                (chef["firma_id"], chef["id"], f"h{nr % 2}@h.test" if art == "interessiert" else "x@h.test", art, f"<{nr}@t>", tage))
    zahlen = kennzahlen.woche(chef)
    # Zwei interessierte Antworten von zwei Adressen, die von vor neun Tagen zählt nicht; abwesend ist keine Antwort.
    assert zahlen == {"listen": 1, "gesendet": 2, "antworten": 3, "interessiert": 2, "genutzt": True}
    assert kennzahlen.woche(personen["nord_mitarbeiter"])["genutzt"] is False


def test_weg(personen):
    with TestClient(app) as web:
        schluessel = web.post("/anmelden", json={"email": "inhaber@nord.test", "passwort": "ein-langes-passwort"}).json()["schluessel"]
        antwort = web.get("/angebote/kennzahlen", headers={"Authorization": f"Bearer {schluessel}"})
    assert antwort.status_code == 200
    assert antwort.json()["genutzt"] is False
