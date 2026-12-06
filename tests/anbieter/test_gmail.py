import email
from datetime import date

import pytest

from server.anbieter import gmail
from server.anbieter.form import AnbieterFehler


def roh_mail(betreff="KW47 Opel Frontera", von="Liste <listen@2trde.test>", anhang=b"PK-excel"):
    nachricht = gmail.baue_mail("listen@2trde.test", ["omar@2trde.test"], betreff, "Hallo,\n\nanbei die Liste.")
    nachricht.replace_header("From", von)
    if anhang is not None:
        nachricht.add_attachment(anhang, maintype="application", subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                 filename="2trde_KW47_Opel_Frontera_used.xlsx")
    return nachricht.as_bytes()


class FalschesImap:
    angemeldet, gesucht, ablehnen = [], [], False

    def __init__(self, host, port, ssl_context=None, timeout=None):
        assert (host, port) == gmail.IMAP

    def login(self, adresse, passwort):
        if FalschesImap.ablehnen:
            raise gmail.imaplib.IMAP4.error("AUTHENTICATIONFAILED")
        FalschesImap.angemeldet.append((adresse, passwort))

    def select(self, ordner, readonly=False):
        assert readonly

    def uid(self, befehl, *werte):
        if befehl == "SEARCH":
            FalschesImap.gesucht.append(werte[1:])
            return "OK", [b"7 8 9"]
        assert werte[1] == "(BODY.PEEK[])"
        return "OK", [(b"x", roh_mail(betreff=f"Liste {werte[0].decode()}", anhang=None if werte[0] == b"8" else b"PK-excel"))]

    def logout(self):
        pass


class FalscherPostausgang:
    gesendet, ablehnen = [], False

    gesperrt, verschluesselt = False, []

    def __init__(self, host, port, context=None, timeout=None):
        assert (host, port) == gmail.SMTP
        if FalscherPostausgang.gesperrt:
            raise ConnectionRefusedError("465 gesperrt")

    def close(self):
        pass

    def starttls(self, context=None):
        FalscherPostausgang.verschluesselt.append(context is not None)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def login(self, adresse, passwort):
        if FalscherPostausgang.ablehnen:
            raise gmail.smtplib.SMTPAuthenticationError(535, b"no")

    def send_message(self, nachricht, from_addr, to_addrs):
        FalscherPostausgang.gesendet.append((nachricht, from_addr, to_addrs))


class Ausweg(FalscherPostausgang):
    """Anschluss 587: unverschlüsselt verbunden, dann per STARTTLS verschlüsselt."""
    def __init__(self, host, port, timeout=None):
        assert (host, port) == gmail.SMTP_AUSWEG


@pytest.fixture(autouse=True)
def falsches_gmail(monkeypatch):
    FalschesImap.angemeldet, FalschesImap.gesucht, FalschesImap.ablehnen = [], [], False
    FalscherPostausgang.gesendet, FalscherPostausgang.ablehnen = [], False
    FalscherPostausgang.gesperrt, FalscherPostausgang.verschluesselt = False, []
    monkeypatch.setattr(gmail.imaplib, "IMAP4_SSL", FalschesImap)
    monkeypatch.setattr(gmail.smtplib, "SMTP_SSL", FalscherPostausgang)
    monkeypatch.setattr(gmail.smtplib, "SMTP", Ausweg)


def test_pruefen_und_verstaendliche_fehler():
    gmail.pruefe("omar@2trde.test", "abcdefghijklmnop")
    assert FalschesImap.angemeldet == [("omar@2trde.test", "abcdefghijklmnop")]
    FalscherPostausgang.ablehnen = True
    with pytest.raises(AnbieterFehler, match="Senden abgelehnt"):
        gmail.pruefe("omar@2trde.test", "abcdefghijklmnop")
    FalschesImap.ablehnen = True
    with pytest.raises(AnbieterFehler, match="Anmeldung abgelehnt"):
        gmail.pruefe("omar@2trde.test", "falsch")


def test_senden_mit_anhang_und_blindkopie():
    nachricht = gmail.baue_mail("omar@2trde.test", ["haendler@autohaus.test"], "Opel Frontera KW47", "Hallo Herr Beispiel,\n\nanbei die Liste.",
                                [{"name": "Frontera.xlsx", "typ": "application/vnd.ms-excel", "daten": b"PK"}])
    kennung = gmail.sende("omar@2trde.test", "pw", nachricht, bcc=["123@bcc.hubspot.test"])
    gesendet, absender, empfaenger = FalscherPostausgang.gesendet[0]
    assert absender == "omar@2trde.test" and empfaenger == ["haendler@autohaus.test", "123@bcc.hubspot.test"]
    assert "bcc" not in gesendet.as_string().lower() and kennung == gesendet["Message-ID"]
    teile = [teil.get_filename() for teil in gesendet.walk() if teil.get_filename()]
    assert teile == ["Frontera.xlsx"] and "<p>anbei die Liste.</p>" in gesendet.as_string()
    with pytest.raises(AnbieterFehler, match="zu groß"):
        gmail.baue_mail("a@b.test", ["c@d.test"], "x", "y", [{"name": "riesig", "typ": "", "daten": b"0" * (gmail.ANHANG_HOECHSTENS_BYTES + 1)}])


