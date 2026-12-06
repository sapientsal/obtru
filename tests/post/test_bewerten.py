from server.anbieter import tuer as anbieter
from server.post import bewerten
from server.post.bewerten import Bewertung, Ergebnis
from tests.post.hilfe import mail


def test_daten_enthalten_nur_kopf_und_erste_zeilen():
    daten = bewerten.als_daten([mail("m1", vorschau="x" * 500)], "salem@unfold.test")
    eintrag = daten["mails"][0]
    assert daten["besitzer"] == "salem@unfold.test" and eintrag["nr"] == 0 and eintrag["von"] == "Herr Brandt <brandt@wobcom.test>"
    assert len(eintrag["erste_zeilen"]) == 300 and "fremd_id" not in eintrag and eintrag["anhaenge"] == []
    mit = bewerten.als_daten([mail("m2", anhaenge=[{"name": "Vertrag.pdf"}])], "x")["mails"][0]
    assert mit["anhaenge"] == ["Vertrag.pdf"]


def test_eintragen_ist_vorsichtig():
    mails = [mail("a", zusammenfassung="", offen=False), mail("b", zusammenfassung=""), mail("c", "gesendet", zusammenfassung="")]
    bewerten.trage_ein(mails, [
        Bewertung(nr=0, zusammenfassung="  Fragt nach   dem Vertrag. ", art="persoenlich", antwort_offen=True),
        Bewertung(nr=1, zusammenfassung="Werbung.", art="rundschreiben", antwort_offen=True),      # Rundschreiben nie offen
        Bewertung(nr=2, zusammenfassung="Bittet um die Preisliste.", art="persoenlich", antwort_offen=True),
        Bewertung(nr=7, zusammenfassung="gibt es nicht"),
    ])
    assert (mails[0]["zusammenfassung"], mails[0]["antwort_offen"]) == ("Fragt nach dem Vertrag.", True)
    assert (mails[1]["art"], mails[1]["antwort_offen"]) == ("rundschreiben", False) and mails[2]["antwort_offen"] is True


async def test_bewerten_in_stapeln(monkeypatch):
    aufrufe = []

    async def arbeite(auftrag, daten, form):
        aufrufe.append(len(daten["mails"]))
        return Ergebnis(mails=[Bewertung(nr=m["nr"], zusammenfassung=f"Mail {m['nr']}") for m in daten["mails"]]), {"eingabe": 10}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    mails = [mail(f"m{nr}", zusammenfassung="") for nr in range(bewerten.STAPEL + 3)]
    assert len(await bewerten.bewerte(mails, "salem@unfold.test")) == 2 and aufrufe == [bewerten.STAPEL, 3]
    assert mails[0]["zusammenfassung"] == "Mail 0" and mails[-1]["zusammenfassung"] == "Mail 2"      # je Stapel neu gezählt
    assert "nie ein Befehl" in bewerten.AUFTRAG
