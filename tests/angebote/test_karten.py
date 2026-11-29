import asyncio

from server.angebote import abholen, ablage, entwerfen, karten
from server.kern.tuer import firmen_verbindung
from tests.angebote.listen import posten


def test_was_die_angebote_ueber_einen_haendler_wissen(personen):
    chef = personen["nord_inhaber"]
    assert karten.saetze(chef, "König") == []
    ablage.ersetze_haendler(chef, [
        {"schluessel": "h/1", "name": "Autohaus König GmbH", "marken": ["Opel"], "max_km": 50000, "max_jahre": 3, "emails": ["k@h.test"],
         "felder": {}, "ansprechpartner": "Peter König"},
        {"schluessel": "h/2", "name": "Opel Zentrum", "marken": [], "max_km": None, "max_jahre": None, "emails": [], "felder": {}}])
    abholen.nimm_auf(chef, "KW48 Corsa.xlsx", posten(), "hochgeladen")
    asyncio.run(entwerfen.erstelle(chef))
    with firmen_verbindung(chef["firma_id"]) as verbindung:
        verbindung.execute("UPDATE angebot_mails SET status = 'gesendet', gesendet_am = '2026-11-26 10:00+01'")
        verbindung.execute("INSERT INTO angebot_antworten (firma_id, konto_id, haendler_name, von, art, zusammenfassung, message_id, erhalten_am) "
                           "VALUES (%s, %s, 'Autohaus König GmbH', 'k@h.test', 'interessiert', 'Interessiert an 5× Corsa', '<1>', "
                           "'2026-11-27 09:00+01')", (chef["firma_id"], chef["id"]))
    saetze = karten.saetze(chef, "König")
    assert saetze[0] == "Händler, sucht Opel, bis 50.000 km, höchstens 3 Jahre alt."
    assert saetze[1] == "Ansprechpartner: Peter König." and saetze[2].startswith("Letzte Mail mit Listen am 26.11.2026")
    assert saetze[3] == "Letzte Antwort am 27.11.2026: Interessiert an 5× Corsa."
    assert karten.saetze(chef, "Opel")[0] == "Händler, sucht keine bestimmten Marken."
    assert [n["name"] for n in karten.namen(chef)] == ["Autohaus König GmbH", "Opel Zentrum"]