def test_mails_lesen_ohne_sie_als_gelesen_zu_markieren():
    gefunden = gmail.mails("omar@2trde.test", "pw", date(2026, 11, 20), von="2trde.test", hoechstens=2)
    assert FalschesImap.gesucht == [("SINCE", "20-Nov-2026", "FROM", '"2trde.test"')]
    assert [m["uid"] for m in gefunden] == ["9", "8"]                     # die neuesten zuerst, höchstens zwei
    assert gefunden[0]["von_email"] == "listen@2trde.test" and gefunden[0]["betreff"] == "Liste 9"
    assert gefunden[0]["anhaenge"][0]["name"] == "2trde_KW47_Opel_Frontera_used.xlsx" and gefunden[1]["anhaenge"] == []
    assert "anbei die Liste" in gefunden[0]["text"]
    assert gmail.anhang("omar@2trde.test", "pw", "9", "2trde_KW47_Opel_Frontera_used.xlsx") == b"PK-excel"
    with pytest.raises(AnbieterFehler, match="Anhang"):
        gmail.anhang("omar@2trde.test", "pw", "9", "andere.xlsx")


def test_deuten_kommt_mit_kaputten_koepfen_zurecht():
    roh = b"From: =?utf-8?q?M=C3=BCller?= <MUELLER@Beispiel.test>\r\nSubject: =?utf-8?q?Gr=C3=BC=C3=9Fe?=\r\nDate: kaputt\r\n\r\nText"
    gedeutet = gmail.deute(roh, "1")
    assert (gedeutet["von_name"], gedeutet["von_email"], gedeutet["betreff"]) == ("Müller", "mueller@beispiel.test", "Grüße")
    assert email.utils.parseaddr("x")[1] == "x"


def test_ist_465_gesperrt_sendet_gmail_ueber_587_verschluesselt():
    FalscherPostausgang.gesperrt = True
    gmail.pruefe("omar@2trde.test", "abcdefghijklmnop")
    nachricht = gmail.baue_mail("omar@2trde.test", ["haendler@autohaus.test"], "Liste", "Hallo")
    gmail.sende("omar@2trde.test", "pw", nachricht)
    assert FalscherPostausgang.verschluesselt == [True, True] and len(FalscherPostausgang.gesendet) == 1


def test_mails_von_einem_der_haendler():
    absender = [f"h{n}@autohaus{n}.test" for n in range(30)] + ["H1@AUTOHAUS1.test", "kaputt", 'a"b@c.de']
    ergebnis = gmail.mails_von("omar@2trde.test", "pw", date(2026, 11, 1), absender)
    assert len(FalschesImap.angemeldet) == 1 and len(FalschesImap.gesucht) == 2          # eine Anmeldung, zwei Gruppen
    erste = FalschesImap.gesucht[0]
    assert erste[:2] == ("SINCE", "01-Nov-2026") and erste[2] == "OR" and erste.count("FROM") == 25
    assert FalschesImap.gesucht[1].count("FROM") == 5                                     # 30 verschiedene, ohne die kaputten
    assert [m["uid"] for m in ergebnis] == ["9", "8", "7"] and "antwort_auf" in ergebnis[0]
    assert gmail.mails_von("omar@2trde.test", "pw", date(2026, 11, 1), []) == []


