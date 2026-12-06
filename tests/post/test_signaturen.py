import pytest

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from server.post import signaturen
from tests.post.hilfe import verbinde

SIG = '<div id="Signature"><p style="color:#1a4d8f">Salem Beispiel<br>Geschäftsführer</p><img src="cid:logo1"><img src="cid:fehlt"></div>'
LOGO = {"cid": "logo1", "name": "logo.png", "typ": "image/png", "daten": b"PNG"}


@pytest.fixture
def outlook(personen, monkeypatch):
    teile = {"mails": [{"fremd_id": "m1", "html": f"<body><p>Hallo</p>{SIG}</body>"}], "fach": verbinde(monkeypatch, personen["nord_inhaber"])}

    async def zugang(konto, fach=""):
        return "zu"

    async def gesendete(zugang, hoechstens):
        return teile["mails"]

    async def eingebettete(zugang, fremd_id):
        assert fremd_id == "m1"
        return [LOGO, {**LOGO, "cid": "anderes"}, {**LOGO, "cid": "fehlt", "typ": "application/pdf"}]

    monkeypatch.setattr(anbindungen, "outlook_zugang", zugang)
    monkeypatch.setattr(anbieter.microsoft, "gesendete_html", gesendete)
    monkeypatch.setattr(anbieter.microsoft, "eingebettete", eingebettete)
    return teile


async def test_erkannt_wird_ein_vorschlag_und_erst_nach_dem_ja_angehaengt(personen, outlook):
    chef, fach = personen["nord_inhaber"], outlook["fach"]
    assert signaturen.zeige(chef, fach)["status"] == "offen"
    assert await signaturen.erkenne(chef, fach) == "vorschlag"
    assert signaturen.zum_senden(chef, fach, "Hallo") is None                # ohne Ja hängt nichts an
    ansicht = signaturen.zeige(chef, fach)
    assert ansicht["status"] == "vorschlag" and "data:image/png;base64,UE5H" in ansicht["html"] and "cid:fehlt" not in ansicht["html"]
    assert signaturen.setze_status(chef, fach["id"], "bestaetigt")
    fertig = signaturen.zum_senden(chef, fach, "Hallo Jonas,\n\nbis morgen.\n\nSalem")
    assert fertig["bilder"] == [LOGO] and 'src="cid:logo1"' in fertig["html"] and fertig["text"].endswith("Salem Beispiel\nGeschäftsführer")
    assert signaturen.setze_status(chef, fach["id"], "aus") and signaturen.zum_senden(chef, fach, "Hallo") is None


async def test_eine_bestaetigte_bleibt_bis_sie_sich_aendert_und_fremde_sehen_sie_nicht(personen, outlook):
    chef, fach = personen["nord_inhaber"], outlook["fach"]
    await signaturen.erkenne(chef, fach)
    signaturen.setze_status(chef, fach["id"], "bestaetigt")
    assert await signaturen.erkenne(chef, fach) == "bestaetigt"               # unverändert: bleibt bestätigt
    outlook["mails"] = [{"fremd_id": "m1", "html": "<p>Kurz</p>"}]
    assert await signaturen.erkenne(chef, fach) == "bestaetigt"               # nichts gefunden: die bisherige bleibt
    outlook["mails"] = [{"fremd_id": "m1", "html": '<p>Hi</p><div id="Signature">Neue Firma GmbH</div>'}]
    assert await signaturen.erkenne(chef, fach) == "vorschlag"                # eine neue wartet wieder auf das Ja
    assert signaturen.hole(personen["sued_inhaber"], fach["id"]) is None
    assert not signaturen.setze_status(personen["sued_inhaber"], fach["id"], "bestaetigt")


async def test_ohne_signatur_wird_das_gemerkt_und_nicht_bei_jedem_abruf_neu_gesucht(personen, outlook):
    chef, fach = personen["nord_inhaber"], outlook["fach"]
    outlook["mails"] = [{"fremd_id": "m1", "html": "<p>Kurz</p>"}]
    await signaturen.erkenne_einmal(chef, fach)
    assert signaturen.zeige(chef, fach)["status"] == "keine" and not signaturen.setze_status(chef, fach["id"], "bestaetigt")
    outlook["mails"] = [{"fremd_id": "m1", "html": f"<p>Hi</p>{SIG}"}]
    await signaturen.erkenne_einmal(chef, fach)
    assert signaturen.zeige(chef, fach)["status"] == "keine"                  # einmal heißt einmal
    assert await signaturen.erkenne(chef, fach) == "vorschlag"                # auf Wunsch der Person schon


async def test_gmail_liest_die_bilder_aus_derselben_mail(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    fach = verbinde(monkeypatch, chef, adapter="gmail", email="salem@gmail.test", lesen=True)
    monkeypatch.setattr(anbieter.gmail, "gesendete_html", lambda adresse, passwort, hoechstens: [
        {"html": "<p>Ohne</p>", "bilder": []},
        {"html": '<div>Hi</div><div class="gmail_signature">Salem<br><img src="cid:logo1"></div>', "bilder": [LOGO]}])
    assert await signaturen.erkenne(chef, fach) == "vorschlag"
    signaturen.setze_status(chef, fach["id"], "bestaetigt")
    assert signaturen.zum_senden(chef, fach, "Hallo")["bilder"] == [LOGO]
