import pytest

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from server.freigaben import ablage as freigaben
from server.gedaechtnis import tuer as gedaechtnis
from server.post import ablage, dateien, entwuerfe, senden
from tests.post.hilfe import mail, verbinde


@pytest.fixture
def postfach(personen, mit_vorlage, monkeypatch):
    teile = {"gesendet": [], "zugang": "zu", "kaputt": False}
    teile["fach"] = verbinde(monkeypatch, personen["nord_inhaber"])

    async def zugang(konto, fach=""):
        return teile["zugang"]

    async def antworte(zugang, fremd_id, an, text, dateien=None):
        if teile["kaputt"]:
            raise anbieter.AnbieterFehler("Microsoft 503")
        teile["gesendet"].append(("antwort", fremd_id, an, text))
        teile["dateien"] = dateien

    async def sende_neu(zugang, an, betreff, text, dateien=None):
        teile["gesendet"].append(("neu", betreff, an, text))
        teile["dateien"] = dateien

    monkeypatch.setattr(anbindungen, "outlook_zugang", zugang)
    monkeypatch.setattr(anbieter.microsoft, "antworte", antworte)
    monkeypatch.setattr(anbieter.microsoft, "sende_neu", sende_neu)
    return teile


def fertiger_entwurf(konto, bezug=None, an=("brandt@wobcom.test",), text="Hallo Herr Brandt,\npasst.\nSalem", betreff="AW: Vertrag"):
    nummer = entwuerfe.lege_an(konto, "Laufzeit passt", bezug, list(an), "Herr Brandt")
    entwuerfe.ist_fertig(konto, nummer, betreff, text, [])
    senden.beantrage(konto, nummer)
    return nummer


def test_nichts_geht_ohne_freigabe_hinaus_und_mit_ja_genau_einmal(personen, postfach):
    chef = personen["nord_inhaber"]
    ablage.speichere_mails(chef, [mail("m1", faden="f1", vor_tagen=2, offen=True)])
    bezug = entwuerfe.bezugsmail(chef, ablage.warten_auf_mich(chef)[0]["id"])
    nummer = fertiger_entwurf(chef, bezug)
    offene = freigaben.liste(chef)
    assert [(f["werkzeug"], f["titel"]) for f in offene] == [("mail_senden", "Mail an Herr Brandt: „AW: Vertrag“")]
    assert "passt" not in str(offene[0]["eingabe"])                                    # der Text steht nicht in der Freigabe
    assert postfach["gesendet"] == []                                                   # beantragt heißt noch nicht gesendet
    entwuerfe.aendere(chef, nummer, {"text": "Hallo Herr Brandt,\npasst so. Danke!\nSalem"})
    ergebnis = senden.gib_frei(chef, nummer)
    assert ergebnis["status"] == "gesendet" and ergebnis["korrigiert"] is True and ergebnis["fassung"].endswith("Danke!\nSalem")
    assert postfach["gesendet"] == [("antwort", "m1", ["brandt@wobcom.test"], "Hallo Herr Brandt,\npasst so. Danke!\nSalem")]
    assert entwuerfe.hole(chef, nummer)["text"] == "" and ablage.warten_auf_mich(chef) == []
    assert freigaben.liste(chef) == [] and freigaben.liste(chef, nur_offene=False)[0]["status"] == "ausgefuehrt"
    with pytest.raises(LookupError):
        senden.gib_frei(chef, nummer)
    assert len(postfach["gesendet"]) == 1


def test_ohne_bezug_geht_eine_neue_mail_hinaus(personen, postfach):
    chef = personen["nord_inhaber"]
    nummer = fertiger_entwurf(chef, an=["tim@unfold.test"], betreff="Preisliste")
    assert senden.gib_frei(chef, nummer)["status"] == "gesendet"
    assert postfach["gesendet"] == [("neu", "Preisliste", ["tim@unfold.test"], "Hallo Herr Brandt,\npasst.\nSalem")]


def test_fehler_beim_senden_bleibt_am_entwurf(personen, postfach):
    chef = personen["nord_inhaber"]
    ablage.speichere_mails(chef, [mail("m1", faden="f1", vor_tagen=2, offen=True)])
    nummer = fertiger_entwurf(chef, entwuerfe.bezugsmail(chef, ablage.warten_auf_mich(chef)[0]["id"]))
    postfach["kaputt"] = True
    ergebnis = senden.gib_frei(chef, nummer)
    assert ergebnis["status"] == "fehler" and "503" in ergebnis["fehler"]
    assert entwuerfe.hole(chef, nummer)["status"] == "fehler" and freigaben.liste(chef, nur_offene=False)[0]["status"] == "fehlgeschlagen"
    postfach["kaputt"] = False
    assert senden.gib_frei(chef, nummer)["status"] == "gesendet" and len(postfach["gesendet"]) == 1


