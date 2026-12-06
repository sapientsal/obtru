import pytest

from server.anbieter import microsoft
from server.anbieter.form import AnbieterFehler


def test_ohne_app_daten_nicht_eingerichtet(monkeypatch):
    monkeypatch.delenv("MICROSOFT_CLIENT_ID", raising=False)
    monkeypatch.delenv("MICROSOFT_CLIENT_SECRET", raising=False)
    assert microsoft.eingerichtet() is False
    with pytest.raises(AnbieterFehler, match="MICROSOFT_CLIENT_ID"):
        microsoft.anmelde_adresse("https://server/rueckweg", "zustand")


def test_anmelde_adresse_bittet_um_mails_lesen_senden_und_kalender_aber_nicht_um_mails_aendern(monkeypatch):
    monkeypatch.setenv("MICROSOFT_CLIENT_ID", "app-123")
    monkeypatch.setenv("MICROSOFT_CLIENT_SECRET", "geheim")
    adresse = microsoft.anmelde_adresse("https://obtru-api.unfovia.com/anbindungen/outlook/rueckweg", "abc")
    assert adresse.startswith("https://login.microsoftonline.com/common/oauth2/v2.0/authorize?")
    assert "client_id=app-123" in adresse and "state=abc" in adresse and "geheim" not in adresse
    assert "Mail.Read" in adresse and "Calendars.Read" in adresse and "offline_access" in adresse
    assert "Mail.Send" in adresse and "Mail.ReadWrite" not in adresse and "Calendars.ReadWrite" in adresse


async def test_erneuern_mit_frueheren_rechten(monkeypatch):
    gefragt = []

    async def marken(werte):
        gefragt.append(werte["scope"])
        if werte["scope"] == microsoft.RECHTE:
            raise AnbieterFehler("AADSTS65001: Zustimmung fehlt")
        return {"zugang": "zu", "erneuerung": "", "laeuft_ab": 1.0}

    monkeypatch.setattr(microsoft, "_marken", marken)
    assert (await microsoft.erneuere("alt"))["erneuerung"] == "alt"
    assert gefragt == [microsoft.RECHTE, microsoft.RECHTE_FRUEHER]


def test_marken_werden_gedeutet():
    marken = microsoft.deute_marken({"access_token": "zu", "refresh_token": "er", "expires_in": 3600}, jetzt=1000.0)
    assert marken == {"zugang": "zu", "erneuerung": "er", "laeuft_ab": 4600.0}
    with pytest.raises(AnbieterFehler, match="abgelaufen"):
        microsoft.deute_marken({"error": "invalid_grant", "error_description": "Die Anmeldung ist abgelaufen"})


def test_mail_wird_gedeutet():
    roh = {"id": "m1", "conversationId": "f1", "subject": " Vertrag ", "isRead": False, "receivedDateTime": "2026-11-20T09:00:00Z",
           "sentDateTime": "2026-11-20T08:59:00Z", "bodyPreview": "Hallo Salem,\r\n\r\nanbei   der Vertrag.",
           "from": {"emailAddress": {"name": "Herr Brandt", "address": "Brandt@WOBCOM.de"}},
           "toRecipients": [{"emailAddress": {"address": "salem@unfold.test"}}, {"emailAddress": {}}]}
    mail = microsoft.deute_mail(roh, "eingang")
    assert (mail["fremd_id"], mail["faden"], mail["betreff"], mail["von_email"], mail["gelesen"]) == ("m1", "f1", "Vertrag", "brandt@wobcom.de", False)
    assert mail["an"] == ["salem@unfold.test"] and mail["vorschau"] == "Hallo Salem, anbei der Vertrag." and mail["zeit"].startswith("2026-11-20T09:00")
    assert microsoft.deute_mail(roh, "gesendet")["zeit"].startswith("2026-11-20T08:59")
    assert microsoft.deute_mail({"id": "m2"}, "eingang")["von_email"] == ""


def test_termin_wird_gedeutet():
    roh = {"id": "t1", "subject": "Jour fixe", "start": {"dateTime": "2026-11-27T10:00:00.0000000"}, "end": {"dateTime": "2026-11-27T11:00:00.0000000"},
           "location": {"displayName": " Besprechungsraum "}, "isOnlineMeeting": True,
           "attendees": [{"emailAddress": {"name": "Jonas Weber", "address": "j@x.de"}}, {"emailAddress": {"address": "tim@x.de"}}]}
    termin = microsoft.deute_termin(roh)
    assert (termin["titel"], termin["beginn"], termin["ende"], termin["ort"]) == ("Jour fixe", "2026-11-27T10:00:00", "2026-11-27T11:00:00", "Besprechungsraum")
    assert termin["teilnehmer"] == ["Jonas Weber", "tim@x.de"] and termin["online"] and not termin["ganztag"] and not termin["abgesagt"]
    assert microsoft.deute_termin({"id": "t2"})["titel"] == "Ohne Titel"


def test_text_wird_sicher_als_html_verpackt():
    assert microsoft.als_html("Hallo Herr Brandt,\n\npasst <so> & gut.") == "Hallo Herr Brandt,<br><br>passt &lt;so&gt; &amp; gut."


