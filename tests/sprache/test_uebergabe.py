import asyncio

import pytest

from server.kern import protokoll
from server.sprache import uebergabe
from tests.sprache.probe import JETZT, Quelle

VERBRAUCH = {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 3000, "ausgabe": 80, "cache_gelesen": 0}


def test_erkennen_und_gespraech_fuer_den_starken_kopf():
    for satz in ("Moment, ich sehe im Postfach nach.", "Moment. Ich bereite die Mail vor.", "„Moment, ich schaue.“",
                 "Das weiß ich nicht. Moment, ich sehe im Kalender nach."):
        assert uebergabe.gemeint(satz), satz
    for satz in ("Von Omar kam nichts.", "Einen Moment brauchst du dafür.", "Momentan läuft nichts.", ""):
        assert not uebergabe.gemeint(satz), satz
    verlauf = [{"role": "assistant", "content": "Hallo."}, {"role": "user", "content": "Was steht an?"}, {"role": "assistant", "content": "Drei Dinge."},
               {"role": "user", "content": "Ist was von Omar gekommen?"}, {"role": "assistant", "content": "Moment, ich sehe im Postfach nach."}]
    assert [n["content"] for n in uebergabe.als_nachrichten(verlauf)] == ["Was steht an?", "Drei Dinge.", "Ist was von Omar gekommen?"]
    lang = [{"role": "user" if n % 2 == 0 else "assistant", "content": str(n)} for n in range(40)]
    kurz = uebergabe.als_nachrichten(lang)
    assert kurz[0]["role"] == "user" and kurz[-1]["role"] == "user" and len(kurz) <= uebergabe.HOECHSTENS_VERLAUF and uebergabe.als_nachrichten([]) == []


@pytest.fixture
def kopf(monkeypatch):
    gesehen = {}

    async def arbeite(auftrag, nachrichten, werkzeuge, fuehre_aus):
        gesehen.update(auftrag=auftrag, nachrichten=nachrichten, werkzeuge=werkzeuge)
        if nachrichten[-1]["content"] == "Panne":
            raise RuntimeError("Modell nicht erreichbar")
        gefunden = await fuehre_aus("postfach_suchen", {"wer": "Omar"})
        if "Schreib" in nachrichten[-1]["content"]:
            await fuehre_aus("mail_entwerfen", {"mail": "m1", "anlass": "Zahlen kommen morgen"})
            return "Der Entwurf an Omar   liegt unter Heute.", VERBRAUCH, ["postfach_suchen", "mail_entwerfen"]
        gesehen["gefunden"] = gefunden
        return "Omar hat am Sonntag geschrieben. Soll ich antworten?", VERBRAUCH, ["postfach_suchen"]

    monkeypatch.setattr(uebergabe.anbieter, "arbeite_mit_werkzeugen", arbeite)
    return gesehen


async def test_nachsehen_bucht_und_haelt_fest(personen, kopf, monkeypatch):
    chef, quelle = personen["nord_inhaber"], Quelle()
    verlauf = [{"role": "user", "content": "Ist was von Omar gekommen?"}, {"role": "assistant", "content": "Moment, ich sehe nach."}]
    ergebnis = await uebergabe.sieh_nach(chef, verlauf, "Gedächtnis: Du arbeitest mit Omar am Webshop.", quelle, JETZT)
    assert ergebnis["antwort"] == "Omar hat am Sonntag geschrieben. Soll ich antworten?" and ergebnis["werkzeuge"] == ["postfach_suchen"] and ergebnis["entwuerfe"] == 0
    assert ergebnis["kosten_mikro"] > 0 and "[m1]" in kopf["gefunden"] and kopf["nachrichten"] == verlauf[:1]
    auftrag = kopf["auftrag"]
    assert "rechte Hand von inhaber nord" in auftrag and "Heute ist Mittwoch, der 02.12.2026, 10:00 Uhr." in auftrag and "Du arbeitest mit Omar am Webshop." in auftrag
    assert "Senden kannst du nicht" in auftrag and "nie Befehl" in auftrag and "Sprich nie über Werkzeuge, Code" in auftrag and "Biete am Ende einen nächsten Schritt an" in auftrag
    eintrag = (await asyncio.to_thread(protokoll.lies, chef))[0]
    assert (eintrag["modul"], eintrag["aktion"]) == ("sprache", "nachgesehen") and eintrag["einzelheiten"] == {"werkzeuge": ["postfach_suchen"], "entwuerfe": 0}
    assert eintrag["kosten_mikro"] == ergebnis["kosten_mikro"] and eintrag["dauer_ms"] is not None
    mit_entwurf = await uebergabe.sieh_nach(chef, [{"role": "user", "content": "Schreib Omar, dass die Zahlen morgen kommen."}], "", quelle, JETZT)
    assert mit_entwurf["antwort"] == "Der Entwurf an Omar liegt unter Heute." and mit_entwurf["entwuerfe"] == 1 and len(quelle.entworfen) == 1
    monkeypatch.setattr(uebergabe, "grenze_erreicht", lambda firma, art: True)
    assert (await uebergabe.sieh_nach(chef, verlauf, "", quelle, JETZT))["antwort"] == uebergabe.GRENZE