def test_was_nicht_bereit_ist_geht_nicht_hinaus(personen, postfach):
    chef = personen["nord_inhaber"]
    ohne_adresse = fertiger_entwurf(chef, an=[])
    platzhalter = fertiger_entwurf(chef, text="Die Laufzeit ist [Bitte ergänzen: Monate].")
    for nummer in (ohne_adresse, platzhalter):
        with pytest.raises(ValueError):
            senden.gib_frei(chef, nummer)
    postfach["zugang"] = None
    with pytest.raises(LookupError):
        senden.gib_frei(personen["nord_mitarbeiter"], ohne_adresse)
    entwuerfe.aendere(chef, ohne_adresse, {"an": ["tim@unfold.test"]})
    assert senden.gib_frei(chef, ohne_adresse)["status"] == "fehler"                    # nicht verbunden: nichts geht hinaus
    assert postfach["gesendet"] == []


def test_verwerfen_lehnt_die_freigabe_ab(personen, postfach):
    chef = personen["nord_inhaber"]
    nummer = fertiger_entwurf(chef)
    assert not senden.verwirf(personen["nord_mitarbeiter"], nummer)
    assert senden.verwirf(chef, nummer) and entwuerfe.hole(chef, nummer) is None
    assert freigaben.liste(chef) == [] and freigaben.liste(chef, nur_offene=False)[0]["status"] == "abgelehnt"
    assert not senden.verwirf(chef, nummer)


def test_korrektur_und_verwerfen_werden_zu_korrekturen(personen, postfach, monkeypatch):
    gemerkt = []
    monkeypatch.setattr(gedaechtnis, "merke_korrektur", lambda *a: gemerkt.append(a[1:]))
    chef = personen["nord_inhaber"]
    senden.lerne_aus_korrektur(chef, "Sehr geehrter Herr Brandt", "Hallo Herr Brandt", "Mail-Entwurf geändert")
    assert gemerkt == [("mail", "geaendert", "Sehr geehrter Herr Brandt", "Hallo Herr Brandt", "Mail-Entwurf geändert")]
    nummer = fertiger_entwurf(chef, an=["tim@unfold.test"], betreff="Preisliste")
    assert senden.verwirf_von_hand(chef, nummer) and not senden.verwirf_von_hand(chef, nummer)
    assert gemerkt[1][:2] == ("mail", "verworfen") and "Preisliste" in gemerkt[1][4]


def test_mit_haken_wird_nach_dem_senden_ein_vorgang_daraus(personen, postfach):
    from server.post import vorgaenge

    chef = personen["nord_inhaber"]
    ablage.speichere_mails(chef, [mail("m1", faden="f1", vor_tagen=2, offen=True)])
    nummer = fertiger_entwurf(chef, entwuerfe.bezugsmail(chef, ablage.warten_auf_mich(chef)[0]["id"]))
    entwuerfe.aendere(chef, nummer, {"im_blick": True})
    assert senden.gib_frei(chef, nummer)["status"] == "gesendet"
    vorgang = vorgaenge.laufende(chef)[0]
    assert (vorgang["faden"], vorgang["an"], vorgang["status"]) == ("f1", ["brandt@wobcom.test"], "wartet")


def test_dateien_gehen_mit_und_eine_fehlende_unterschrift_haelt_auf(personen, postfach):
    chef = personen["nord_inhaber"]
    nummer = fertiger_entwurf(chef, an=["tim@unfold.test"], betreff="Einwilligung")
    formular = dateien.lege_an(chef, nummer, "Einwilligung.pdf", "application/pdf", b"%PDF", "ausgefuellt",
                               unterschrift_feld={"seite": 0, "x0": 1, "x1": 2, "top": 1, "bottom": 2})
    with pytest.raises(ValueError, match="Unterschrift"):
        senden.gib_frei(chef, nummer)
    assert postfach["gesendet"] == []
    dateien.ersetze(chef, formular, b"%PDF unterschrieben", unterschrieben=True)
    assert senden.gib_frei(chef, nummer)["status"] == "gesendet"
    assert [(d["name"], d["typ"], bytes(d["daten"])) for d in postfach["dateien"]] == [("Einwilligung.pdf", "application/pdf", b"%PDF unterschrieben")]
    assert dateien.liste(chef, nummer) == []                                    # nach dem Senden gelöscht