async def test_antworten_und_neu_senden_schicken_das_richtige(monkeypatch):
    gesendet = []

    async def schicke(zugang, pfad, daten):
        gesendet.append((pfad, daten))

    monkeypatch.setattr(microsoft, "_schicke", schicke)
    await microsoft.antworte("zu", "m1", ["brandt@wobcom.test"], "Passt.\nGruß")
    await microsoft.sende_neu("zu", ["tim@unfold.test"], "Preisliste", "Hallo Tim")
    (pfad1, daten1), (pfad2, daten2) = gesendet
    assert pfad1 == "/me/messages/m1/reply" and daten1["comment"] == "Passt.<br>Gruß"
    assert daten1["message"]["toRecipients"] == [{"emailAddress": {"address": "brandt@wobcom.test"}}]
    assert pfad2 == "/me/sendMail" and daten2["saveToSentItems"] is True
    assert daten2["message"]["subject"] == "Preisliste" and daten2["message"]["body"] == {"contentType": "Text", "content": "Hallo Tim"}


def test_anhaenge_werden_gedeutet_und_eingebettetes_faellt_weg():
    datei = {"@odata.type": "#microsoft.graph.fileAttachment", "id": "a1", "name": " Einwilligung.pdf ", "contentType": "Application/PDF", "size": 57000}
    assert microsoft.deute_anhang(datei) == {"fremd_id": "a1", "name": "Einwilligung.pdf", "typ": "application/pdf", "groesse": 57000}
    assert microsoft.deute_anhang({**datei, "isInline": True}) is None
    assert microsoft.deute_anhang({**datei, "@odata.type": "#microsoft.graph.itemAttachment"}) is None
    assert microsoft.deute_mail({"id": "m1", "hasAttachments": True}, "eingang")["hat_anhaenge"] is True


async def test_anhaenge_holen_und_mitschicken(monkeypatch):
    import base64
    gesendet, geholt = [], []

    async def hole(zugang, pfad, werte=None, kopf=None):
        geholt.append(pfad)
        if pfad.endswith("/attachments"):
            return {"value": [{"id": "a1", "name": "x.pdf", "contentType": "application/pdf", "size": 3}, {"id": "a2", "name": "logo.png", "isInline": True}]}
        return {"contentBytes": base64.b64encode(b"PDF").decode()}

    async def schicke(zugang, pfad, daten):
        gesendet.append((pfad, daten))

    monkeypatch.setattr(microsoft, "_hole", hole)
    monkeypatch.setattr(microsoft, "_schicke", schicke)
    assert [a["name"] for a in await microsoft.anhaenge("zu", "m1")] == ["x.pdf"]
    assert await microsoft.anhang_inhalt("zu", "m1", "a1") == b"PDF" and geholt[-1] == "/me/messages/m1/attachments/a1"
    datei = [{"name": "Einwilligung.pdf", "typ": "application/pdf", "daten": b"%PDF"}]
    await microsoft.antworte("zu", "m1", ["a@b.de"], "Anbei.", datei)
    await microsoft.sende_neu("zu", ["a@b.de"], "Betreff", "Text", datei)
    anhang = gesendet[0][1]["message"]["attachments"][0]
    assert anhang == {"@odata.type": "#microsoft.graph.fileAttachment", "name": "Einwilligung.pdf", "contentType": "application/pdf", "contentBytes": "JVBERg=="}
    assert gesendet[1][1]["message"]["attachments"][0]["name"] == "Einwilligung.pdf"


async def test_mit_signatur_geht_die_mail_gestaltet_und_das_logo_eingebettet(monkeypatch):
    gesendet = []

    async def schicke(zugang, pfad, daten):
        gesendet.append(daten)

    monkeypatch.setattr(microsoft, "_schicke", schicke)
    gestaltet = {"html": '<p>Hallo</p><img src="cid:logo1">', "bilder": [{"cid": "logo1", "name": "logo.png", "typ": "image/png", "daten": b"PNG"}]}
    await microsoft.sende_neu("zu", ["tim@unfold.test"], "Preisliste", "Hallo", [{"name": "a.pdf", "typ": "application/pdf", "daten": b"x"}], gestaltet)
    await microsoft.antworte("zu", "m1", ["tim@unfold.test"], "Hallo", None, gestaltet)
    neu, antwort = gesendet
    assert neu["message"]["body"] == {"contentType": "HTML", "content": gestaltet["html"]}
    datei, bild = neu["message"]["attachments"]
    assert "isInline" not in datei and bild["isInline"] is True and bild["contentId"] == "logo1" and bild["contentBytes"] == "UE5H"
    assert antwort["comment"] == gestaltet["html"] and antwort["message"]["attachments"][0]["contentId"] == "logo1"


async def test_gesendete_mails_und_ihre_eingebetteten_bilder_werden_gelesen(monkeypatch):
    async def hole(zugang, pfad, werte=None, kopf=None):
        if pfad.endswith("/attachments"):
            return {"value": [{"contentId": "logo1", "name": "logo.png", "contentType": "IMAGE/PNG", "contentBytes": "UE5H"},
                              {"name": "ohne-cid.pdf", "contentBytes": "UE5H"}]}
        assert "sentitems" in pfad and "html" in kopf["Prefer"]
        return {"value": [{"id": "m9", "body": {"content": "<p>Hi</p>"}}, {"id": "m8"}]}

    monkeypatch.setattr(microsoft, "_hole", hole)
    assert await microsoft.gesendete_html("zu") == [{"fremd_id": "m9", "html": "<p>Hi</p>"}, {"fremd_id": "m8", "html": ""}]
    assert await microsoft.eingebettete("zu", "m9") == [{"cid": "logo1", "name": "logo.png", "typ": "image/png", "daten": b"PNG"}]
