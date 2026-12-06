from datetime import datetime, timedelta

from server.sprache import probequelle, pruefsatz, werkzeuge

JETZT = datetime(2026, 12, 2, 10, 0, tzinfo=werkzeuge.ORT)


async def test_probe_postfach_fuer_den_pruefsatz():
    _, _, daten = pruefsatz.faelle()
    probe = probequelle.Probe(daten, JETZT, auftraege="fertig")
    assert [l["name"] for l in await probe.postfach_lage()] == ["Geschäftlich"]
    von_omar = await probe.suche_mails("", "Omar", 30, "")
    assert [m["betreff"] for m in von_omar] == ["Zahlen vom November", "Preisliste"] and von_omar[0]["zeit"] == JETZT - timedelta(days=3)
    assert [m["betreff"] for m in await probe.suche_mails("", "omar", 7, "eingang")] == ["Zahlen vom November"]
    assert await probe.suche_mails("", "Schneider", 30, "") == [] and len(await probe.suche_mails("", "", 30, "")) == 7
    assert [m["von_name"] for m in await probe.suche_mails("Vertragsentwurf", "", 30, "")] == ["Dirk Hoffmann"]
    assert "Abschlüsse je Team" in (await probe.lies_mail(von_omar[0]["id"]))["text"] and await probe.lies_mail("gibt-es-nicht") is None
    assert [t["titel"] for t in await probe.termine(JETZT.date(), 7)] == ["Abstimmung mit Omar", "Bank: Kreditgespräch"]
    assert await probe.termine(JETZT.date(), 1) == [] and (await probe.auftraege())[0]["stand"].startswith("fertig")
    assert (await probe.hole_neu())[0][0].startswith("- heute 09:58 von Frau Keller")
    assert (await probe.entwirf("Kommt morgen", von_omar[0]["id"], [], "")).startswith("Der Entwurf an Omar Hassan wird geschrieben")
    assert (await probe.entwirf("Preisliste", None, [], "Tim")).startswith("Der Entwurf an Tim")
    assert "keine Mail-Adresse" in await probe.entwirf("x", None, [], "")
    assert probe.entworfen == ["Antwort an Omar Hassan: Kommt morgen", "Neue Mail an Tim: Preisliste"]
    ohne = probequelle.Probe(daten, JETZT, postfach=False)
    assert await ohne.postfach_lage() == [] and await ohne.suche_mails("", "", 30, "") == [] and await ohne.auftraege() == []
    assert "kein Postfach verbunden" in await ohne.entwirf("x", None, ["a@b.de"], "")
    kasten = werkzeuge.Kasten(probe, JETZT)                              # dieselben Werkzeuge wie im Betrieb
    assert "[m1] Sonntag, 29.11. 10:00 · von Omar Hassan · Zahlen vom November" in await kasten.fuehre_aus("postfach_suchen", {"wer": "Omar"})


async def test_probe_merkt_sich_was_an_den_browser_agenten_ging():
    from datetime import datetime

    from server.sprache.probequelle import Probe

    probe = Probe({"mails": [], "termine": [], "auftraege": {}}, datetime(2026, 12, 2, 10, 0))
    assert "läuft jetzt im Chrome" in await probe.im_chrome("Hol die Belege", "booking.com") and probe.chrome == [("Hol die Belege", "booking.com")]


async def test_im_probe_postfach_laesst_sich_ein_entwurf_verwerfen():
    from server.sprache import probequelle
    probe = next(wert for wert in vars(probequelle).values() if isinstance(wert, type) and hasattr(wert, "verwirf_entwurf"))
    quelle = probe.__new__(probe)
    quelle.entworfen = ["Neue Mail an Tim: Preisliste", "Neue Mail an Omar: Termin"]
    assert "kein eindeutiger" in await quelle.verwirf_entwurf("") and "kein eindeutiger" in await quelle.verwirf_entwurf("Jonas")
    assert "Verworfen: 1" in await quelle.verwirf_entwurf("tim") and quelle.entworfen == ["Neue Mail an Omar: Termin"]
