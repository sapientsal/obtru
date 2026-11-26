import uuid

import pytest

from server.kern import datenbank
from server.post import ablage, entwuerfe
from tests.post.hilfe import mail


def test_adressen_werden_geprueft():
    assert entwuerfe.gueltige_adressen([" Brandt@WOBCOM.test ", "kein-adresse", "brandt@wobcom.test", "a@b", "tim@unfold.test"]) == [
        "brandt@wobcom.test", "tim@unfold.test"]


def test_entwurf_anlegen_fertigstellen_aendern(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    nummer = entwuerfe.lege_an(chef, " Laufzeit passt ", None, ["brandt@wobcom.test", "unsinn"], "Herr Brandt")
    entwurf = entwuerfe.hole(chef, nummer)
    assert (entwurf["status"], entwurf["anlass"], entwurf["an"], entwurf["bezug_fremd_id"]) == ("wird_geschrieben", "Laufzeit passt", ["brandt@wobcom.test"], "")
    assert entwuerfe.hole(mitarbeiter, nummer) is None and entwuerfe.liste(mitarbeiter) == []
    assert not entwuerfe.aendere(chef, nummer, {"text": "zu früh"})                  # noch in Arbeit
    assert entwuerfe.ist_fertig(chef, nummer, "AW: Vertrag", "Hallo Herr Brandt,\npasst.", ["a"] * 9)
    assert not entwuerfe.ist_fertig(chef, nummer, "x", "y", [])                        # nur einmal
    entwurf = entwuerfe.hole(chef, nummer)
    assert (entwurf["status"], entwurf["entwurf_ki"], len(entwurf["offene_punkte"])) == ("offen", "Hallo Herr Brandt,\npasst.", 5)
    assert entwuerfe.aendere(chef, nummer, {"text": " Passt so. ", "an": ["tim@unfold.test"], "betreff": " AW:  Vertrag "})
    entwurf = entwuerfe.hole(chef, nummer)
    assert (entwurf["text"], entwurf["an"], entwurf["betreff"], entwurf["entwurf_ki"]) == ("Passt so.", ["tim@unfold.test"], "AW: Vertrag", "Hallo Herr Brandt,\npasst.")
    with pytest.raises(ValueError):
        entwuerfe.aendere(chef, nummer, {"text": "  "})
    assert not entwuerfe.aendere(mitarbeiter, nummer, {"text": "Gekapert"})


def test_was_vor_dem_senden_fehlt():
    basis = {"an": ["a@b.de"], "text": "Hallo", "betreff": "Hi", "bezug_fremd_id": ""}
    assert entwuerfe.bereit_zum_senden(basis) == ""
    assert "Adresse" in entwuerfe.bereit_zum_senden({**basis, "an": []})
    assert "Ergänzen" in entwuerfe.bereit_zum_senden({**basis, "text": "Die Laufzeit ist [Bitte ergänzen: Monate]."})
    assert "Betreff" in entwuerfe.bereit_zum_senden({**basis, "betreff": ""})
    assert entwuerfe.bereit_zum_senden({**basis, "betreff": "", "bezug_fremd_id": "m1"}) == ""      # eine Antwort hat ihren Betreff


def test_abschliessen_und_beantwortet(personen):
    chef = personen["nord_inhaber"]
    ablage.speichere_mails(chef, [mail("m1", faden="f1", vor_tagen=3, offen=True)])
    bezug = entwuerfe.bezugsmail(chef, ablage.warten_auf_mich(chef)[0]["id"])
    assert entwuerfe.bezugsmail(personen["nord_mitarbeiter"], bezug["id"]) is None
    gesendet = entwuerfe.lege_an(chef, "x", bezug, [bezug["von_email"]], bezug["von_name"])
    entwuerfe.ist_fertig(chef, gesendet, "AW", "Text", [])
    entwuerfe.schliesse_ab(chef, gesendet, "fehler", "Microsoft 503")
    assert (entwuerfe.hole(chef, gesendet)["status"], entwuerfe.hole(chef, gesendet)["fehler"]) == ("fehler", "Microsoft 503")
    entwuerfe.schliesse_ab(chef, gesendet, "gesendet")
    entwurf = entwuerfe.hole(chef, gesendet)
    assert entwurf["status"] == "gesendet" and entwurf["text"] == "" and entwurf["gesendet_am"] is not None and entwurf["bezug_fremd_id"] == "m1"
    entwuerfe.markiere_beantwortet(chef, bezug["id"])
    assert ablage.warten_auf_mich(chef) == [] and entwuerfe.liste(chef) == []
    weg = entwuerfe.lege_an(chef, "x", None, [], "")
    entwuerfe.schliesse_ab(chef, weg, "verworfen")
    assert entwuerfe.hole(chef, weg) is None
    entwuerfe.markiere_beantwortet(chef, None)
    entwuerfe.setze_freigabe(chef, gesendet, uuid.uuid4())
    with datenbank.system_verbindung() as roh:
        assert roh.execute("SELECT freigabe_id FROM post_entwuerfe WHERE id = %s", (gesendet,)).fetchone()["freigabe_id"] is not None


def test_kontakte_aus_dem_eigenen_postfach(personen):
    chef = personen["nord_inhaber"]
    ablage.speichere_mails(chef, [mail("e1"), mail("e2", art="rundschreiben", von_name="Newsletter"),
                                  mail("g1", "gesendet", an=["tim@unfold.test", "brandt@wobcom.test"])])
    kontakte = entwuerfe.kontakte(chef)
    assert {k["email"] for k in kontakte} == {"brandt@wobcom.test", "tim@unfold.test"}
    assert next(k for k in kontakte if k["email"] == "brandt@wobcom.test")["name"] == "Herr Brandt"
    assert entwuerfe.kontakte(personen["nord_mitarbeiter"]) == []