class GanzesPostfach:
    """Ein Postfach mit Eingang (UIDs 7, 8) und Gesendet (UID 3). Merkt sich, was heruntergeladen wurde."""
    geholt, gewaehlt = [], []

    def __init__(self, host, port, ssl_context=None, timeout=None):
        self.ordner = ""

    def login(self, adresse, passwort):
        pass

    def list(self):
        return "OK", [b'(\\HasNoChildren) "/" "INBOX"', b'(\\HasNoChildren \\Sent) "/" "[Gmail]/Gesendet"', b'(\\HasNoChildren \\Trash) "/" "[Gmail]/Papierkorb"']

    def select(self, ordner, readonly=False):
        assert readonly
        self.ordner = ordner.strip('"')
        GanzesPostfach.gewaehlt.append(self.ordner)
        return ("OK", [b"1"]) if self.ordner in ("INBOX", "[Gmail]/Gesendet") else ("NO", [b""])

    def uid(self, befehl, *werte):
        if befehl == "SEARCH":
            return "OK", [b"7 8" if self.ordner == "INBOX" else b"3"]
        uid = werte[0].decode()
        if uid == "99":
            return "OK", [None]
        GanzesPostfach.geholt.append((self.ordner, uid, werte[1]))
        return "OK", [(b"1 (X-GM-THRID 1791 UID " + werte[0] + b" BODY[] {10}", roh_mail(betreff=f"Mail {uid}", von="Dirk <dirk@firma.test>"))]

    def logout(self):
        pass


def test_ganzes_postfach_nur_neues_wird_geholt(monkeypatch):
    monkeypatch.setattr(gmail.imaplib, "IMAP4_SSL", GanzesPostfach)
    GanzesPostfach.geholt.clear()
    gefragt = []

    def bekannte(kennungen):
        gefragt.append(kennungen)
        return {"gmail:eingang:7"}

    neue = gmail.neue_mails("ich@gmail.com", "passwort", date(2026, 12, 1), bekannte)
    assert gefragt == [["gmail:eingang:8", "gmail:eingang:7"], ["gmail:gesendet:3"]]
    assert [(m["kennung"], m["ordner"], m["faden"], m["von_name"], m["betreff"]) for m in neue] == [
        ("gmail:eingang:8", "eingang", "1791", "Dirk", "Mail 8"), ("gmail:gesendet:3", "gesendet", "1791", "Dirk", "Mail 3")]
    assert GanzesPostfach.geholt == [("INBOX", "8", "(X-GM-THRID BODY.PEEK[])"), ("[Gmail]/Gesendet", "3", "(X-GM-THRID BODY.PEEK[])")]
    assert len(gmail.neue_mails("ich@gmail.com", "passwort", date(2026, 12, 1), lambda k: set(), hoechstens=1)) == 1


def test_text_und_anhang_einer_mail_aus_beiden_ordnern(monkeypatch):
    monkeypatch.setattr(gmail.imaplib, "IMAP4_SSL", GanzesPostfach)
    assert gmail.kennung("eingang", "8") == "gmail:eingang:8" and "anbei die Liste" in gmail.mail_text("ich@gmail.com", "p", "gmail:gesendet:3")
    assert gmail.anhang_aus("ich@gmail.com", "p", "gmail:eingang:8", "2trde_KW47_Opel_Frontera_used.xlsx") == b"PK-excel"
    for kennung, name in (("AAMk-outlook", "x"), ("gmail:eingang:99", "x"), ("gmail:eingang:8", "fehlt.pdf")):
        with pytest.raises(AnbieterFehler):
            gmail.anhang_aus("ich@gmail.com", "p", kennung, name)


def test_mit_signatur_wird_das_logo_eingebettet_und_laesst_sich_wieder_lesen():
    gestaltet = {"text": "Hallo\n\nSalem Beispiel", "html": '<p>Hallo</p><img src="cid:logo1">',
                 "bilder": [{"cid": "logo1", "name": "logo.png", "typ": "image/png", "daten": b"PNG"}]}
    nachricht = gmail.baue_mail("a@b.test", ["c@d.test"], "Betreff", "Hallo", [{"name": "x.pdf", "typ": "application/pdf", "daten": b"PDF"}],
                                gestaltet=gestaltet)
    gelesen = gmail.deute_gestaltung(nachricht.as_bytes())
    assert '<img src="cid:logo1">' in gelesen["html"]
    assert [(b["cid"], b["typ"], b["daten"]) for b in gelesen["bilder"]] == [("logo1", "image/png", b"PNG")]
    assert "Salem Beispiel" in gmail.deute(nachricht.as_bytes(), "1")["text"]
    assert [teil.get_filename() for teil in nachricht.walk() if teil.get_content_type() == "application/pdf"] == ["x.pdf"]


def test_gesendete_mails_werden_in_ihrer_gestaltung_gelesen(monkeypatch):
    monkeypatch.setattr(gmail, "_ordner", lambda verbindung: {"eingang": "INBOX", "gesendet": "[Gmail]/Gesendet"})
    monkeypatch.setattr(gmail, "_waehle", lambda verbindung, name: True)
    gefunden = gmail.gesendete_html("omar@2trde.test", "pw", hoechstens=2)
    assert len(gefunden) == 2 and "anbei die Liste" in gefunden[0]["html"] and gefunden[0]["bilder"] == []
