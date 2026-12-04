from datetime import UTC, datetime

import pytest

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from server.anbindungen import verbindung
from server.kern import tresor
from server.post import ablage, abruf, gmailfach
from server.post.bewerten import Bewertung, Ergebnis


def roh(uid, ordner="eingang", **mehr):
    return {"uid": uid, "kennung": f"gmail:{ordner}:{uid}", "ordner": ordner, "faden": "1791", "message_id": f"<{uid}@mail.gmail.com>",
            "von_name": "Dirk", "von_email": "dirk@firma.test", "an": ["ich@gmail.com"], "betreff": f"Vertrag {uid}", "zeit": datetime.now(UTC),
            "text": "Hallo,\n\nanbei   der Entwurf.", "anhaenge": [{"name": "Vertrag.pdf", "typ": "application/pdf", "groesse": 5000}], "antwort_auf": "", **mehr}


@pytest.fixture
def gmail(personen, monkeypatch):
    """Gmail ist für den Inhaber verbunden. Das Lesen des Postfachs ist noch aus."""
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())
    chef, teile = personen["nord_inhaber"], {"mails": [roh("8"), roh("3", "gesendet")], "gesendet": [], "gefragt": []}
    verbindung.speichere(chef, "gmail", "", "ich@gmail.com", {"passwort": "geheim"})

    def neue_mails(adresse, passwort, seit, bekannte, hoechstens):
        teile["gefragt"].append((adresse, seit))
        if teile.get("kaputt"):
            raise anbieter.AnbieterFehler("Gmail: Anmeldung abgelehnt.")
        schon = bekannte([m["kennung"] for m in teile["mails"]])
        return [m for m in teile["mails"] if m["kennung"] not in schon]

    async def arbeite(auftrag, daten, form):
        return Ergebnis(mails=[Bewertung(nr=m["nr"], zusammenfassung="Schickt den Vertragsentwurf.", art="persoenlich", antwort_offen=True) for m in daten["mails"]]), {
            "modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 1000, "ausgabe": 100, "cache_gelesen": 0}

    def sende(adresse, passwort, nachricht, bcc=None):
        if teile.get("kaputt"):
            raise anbieter.AnbieterFehler("Gmail: Senden abgelehnt.")
        teile["gesendet"].append(nachricht)
        return nachricht["Message-ID"]

    monkeypatch.setattr(anbieter.gmail, "neue_mails", neue_mails)
    monkeypatch.setattr(anbieter.gmail, "sende", sende)
    monkeypatch.setattr(anbieter.gmail, "mail_text", lambda adresse, passwort, kennung: f"Text von {kennung}")
    monkeypatch.setattr(anbieter.gmail, "anhang_aus", lambda adresse, passwort, kennung, name: f"{kennung}/{name}".encode())
    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    return chef, teile


def test_form_und_erkennen():
    mail = gmailfach.als_mail(roh("8"))
    assert (mail["fremd_id"], mail["faden"], mail["vorschau"], mail["nachricht_id"]) == ("gmail:eingang:8", "1791", "Hallo, anbei der Entwurf.", "<8@mail.gmail.com>")
    assert mail["anhaenge"] == [{"fremd_id": "Vertrag.pdf", "name": "Vertrag.pdf", "typ": "application/pdf", "groesse": 5000}]
    assert gmailfach.ist("gmail:eingang:8") and not gmailfach.ist("AAMk-outlook") and not gmailfach.ist(None) and not gmailfach.ist("")
    assert gmailfach.betreff_fuer({"betreff": ""}, {"betreff": "Vertrag"}) == "Re: Vertrag" and gmailfach.betreff_fuer({"betreff": ""}, {"betreff": "AW: Vertrag"}) == "AW: Vertrag"
    assert gmailfach.betreff_fuer({"betreff": "Neu"}, None) == "Neu"


async def test_gelesen_wird_erst_wenn_die_person_es_einschaltet(gmail, personen):
    chef, teile = gmail
    fach = verbindung.postfaecher(chef)[0]
    assert await gmailfach.neue(chef, fach) == [] and not gmailfach.an(chef) and await abruf.rufe_ab(chef) is None and teile["gefragt"] == []
    assert verbindung.setze_postfach(chef, "gmail", True) and gmailfach.an(chef) and not gmailfach.an(personen["nord_mitarbeiter"])
    assert await abruf.rufe_ab(chef) == {"mails": 2, "termine": 0}
    gespeichert = ablage.neueste(chef)
    assert [(m["von_name"], m["zusammenfassung"], m["antwort_offen"], m["verbindung_id"]) for m in gespeichert] == [("Dirk", "Schickt den Vertragsentwurf.", True, fach["id"])]
    assert ablage.nach_fremd_id(chef, "gmail:eingang:8")["nachricht_id"] == "<8@mail.gmail.com>" and ablage.neueste_zeit(chef, fach["id"])
    assert await abruf.rufe_ab(chef) == {"mails": 0, "termine": 0}                    # nichts doppelt
    assert anbindungen.verbindungen(chef)["gmail"]["zuletzt_abgerufen_am"] is not None
    teile["kaputt"] = True
    with pytest.raises(anbieter.AnbieterFehler):
        await abruf.rufe_ab(chef)
    assert anbindungen.verbindungen(chef)["gmail"]["status"] == "fehler"
    assert ablage.loesche_postfach(chef, fach["id"], "gmail", True) == 2 and ablage.neueste(chef) == []


async def test_zwei_gmail_postfaecher_mit_denselben_nummern_bleiben_getrennt(gmail, personen, monkeypatch):
    """Entscheidung 044: Gmail zählt seine Mails je Postfach. Das weitere Postfach hängt deshalb ein Kürzel an die Kennung."""
    from tests.post.hilfe import verbinde
    chef, teile = gmail
    verbindung.setze_postfach(chef, "gmail", True)
    privat = verbinde(monkeypatch, chef, "gmail", "privat@gmail.com", fach="zwei", bezeichnung="Privat", privat=True, lesen=True)
    haupt = next(f for f in verbindung.postfaecher(chef) if f["fach"] == "")
    assert await abruf.rufe_ab(chef) == {"mails": 4, "termine": 0}                    # dieselben Nummern 8 und 3 aus beiden Postfächern
    assert sorted(a for a, _ in teile["gefragt"]) == ["ich@gmail.com", "privat@gmail.com"]
    kuerzel = "@" + privat["id"].hex[:8]
    assert ablage.nach_fremd_id(chef, "gmail:eingang:8")["verbindung_id"] == haupt["id"]
    assert ablage.nach_fremd_id(chef, "gmail:eingang:8" + kuerzel)["verbindung_id"] == privat["id"] and gmailfach.roh("gmail:eingang:8" + kuerzel) == "gmail:eingang:8"
    assert await abruf.rufe_ab(chef) == {"mails": 0, "termine": 0}                    # auch mit Kürzel nichts doppelt
    gesehen = []
    monkeypatch.setattr(anbieter.gmail, "mail_text", lambda adresse, passwort, kennung: gesehen.append((adresse, kennung)) or "Text")
    await gmailfach.mail_text(chef, "gmail:eingang:8" + kuerzel)
    await gmailfach.mail_text(chef, "gmail:eingang:8")
    assert gesehen == [("privat@gmail.com", "gmail:eingang:8"), ("ich@gmail.com", "gmail:eingang:8")]
    await gmailfach.sende(chef, {"bezug_fremd_id": "gmail:eingang:8" + kuerzel, "an": ["mama@privat.test"], "betreff": "", "text": "Hallo."}, None, privat)
    assert teile["gesendet"][-1]["From"] == "privat@gmail.com" and teile["gesendet"][-1]["In-Reply-To"] == "<8@mail.gmail.com>"


async def test_text_anhang_und_antwort_ueber_gmail(gmail):
    chef, teile = gmail
    verbindung.setze_postfach(chef, "gmail", True)
    await abruf.rufe_ab(chef)
    assert await gmailfach.mail_text(chef, "gmail:eingang:8") == "Text von gmail:eingang:8"
    assert await gmailfach.anhang_inhalt(chef, "gmail:eingang:8", "Vertrag.pdf") == b"gmail:eingang:8/Vertrag.pdf"
    entwurf = {"bezug_fremd_id": "gmail:eingang:8", "an": ["dirk@firma.test"], "betreff": "", "text": "Hallo Dirk,\n\npasst so."}
    await gmailfach.sende(chef, entwurf, [{"name": "Unterschrieben.pdf", "typ": "application/pdf", "daten": b"%PDF"}])
    nachricht = teile["gesendet"][0]
    assert (nachricht["To"], nachricht["Subject"], nachricht["In-Reply-To"], nachricht["From"]) == ("dirk@firma.test", "Re: Vertrag 8", "<8@mail.gmail.com>", "ich@gmail.com")
    assert [teil.get_filename() for teil in nachricht.iter_attachments()] == ["Unterschrieben.pdf"]
    await gmailfach.sende(chef, {"bezug_fremd_id": "", "an": ["neu@firma.test"], "betreff": "Angebot", "text": "Hallo."}, None)
    assert teile["gesendet"][1]["Subject"] == "Angebot" and teile["gesendet"][1]["In-Reply-To"] is None
    teile["kaputt"] = True
    with pytest.raises(anbieter.AnbieterFehler):
        await gmailfach.sende(chef, entwurf, None)
    verbindung.trenne(chef, "gmail")
    with pytest.raises(ValueError, match="nicht verbunden"):
        await gmailfach.mail_text(chef, "gmail:eingang:8")
