import asyncio

from server.angebote import abholen, ablage, briefing, entwerfen
from server.kern.tuer import firmen_verbindung
from tests.angebote.listen import posten


def test_listen_mails_und_antworten(personen):
    chef = personen["nord_inhaber"]
    assert briefing.briefing(chef) is None
    ablage.ersetze_haendler(chef, [{"schluessel": "h/1", "name": "Autohaus König", "marken": ["Opel"], "max_km": None, "max_jahre": None,
                                    "emails": ["k@h.test"], "felder": {}}])
    abholen.nimm_auf(chef, "KW48 Corsa.xlsx", posten(), "hochgeladen")
    asyncio.run(entwerfen.erstelle(chef))
    with firmen_verbindung(chef["firma_id"]) as verbindung:
        verbindung.execute("INSERT INTO angebot_antworten (firma_id, konto_id, haendler_name, von, art, message_id, erhalten_am) "
                           "VALUES (%s, %s, 'Autohaus König', 'k@h.test', 'interessiert', '<1@t>', now())", (chef["firma_id"], chef["id"]))
    teil = briefing.briefing(chef)
    assert teil.zeilen == ["1 neue Angebotsliste ist gekommen.", "1 Mail an einen Händler liegt bereit.", "Interesse gemeldet: Autohaus König."]
    assert teil.daten["mails_bereit"] == 1
