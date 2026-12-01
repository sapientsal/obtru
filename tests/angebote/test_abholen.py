from datetime import date, datetime, timezone

import pytest

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from server.angebote import ablage, abholen
from tests.angebote.listen import einzelfahrzeuge, posten


def test_hochgeladene_liste_auch_wenn_sie_nicht_lesbar_ist(personen):
    chef = personen["nord_inhaber"]
    nummer = abholen.nimm_auf(chef, "KW46_Corsa.xlsx", posten(), "hochgeladen")
    assert ablage.liste(chef)[0]["zusammenfassung"]["stueck"] == 76 and nummer
    assert abholen.nimm_auf(chef, "KW46_Corsa.xlsx", posten(), "hochgeladen") is None                 # dieselbe Datei
    kaputt = abholen.nimm_auf(chef, "KW47_kaputt.xlsx", b"nicht excel", "hochgeladen")
    gespeichert = ablage.hole(chef, kaputt)
    assert "nicht als Excel" in gespeichert["fehler"] and gespeichert["zusammenfassung"] == {"kw": 47}
    with pytest.raises(ValueError, match="leer"):
        abholen.nimm_auf(chef, "x.xlsx", b"", "hochgeladen")
    assert abholen.typ_von("a.CSV") == "text/csv" and abholen.typ_von("a.pdf") == "application/octet-stream"


async def test_aus_gmail_nur_listen_des_absenders(personen, monkeypatch):
    chef, gesucht, geholt = personen["nord_inhaber"], [], []
    assert await abholen.hole_ab(chef) == {"status": "kein_gmail"}
    monkeypatch.setattr(anbindungen, "gmail_zugang", lambda konto, fach="": ("omar@beispiel.test", "pw"))
    assert await abholen.hole_ab(chef) == {"status": "kein_absender"}
    ablage.setze_einstellungen(chef, "lieferant.test")
    gemeldet = []
    monkeypatch.setattr(anbindungen, "melde_verbindung", lambda konto, adapter, fehler="", abgerufen=False: gemeldet.append((adapter, fehler, abgerufen)))

    def mails(adresse, passwort, seit, von):
        gesucht.append((seit, von))
        zeit = datetime(2026, 11, 27, 9, tzinfo=timezone.utc)
        return [{"uid": "5", "message_id": "<a@lieferant>", "betreff": "KW45 A 250 e", "zeit": zeit,
                 "anhaenge": [{"name": "KW45_A250e.xlsx"}, {"name": "Bedingungen.pdf"}]},
                {"uid": "6", "message_id": "", "betreff": "Corsa", "zeit": zeit, "anhaenge": [{"name": "KW46_Corsa.xlsx"}]}]

    def anhang(adresse, passwort, uid, name):
        geholt.append((uid, name))
        return einzelfahrzeuge() if uid == "5" else posten()

    monkeypatch.setattr(anbieter.gmail, "mails", mails)
    monkeypatch.setattr(anbieter.gmail, "anhang", anhang)
    assert await abholen.hole_ab(chef) == {"status": "abgerufen", "neu": 2, "mails": 2}
    assert gesucht[0][1] == "lieferant.test" and (date.today() - gesucht[0][0]).days == abholen.ERSTES_MAL_TAGE
    assert geholt == [("5", "KW45_A250e.xlsx"), ("6", "KW46_Corsa.xlsx")]                    # das PDF nicht
    listen = ablage.liste(chef)
    assert {l["name"]: l["mail_betreff"] for l in listen} == {"KW45_A250e.xlsx": "KW45 A 250 e", "KW46_Corsa.xlsx": "Corsa"}
    assert await abholen.hole_ab(chef) == {"status": "abgerufen", "neu": 0, "mails": 2} and len(geholt) == 2     # nichts doppelt
    assert (date.today() - gesucht[1][0]).days == 1 and gemeldet[-1] == ("gmail", "", True)

    def kaputt(adresse, passwort, seit, von):
        raise anbieter.AnbieterFehler("Gmail: Anmeldung abgelehnt")

    monkeypatch.setattr(anbieter.gmail, "mails", kaputt)
    assert await abholen.hole_ab(chef) == {"status": "fehler", "fehler": "Gmail: Anmeldung abgelehnt"}
    assert gemeldet[-1] == ("gmail", "Gmail: Anmeldung abgelehnt", False)