def test_antwort_auf_eine_gmail_mail_geht_ueber_gmail_auch_wenn_outlook_verbunden_ist(personen, postfach, monkeypatch):
    from server.anbindungen import verbindung
    from server.post import gmailfach

    chef, ueber_gmail = personen["nord_inhaber"], []
    gmail = verbinde(monkeypatch, chef, "gmail", "ich@gmail.com", lesen=True)

    async def sende(konto, entwurf, dateien, fach=None):
        ueber_gmail.append((entwurf["bezug_fremd_id"], entwurf["an"], entwurf["text"], fach["email"]))

    monkeypatch.setattr(gmailfach, "sende", sende)
    ablage.speichere_mails(chef, [mail("gmail:eingang:8", faden="1791", vor_tagen=1, offen=True)], gmail["id"])
    nummer = fertiger_entwurf(chef, entwuerfe.bezugsmail(chef, ablage.warten_auf_mich(chef)[0]["id"]))
    assert postfach["gesendet"] == [] and ueber_gmail == []                             # auch hier: erst nach dem Ja
    assert senden.gib_frei(chef, nummer)["status"] == "gesendet"
    assert ueber_gmail == [("gmail:eingang:8", ["brandt@wobcom.test"], "Hallo Herr Brandt,\npasst.\nSalem", "ich@gmail.com")] and postfach["gesendet"] == []
    # nur Gmail verbunden (Lesen eingeschaltet): auch eine neue Mail geht über Gmail
    verbindung.trenne(chef, "outlook")
    assert senden.gib_frei(chef, fertiger_entwurf(chef, an=["tim@unfold.test"], betreff="Preisliste"))["status"] == "gesendet"
    assert ueber_gmail[-1][0] == "" and postfach["gesendet"] == []


def test_bei_mehreren_postfaechern_geht_jede_mail_aus_dem_richtigen(personen, postfach, monkeypatch):
    """Entscheidung 044: Die Antwort geht aus dem Postfach, in dem die Mail ankam; eine neue Mail aus dem gewählten,
    sonst aus dem ersten, das nicht privat ist."""
    chef, benutzt = personen["nord_inhaber"], []
    zweites = verbinde(monkeypatch, chef, email="vertrieb@unfold.test", fach="zwei", bezeichnung="Vertrieb")
    privat = verbinde(monkeypatch, chef, email="salem@privat.test", fach="drei", bezeichnung="Privat", privat=True)

    async def zugang(konto, fach=""):
        benutzt.append(fach)
        return f"zu-{fach or 'haupt'}"

    monkeypatch.setattr(anbindungen, "outlook_zugang", zugang)
    ablage.speichere_mails(chef, [mail("m-vertrieb", faden="f1", vor_tagen=1, offen=True)], zweites["id"])
    antwort = fertiger_entwurf(chef, entwuerfe.bezugsmail(chef, ablage.warten_auf_mich(chef)[0]["id"]))
    assert entwuerfe.hole(chef, antwort)["verbindung_id"] == zweites["id"]
    assert not entwuerfe.setze_postfach(chef, antwort, privat["id"])                    # eine Antwort bleibt in ihrem Postfach
    assert senden.gib_frei(chef, antwort)["status"] == "gesendet" and benutzt == ["zwei"]
    neu = fertiger_entwurf(chef, an=["tim@unfold.test"], betreff="Preisliste")
    assert senden.gib_frei(chef, neu)["status"] == "gesendet" and benutzt[-1] == ""      # ohne Wahl: das Hauptpostfach
    gewaehlt = fertiger_entwurf(chef, an=["mama@privat.test"], betreff="Sonntag")
    assert entwuerfe.setze_postfach(chef, gewaehlt, privat["id"])
    assert senden.gib_frei(chef, gewaehlt)["status"] == "gesendet" and benutzt[-1] == "drei"
    assert [g[0] for g in postfach["gesendet"]] == ["antwort", "neu", "neu"]


async def test_mit_bestaetigter_signatur_geht_die_mail_gestaltet_hinaus(personen, postfach, monkeypatch):
    from server.post import signaturen
    chef, gestaltet = personen["nord_inhaber"], []

    async def sende_neu(zugang, an, betreff, text, dateien=None, gestaltet_=None, **mehr):
        gestaltet.append(mehr.get("gestaltet"))

    monkeypatch.setattr(anbieter.microsoft, "sende_neu", sende_neu)
    nummer = fertiger_entwurf(chef, text="Hallo Herr Brandt,\n\npasst.\n\nSalem")
    assert (await senden.sende(chef, nummer))["signatur"] is False and gestaltet == [None]     # ohne Signatur wie bisher: reiner Text
    signaturen.merke(chef, postfach["fach"]["id"], {"html": "<div>Salem Beispiel</div>", "text": "Salem Beispiel"}, [])
    signaturen.setze_status(chef, postfach["fach"]["id"], "bestaetigt")
    assert (await senden.sende(chef, nummer))["signatur"] is True
    assert gestaltet[1]["html"].endswith("<div>Salem Beispiel</div>") and gestaltet[1]["text"].endswith("passt.\n\nSalem Beispiel")
