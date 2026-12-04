from uuid import uuid4

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from server.post import ablage, gmailfach, suche
from tests.post.hilfe import mail, verbinde


def test_suchen_nach_absender_wort_zeitraum_und_ordner(personen, monkeypatch):
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    firma = verbinde(monkeypatch, chef, bezeichnung="Geschäftlich")
    privat = verbinde(monkeypatch, chef, email="salem@privat.test", fach="zwei", bezeichnung="Privat", privat=True)
    ablage.speichere_mails(chef, [
        mail("o1", vor_tagen=3, von_name="Omar Hassan", betreff="Zahlen November", zusammenfassung="Schickt die Zahlen vom November."),
        mail("o2", vor_tagen=20, von_name="Omar Hassan", betreff="Preisliste", zusammenfassung="Fragt nach der Preisliste."),
        mail("d1", vor_tagen=1, von_name="Dirk Hoffmann", betreff="Vertrag", zusammenfassung="Bittet um Prüfung des Vertragsentwurfs.", offen=True),
        mail("g1", "gesendet", vor_tagen=2, von_name="Salem", an=["omar@2trde.test"], betreff="AW: Zahlen", zusammenfassung="Du dankst für die Zahlen."),
    ], firma["id"])
    ablage.speichere_mails(chef, [mail("p1", vor_tagen=1, von_name="Mama", betreff="Sonntag", zusammenfassung="Fragt nach Sonntag.")], privat["id"])
    von_omar = suche.suche(chef, wer="Omar")
    assert [m["betreff"] for m in von_omar] == ["AW: Zahlen", "Zahlen November", "Preisliste"]          # auch die eigene Mail an ihn, neueste zuerst
    assert [m["betreff"] for m in suche.suche(chef, wer="omar", ordner="eingang", tage=7)] == ["Zahlen November"]
    assert [m["betreff"] for m in suche.suche(chef, worte="Vertrag Prüfung")] == ["Vertrag"] and suche.suche(chef, worte="Vertrag Urlaub") == []
    assert [m["betreff"] for m in suche.suche(chef, wer="hoffmann dirk")] == ["Vertrag"] and suche.suche(chef, wer="100%") == []
    alle = suche.suche(chef)
    assert len(alle) == 5 and alle[0]["zeit"] >= alle[-1]["zeit"]
    assert {m["betreff"]: (m["postfach"], m["privat"]) for m in alle}["Sonntag"] == ("Privat", True) and alle[1]["postfach"] == "Geschäftlich"
    assert suche.suche(kollege) == [] and len(suche.suche(chef, hoechstens=2)) == 2
    assert [l["name"] for l in suche.lage(chef)] == ["Geschäftlich", "Privat"] and suche.lage(chef)[1]["privat"] and suche.lage(kollege) == []
    anbindungen.melde_verbindung(chef, "outlook", "Anmeldung gilt nicht mehr", False, "zwei")
    assert suche.lage(chef)[1]["gestoert"] and "gilt nicht mehr" in suche.lage(chef)[1]["fehler"]


async def test_eine_mail_im_wortlaut_lesen(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    firma = verbinde(monkeypatch, chef)
    gmail = verbinde(monkeypatch, chef, "gmail", "ich@gmail.com", lesen=True)
    ablage.speichere_mails(chef, [mail("o1", von_name="Omar", betreff="Zahlen")], firma["id"])
    ablage.speichere_mails(chef, [mail("gmail:eingang:8", von_name="Dirk", betreff="Vertrag")], gmail["id"])
    gerufen = []

    async def zugang(konto, fach=""):
        return None if gerufen and gerufen[-1] == "weg" else "zu"

    async def mail_text(zugang, fremd_id, hoechstens_zeichen=6000):
        gerufen.append(fremd_id)
        if fremd_id == "kaputt":
            raise anbieter.AnbieterFehler("Microsoft 503")
        return "Hallo Salem, anbei die Zahlen. " + "x" * 9000

    async def gmail_text(konto, fremd_id):
        return "Text aus Gmail"

    monkeypatch.setattr(anbindungen, "outlook_zugang", zugang)
    monkeypatch.setattr(anbieter.microsoft, "mail_text", mail_text)
    monkeypatch.setattr(gmailfach, "mail_text", gmail_text)
    je = {m["betreff"]: m["id"] for m in suche.suche(chef)}
    gelesen = await suche.lies(chef, je["Zahlen"])
    assert gelesen["text"].startswith("Hallo Salem") and len(gelesen["text"]) == suche.TEXT_ZEICHEN and gelesen["von_name"] == "Omar" and gerufen == ["o1"]
    assert (await suche.lies(chef, je["Vertrag"]))["text"] == "Text aus Gmail"
    assert await suche.lies(chef, uuid4()) is None and await suche.lies(personen["nord_mitarbeiter"], je["Zahlen"]) is None
    gerufen.append("weg")
    assert (await suche.lies(chef, je["Zahlen"]))["text"] == ""                                      # ohne Zugang reicht die Zusammenfassung


def test_verbunden_ohne_lesen_wird_beim_namen_genannt(personen, monkeypatch):
    """Gmail ist verbunden, der Haken fürs Lesen fehlt: Das ist nicht „kein Postfach“."""
    chef = personen["nord_inhaber"]
    assert suche.ohne_lesen(chef) == []
    verbinde(monkeypatch, chef, adapter="gmail", email="omar@firma.test")
    assert suche.lage(chef) == [] and suche.ohne_lesen(chef) == ["omar@firma.test"]
    from server.anbindungen import verbindung
    verbindung.setze_postfach(chef, "gmail", True)
    assert suche.ohne_lesen(chef) == [] and len(suche.lage(chef)) == 1