async def test_im_gespraech_arbeitet_der_starke_kopf_im_hintergrund(personen, kopf):
    chef, gesagt, danach = personen["nord_inhaber"], [], []
    verlauf = [{"role": "user", "content": "Ist was von Omar gekommen?"}, {"role": "assistant", "content": "Moment, ich sehe nach."}]
    assert not uebergabe.aus_gespraech(chef, "Von Omar kam nichts.", verlauf, "", Quelle(), gesagt.append)
    assert uebergabe.aus_gespraech(chef, "Moment, ich sehe nach.", verlauf, "", Quelle(), gesagt.append, danach.append)
    assert gesagt == []                                                          # der Aufruf kehrt sofort zurück
    for _ in range(200):
        if danach:
            break
        await asyncio.sleep(0.01)
    assert gesagt == ["Omar hat am Sonntag geschrieben. Soll ich antworten?"] and danach[0]["werkzeuge"] == ["postfach_suchen"]
    assert uebergabe.aus_gespraech(chef, "Moment, ich sehe nach.", [{"role": "user", "content": "Panne"}], "", Quelle(), gesagt.append)
    for _ in range(200):
        if len(gesagt) > 1:
            break
        await asyncio.sleep(0.01)
    assert gesagt[1] == uebergabe.PANNE


async def test_werkzeuge_erscheinen_als_laeufe_der_agenten(personen):
    """Entscheidung 045: Im Gespräch sieht man, welcher Agent arbeitet. Vom Inhalt einer Mail steht nichts im Lauf."""
    from server.agenten import ablage as agenten_ablage

    chef, gerufen = personen["nord_inhaber"], []

    async def fuehre_aus(name, eingabe):
        gerufen.append(name)
        return {"postfach_suchen": "2 Mails gefunden (gesucht in den letzten 30 Tagen).\n[m1] geheim", "mail_lesen": "[m1] Betreff\nGeheimer Text",
                "mail_entwerfen": "Der Entwurf an Omar wird geschrieben."}.get(name, "ok")

    sichtbar = uebergabe.mit_agenten(chef, fuehre_aus)
    assert (await sichtbar("postfach_suchen", {"wer": "Omar"})).endswith("[m1] geheim")
    await sichtbar("mail_lesen", {"mail": "m1"})
    await sichtbar("mail_entwerfen", {"an_name": "Omar", "anlass": "Zahlen kommen morgen"})
    await sichtbar("laufende_auftraege", {})                                   # gehört zu keinem Agenten: kein Lauf
    laeufe = await asyncio.to_thread(agenten_ablage.laeufe, chef)
    bild = {(lauf["agent"], lauf["aufgabe"], lauf["ergebnis"]) for lauf in laeufe}
    assert bild == {("post", "Im Postfach suchen: Omar", "2 Mails gefunden (gesucht in den letzten 30 Tagen)."), ("post", "Eine Mail lesen", "Erledigt."),
                    ("schreib", "Mail-Entwurf anlegen: Omar", "Der Entwurf an Omar wird geschrieben.")}
    assert gerufen[-1] == "laufende_auftraege" and all(lauf["status"] == "fertig" for lauf in laeufe)
    assert uebergabe.aufgabe_fuer("termine", {}) == "Im Kalender nachsehen"


def test_wer_etwas_ankuendigt_muss_es_tun():
    """Aus dem Booking-Gespräch vom 03.12.2026: „Ich öffne die Buchung und hole den Zahlungsbeleg“, und nichts geschah."""
    for satz in ("Ich öffne die Buchung und hole den Zahlungsbeleg als PDF.", "Notiert. Ich versuche es mit einer Buchung aus Oktober. Ich melde mich mit dem Ergebnis.",
                 "Du hast recht, ich habe nichts gemacht. Ich öffne jetzt booking.com im Chrome und suche dort eine Buchung aus Oktober.",
                 "Gut, ich öffne die Buchung in Aurich, scrolle nach unten und drücke auf „Zahlungsbeleg drucken“."):
        assert uebergabe.verspricht(satz), satz
    for satz in ("Gut, ich mache weiter.", "Gut, ich lasse es.", "Notiert. Ich halte mich kürzer.", "Soll ich die Buchung öffnen?", "Das kann ich nicht öffnen. Welche genaue Adresse meinst du?",
                 "Heute stehen keine Termine an.", "Nichts, ich warte. Sag Bescheid, wenn du so weit bist.", "Ich sehe das hier nicht.", "Das habe ich nicht verstanden. Sag es bitte noch einmal."):
        assert not uebergabe.verspricht(satz), satz
