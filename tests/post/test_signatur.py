from server.post import signatur

SIG = ('<div id="Signature"><p style="color:#1a4d8f;font-family:Arial">Salem Beispiel<br>Geschäftsführer</p>'
       '<img src="cid:logo123" width="120" onerror="alert(1)"><a href="https://beispiel.test" onclick="x()">beispiel.test</a>'
       '<script>alert(1)</script><a href="javascript:alert(1)">böse</a></div>')


def mail(text: str, sig: str = SIG, zitat: str = "") -> str:
    return f"<html><head><style>p{{}}</style></head><body><div><p>{text}</p>{sig}{zitat}</div></body></html>"


def test_die_gekennzeichnete_signatur_wird_gefunden_und_gesaeubert():
    fund = signatur.finde([mail("Hallo Jonas"), mail("Guten Tag")])
    assert fund["nummer"] == 0 and fund["cids"] == ["logo123"]
    assert "Salem Beispiel\nGeschäftsführer" in fund["text"]
    assert "color:#1a4d8f" in fund["html"] and 'href="https://beispiel.test"' in fund["html"]
    for boese in ("script", "onerror", "onclick", "javascript:", "alert"):
        assert boese not in fund["html"]


def test_eine_signatur_im_zitat_zaehlt_nicht():
    fremd = '<blockquote><div id="Signature">Fremde Firma</div></blockquote>'
    assert signatur.finde([f"<body><p>Danke</p>{fremd}</body>"]) is None
    gmail_ = '<div class="gmail_quote"><div class="gmail_signature">Fremde</div></div>'
    assert signatur.finde([f'<body><div>Hi</div><div class="gmail_signature">Meine<br>Firma</div>{gmail_}</body>'])["text"] == "Meine\nFirma"


def test_die_haeufigste_signatur_gewinnt_und_handy_gruesse_fallen_weg():
    alt = '<div id="Signature">Alte Signatur</div>'
    handy = '<div id="Signature">Gesendet von Outlook für iOS</div>'
    fund = signatur.finde([mail("a", alt), mail("b"), mail("c"), mail("d", handy)])
    assert fund["nummer"] == 1 and "Salem Beispiel" in fund["text"]
    assert signatur.finde([mail("d", handy)]) is None


def test_ohne_kennzeichen_gilt_der_schluss_der_in_drei_mails_gleich_ist():
    schluss = '<p>Mit freundlichen Grüßen</p><p><b style="color:#c00">Salem Beispiel</b></p><p><img src="cid:bild1"></p><p>Tel. 030 123</p>'
    zitat = "<hr><p>Von: jemand</p><p>Tel. 030 999</p>"
    mails = [f"<body><div class='WordSection1'><p>Text {n}</p>{schluss}{zitat if n == 1 else ''}</div></body>" for n in range(3)]
    fund = signatur.finde(mails + ["<body><p>Kurz</p></body>"])
    assert fund["text"] == "Mit freundlichen Grüßen\nSalem Beispiel\nTel. 030 123" and fund["cids"] == ["bild1"]
    assert "Text" not in fund["text"] and "#c00" in fund["html"]
    assert signatur.finde(mails[:2]) is None                    # zwei Mails reichen nicht
    assert signatur.finde(["<p>Ok</p>", "<p>Ok</p>", "<p>Ok</p>"]) is None


def test_anhaengen_laesst_den_doppelten_namen_weg_und_deutet_den_entwurf_nie_als_html():
    sig = {"html": "<div>SIG</div>", "text": "Salem Beispiel\nGeschäftsführer"}
    fertig = signatur.haenge_an("Hallo <b>Jonas</b>,\n\nbis morgen.\n\nMit freundlichen Grüßen\nSalem\n", sig)
    assert fertig["text"] == "Hallo <b>Jonas</b>,\n\nbis morgen.\n\nMit freundlichen Grüßen\n\nSalem Beispiel\nGeschäftsführer"
    assert "&lt;b&gt;Jonas" in fertig["html"] and fertig["html"].endswith("<div>SIG</div>") and ">Salem<" not in fertig["html"]
    mit_gruss = {"html": "", "text": "Mit freundlichen Grüßen\nSalem Beispiel"}
    assert signatur.ohne_doppelten_schluss("Bis dann.\n\nMit freundlichen Grüßen\nSalem", mit_gruss["text"]) == "Bis dann."


def test_saeubern_laesst_nur_erlaubte_bilder_und_stile():
    roh = '<p style="background:url(http://x)">a</p><img src="http://unsicher/x.png"><img src="data:image/png;base64,AAAA"><iframe src="x"></iframe>'
    sauber = signatur.saeubere(roh)
    assert "url(" not in sauber and "unsicher" not in sauber and "iframe" not in sauber and "data:image/png" in sauber
