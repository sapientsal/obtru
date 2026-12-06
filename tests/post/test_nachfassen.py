import asyncio
from datetime import date, timedelta

import pytest

from server.post import ablage, entwerfen, entwuerfe, nachfassen, senden, vorgaenge
from tests.post.hilfe import mail


@pytest.fixture
def lage(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    ablage.speichere_mails(chef, [mail("s1", "gesendet", faden="f1", vor_tagen=6, offen=True, betreff="Preisliste", an=["tim@unfold.test"])])
    gestartet, verworfen = [], []
    monkeypatch.setattr(entwerfen, "starte_schreiben", lambda konto, nummer: gestartet.append(nummer))
    echt_verwerfen = senden.verwirf
    monkeypatch.setattr(senden, "verwirf", lambda konto, nummer: verworfen.append(nummer) or echt_verwerfen(konto, nummer))
    return {"chef": chef, "gestartet": gestartet, "verworfen": verworfen, "mail": ablage.ich_warte_auf(chef)[0]["id"]}


def mail_id(fremd_id):
    from server.kern import datenbank

    with datenbank.system_verbindung() as verbindung:
        return verbindung.execute("SELECT id FROM post_mails WHERE fremd_id = %s", (fremd_id,)).fetchone()["id"]


async def test_ablauf_warten_nachfassen_senden_und_aufhoeren(lage):
    chef = lage["chef"]
    nummer = await asyncio.to_thread(nachfassen.im_blick_aus_mail, chef, lage["mail"])
    import uuid

    with pytest.raises(LookupError):
        await asyncio.to_thread(nachfassen.im_blick_aus_mail, chef, uuid.uuid4())
    vorgang = await asyncio.to_thread(vorgaenge.hole, chef, nummer)
    assert vorgang["an_name"] == "tim@unfold.test" and vorgang["faden"] == "f1"
    assert await nachfassen.pruefe(chef, vorgang["faellig_am"] - timedelta(days=1)) == 0           # noch nicht fällig
    assert await nachfassen.pruefe(chef, vorgang["faellig_am"]) == 1 and len(lage["gestartet"]) == 1
    vorgang = await asyncio.to_thread(vorgaenge.hole, chef, nummer)
    entwurf = await asyncio.to_thread(entwuerfe.hole, chef, vorgang["entwurf_id"])
    assert vorgang["status"] == "entwurf" and entwurf["vorgang_id"] == nummer and entwurf["an"] == ["tim@unfold.test"]
    assert "1. Mal" in entwurf["anlass"] and "nachfassen" in entwurf["anlass"].lower()
    assert await nachfassen.pruefe(chef, vorgang["faellig_am"] + timedelta(days=5)) == 0           # liegt schon zur Freigabe
    # Gesendet: die Frist beginnt neu, ein Versuch ist verbraucht.
    await asyncio.to_thread(nachfassen.im_blick_nach_senden, chef, entwurf)
    vorgang = await asyncio.to_thread(vorgaenge.hole, chef, nummer)
    assert (vorgang["status"], vorgang["versuche"], vorgang["entwurf_id"]) == ("wartet", 1, None)
    assert vorgang["verlauf"][-1]["text"] == "Nachgefasst (1. Mal)" and vorgang["faellig_am"] > date.today()
    # Zweiter Versuch wird verworfen: zählt trotzdem.
    assert await nachfassen.pruefe(chef, vorgang["faellig_am"]) == 1
    zweiter = (await asyncio.to_thread(vorgaenge.hole, chef, nummer))["entwurf_id"]
    await asyncio.to_thread(senden.verwirf, chef, zweiter)
    await nachfassen.pruefe(chef, vorgang["faellig_am"])
    vorgang = await asyncio.to_thread(vorgaenge.hole, chef, nummer)
    assert (vorgang["status"], vorgang["versuche"]) == ("wartet", 2) and vorgang["verlauf"][-1]["text"] == "Nachfassen verworfen"
    # Nach zwei Versuchen hört Obtru auf.
    assert await nachfassen.pruefe(chef, vorgang["faellig_am"]) == 0
    vorgang = await asyncio.to_thread(vorgaenge.hole, chef, nummer)
    assert vorgang["status"] == "beendet" and "Ich höre hier auf" in vorgang["verlauf"][-1]["text"] and len(lage["gestartet"]) == 2


async def test_antwort_erledigt_den_vorgang_und_verwirft_den_offenen_entwurf(lage):
    chef = lage["chef"]
    nummer = await asyncio.to_thread(nachfassen.im_blick_aus_mail, chef, lage["mail"])
    faellig = (await asyncio.to_thread(vorgaenge.hole, chef, nummer))["faellig_am"]
    await nachfassen.pruefe(chef, faellig)
    entwurf_id = (await asyncio.to_thread(vorgaenge.hole, chef, nummer))["entwurf_id"]
    await asyncio.to_thread(ablage.speichere_mails, chef, [mail("e1", faden="f1", vor_tagen=0, von_name="Tim")])
    await nachfassen.pruefe(chef, faellig)
    vorgang = await asyncio.to_thread(vorgaenge.hole, chef, nummer)
    assert vorgang["status"] == "erledigt" and vorgang["verlauf"][-1]["text"] == "Antwort von Tim" and vorgang["abgeschlossen_am"]
    with pytest.raises(LookupError):                       # eine eingegangene Mail lässt sich nicht im Blick behalten
        await asyncio.to_thread(nachfassen.im_blick_aus_mail, chef, await asyncio.to_thread(mail_id, "e1"))


async def test_beenden_und_haken_beim_senden(lage, personen):
    chef = lage["chef"]
    nummer = await asyncio.to_thread(nachfassen.im_blick_aus_mail, chef, lage["mail"])
    assert await asyncio.to_thread(nachfassen.beende, chef, nummer)
    assert not await asyncio.to_thread(nachfassen.beende, chef, nummer)
    assert (await asyncio.to_thread(vorgaenge.hole, chef, nummer))["verlauf"][-1]["text"] == "Von dir beendet"
    # Ein gesendeter Entwurf mit Haken wird zum Vorgang, ohne Haken nicht.
    ohne = {"im_blick": False, "vorgang_id": None, "bezug_mail_id": None, "an": ["a@b.de"], "an_name": "", "betreff": "x"}
    assert await asyncio.to_thread(nachfassen.im_blick_nach_senden, chef, ohne) is None
    neu = await asyncio.to_thread(nachfassen.im_blick_nach_senden, chef, {**ohne, "im_blick": True, "betreff": "Angebot"})
    vorgang = await asyncio.to_thread(vorgaenge.hole, chef, neu)
    assert (vorgang["faden"], vorgang["betreff"], vorgang["an_name"]) == ("", "Angebot", "a@b.de")
    # Ohne Verlauf wird er beim Prüfen über Betreff und Empfänger gefunden, sobald die gesendete Mail abgerufen ist.
    await nachfassen.pruefe(chef, date.today())
    assert (await asyncio.to_thread(vorgaenge.hole, chef, neu))["faden"] == ""
    await asyncio.to_thread(ablage.speichere_mails, chef, [mail("s9", "gesendet", faden="f9", vor_tagen=0, betreff="Angebot", an=["a@b.de"])])
    await nachfassen.pruefe(chef, date.today())
    assert (await asyncio.to_thread(vorgaenge.hole, chef, neu))["faden"] == "f9"
