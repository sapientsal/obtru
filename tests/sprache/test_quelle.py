import asyncio
from datetime import UTC, datetime
from uuid import uuid4

from server.post import ablage as post_ablage
from server.sprache import quelle
from tests.post.hilfe import mail, verbinde


def test_auftragszeile_und_adresse_finden():
    laeuft = {"agent": "recherche", "aufgabe": "Leads: Netzbetreiber", "status": "laeuft", "schritt": "Sucht in Presse", "ergebnis": "", "fehler": "",
              "begonnen_am": datetime(2026, 12, 1, 23, 14, tzinfo=UTC), "beendet_am": None}
    assert quelle.auftragszeile(laeuft) == {"agent": "Recherche-Agent", "aufgabe": "Leads: Netzbetreiber", "stand": "läuft seit 00:14 Uhr", "einzelheit": "gerade: Sucht in Presse"}
    fertig = {**laeuft, "status": "fertig", "ergebnis": "6 Funde", "beendet_am": datetime(2026, 12, 1, 23, 20, tzinfo=UTC)}
    assert quelle.auftragszeile(fertig)["stand"] == "fertig am 02.12. um 00:20 Uhr" and quelle.auftragszeile(fertig)["einzelheit"] == "6 Funde"
    assert quelle.auftragszeile({**fertig, "status": "fehler", "fehler": "Abgebrochen"})["einzelheit"] == "Abgebrochen"
    kontakte = [{"name": "Tim Berger", "email": "tim@unfold.test"}, {"name": "Tim Wolf", "email": "wolf@firma.test"}, {"name": "", "email": "omar@2trde.test"}]
    assert [k["email"] for k in quelle.finde_adresse(kontakte, "Tim Berger")] == ["tim@unfold.test"] and len(quelle.finde_adresse(kontakte, "Tim")) == 2
    assert [k["email"] for k in quelle.finde_adresse(kontakte, "omar")] == ["omar@2trde.test"] and quelle.finde_adresse(kontakte, "") == [] and quelle.finde_adresse(kontakte, "Keller") == []


async def test_betrieb_liest_ueber_die_tueren_und_legt_entwuerfe_an(personen, monkeypatch):
    chef, gesetzt, entworfen = personen["nord_inhaber"], [], []
    eigene = quelle.Betrieb(chef, gesetzt.append)
    assert await eigene.postfach_lage() == [] and await eigene.suche_mails("", "", 30, "") == [] and await eigene.auftraege() == []
    assert "kein Postfach verbunden" in await eigene.entwirf("x", None, [], "Tim")
    fach = await asyncio.to_thread(verbinde, monkeypatch, chef)
    await asyncio.to_thread(post_ablage.speichere_mails, chef, [mail("o1", von_name="Omar Hassan", vor_tagen=1), mail("t1", von_name="Tim Berger", vor_tagen=2, von_email="tim@unfold.test")], fach["id"])
    assert [l["name"] for l in await eigene.postfach_lage()] == ["salem@unfold.test"]
    gefunden = await eigene.suche_mails("", "Omar", 30, "")
    assert [m["von_name"] for m in gefunden] == ["Omar Hassan"] and await eigene.termine(datetime(2026, 12, 2).date(), 7) == []
    monkeypatch.setattr(quelle.post, "entwirf", lambda konto, anlass, mail_id=None, an=None, an_name="": entworfen.append((anlass, mail_id, an, an_name)))
    assert (await eigene.entwirf("Zahlen kommen morgen", gefunden[0]["id"], [], "")).startswith("Der Entwurf wird geschrieben")
    assert (await eigene.entwirf("Preisliste", None, [], "Tim Berger")).startswith("Der Entwurf an Tim Berger wird geschrieben")
    assert entworfen == [("Zahlen kommen morgen", gefunden[0]["id"], [], ""), ("Preisliste", None, ["tim@unfold.test"], "Tim Berger")]
    assert "kenne ich keine Mail-Adresse" in await eigene.entwirf("x", None, [], "Frau Keller")

    def weg(konto, anlass, mail_id=None, an=None, an_name=""):
        raise LookupError("weg")

    monkeypatch.setattr(quelle.post, "entwirf", weg)
    assert await eigene.entwirf("x", uuid4(), [], "") == "Diese Mail gibt es nicht mehr."
    monkeypatch.setattr(quelle, "grenze_erreicht", lambda firma, art: True)
    assert "aufgebraucht" in await eigene.entwirf("x", None, ["a@b.de"], "")

    async def hole_alles(konto, setze):
        setze("frisches Wissen")
        return ["- neu"], ["post", "unbekannt"]

    monkeypatch.setattr(quelle.frisch, "hole_alles", hole_alles)
    assert await eigene.hole_neu() == (["- neu"], ["Postfach", "unbekannt"]) and gesetzt == ["frisches Wissen"]
    assert await eigene.lies_mail(uuid4()) is None


async def test_betrieb_gibt_websites_an_den_browser_agenten(personen, monkeypatch):
    gesehen = []
    monkeypatch.setattr(quelle.erweiterung, "starte_aufgabe", lambda konto, aufgabe, website, sprich: gesehen.append((aufgabe, website, sprich)) or "läuft")
    sprich = lambda text: None                                                     # noqa: E731
    assert await quelle.Betrieb(personen["nord_inhaber"], lambda text: None, sprich).im_chrome("Hol die Belege", "booking.com") == "läuft"
    assert gesehen == [("Hol die Belege", "booking.com", sprich)]


async def test_verwerfen_sagt_klar_was_geschah(personen, monkeypatch):
    from server.post import tuer as post
    from server.sprache import quelle
    klasse = next(wert for wert in vars(quelle).values() if isinstance(wert, type) and hasattr(wert, "verwirf_entwurf"))
    eigene = klasse.__new__(klasse)
    eigene.konto = personen["nord_inhaber"]
    monkeypatch.setattr(post, "verwirf_entwuerfe", lambda konto, an_name: {"Tim": ["Tim"], "alle": ["Tim", "Tim"]}.get(an_name, []))
    assert "kein eindeutiger" in await eigene.verwirf_entwurf("")
    assert await eigene.verwirf_entwurf("Tim") == "Verworfen: 1 Entwurf an Tim. Gesendet wurde nichts."
    assert (await eigene.verwirf_entwurf("alle")).startswith("Verworfen: 2 Entwürfe an Tim.")
