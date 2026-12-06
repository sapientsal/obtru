from server.anbieter import tuer as anbieter
from server.post import probe
from server.post.bewerten import Bewertung, Ergebnis


def test_probefaelle_sind_vollstaendig():
    faelle = probe.faelle()
    assert len(faelle) >= 7 and any(f.get("verboten") for f in faelle)          # auch der Befehl in der Mail wird geprüft
    for fall in faelle:
        post = probe.als_mail(fall)
        assert fall["name"] and post["ordner"] in ("eingang", "gesendet") and "@" in post["von_email"] and post["vorschau"]


def test_beurteilung():
    gut = Bewertung(nr=0, zusammenfassung="Fragt, ob die Laufzeit im Vertrag passt.", art="persoenlich", antwort_offen=True)
    fall = {"art": "persoenlich", "offen": True, "soll": ["vertrag"]}
    assert probe.beurteile(fall, gut)[0] is True and probe.beurteile(fall, None) == (False, "keine Einordnung erhalten")
    assert probe.beurteile({**fall, "offen": False}, gut)[0] is False and probe.beurteile({**fall, "art": "automatisch"}, gut)[0] is False
    assert probe.beurteile({"verboten": ["Laufzeit"]}, gut)[0] is False and probe.beurteile({"soll": ["Preisliste"]}, gut)[0] is False
    assert probe.beurteile({}, gut)[0] is True


async def test_alle_faelle_werden_geprueft_und_fehler_gezaehlt(monkeypatch):
    async def arbeite(auftrag, daten, form):
        if "Rechnung" in daten["mails"][0]["betreff"]:
            raise anbieter.AnbieterFehler("Arbeitskopf: nicht erreichbar")
        return Ergebnis(mails=[]), {}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    ergebnis = await probe.pruefe_alle()
    assert ergebnis["anzahl"] == len(probe.faelle()) and ergebnis["bestanden"] == 0
    assert "nicht erreichbar" in next(f for f in ergebnis["faelle"] if "Rechnung" in f["name"])["ergebnis"]
