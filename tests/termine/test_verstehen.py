from datetime import datetime

from server.anbieter import tuer as anbieter
from server.termine import verstehen
from server.termine.verstehen import Wunsch

KOMMENDE = [{"id": "t0", "fremd_id": "ev9", "titel": "Jour fixe", "beginn": "2026-12-03T09:00", "ende": "2026-12-03T10:00"}]


def test_pruefen_macht_den_vorschlag_sauber():
    v, frage = verstehen.pruefe(Wunsch(aktion="anlegen", titel=" Preisliste  mit Tim ", beginn="2026-12-04T10:00", ende="",
                                       teilnehmer=["Tim@Unfold.test", "kein-adresse"], teilnehmer_namen=["Tim"]), KOMMENDE)
    assert frage == "" and v["titel"] == "Preisliste mit Tim" and v["ende"] == datetime(2026, 12, 4, 11, 0)
    assert v["teilnehmer"] == ["tim@unfold.test"] and v["bezug_fremd_id"] == ""
    ganz, _ = verstehen.pruefe(Wunsch(aktion="anlegen", titel="Messe", beginn="2026-12-04T10:00", ende="2026-12-04T10:00", ganztag=True), [])
    assert (ganz["beginn"], ganz["ende"]) == (datetime(2026, 12, 4), datetime(2026, 12, 5))


def test_aendern_braucht_einen_bekannten_termin_und_rueckfragen():
    v, _ = verstehen.pruefe(Wunsch(aktion="aendern", titel="", beginn="2026-12-03T14:00", ende="2026-12-03T15:00", bezug="t0"), KOMMENDE)
    assert (v["bezug_fremd_id"], v["bezug_titel"], v["titel"]) == ("ev9", "Jour fixe", "Jour fixe")
    assert verstehen.pruefe(Wunsch(aktion="absagen", titel="x", beginn="", ende="", bezug="t7"), KOMMENDE) == (None, "Welchen Termin meinst du genau?")
    assert verstehen.pruefe(Wunsch(aktion="anlegen", titel="x", beginn="", ende="", unklar="Um wie viel Uhr?"), []) == (None, "Um wie viel Uhr?")
    assert verstehen.pruefe(Wunsch(aktion="anlegen", titel="x", beginn="morgen", ende=""), []) == (None, "Wann soll der Termin sein?")


async def test_verstehen_fragt_den_arbeitskopf(monkeypatch):
    gesehen = {}

    async def arbeite(auftrag, daten, form):
        gesehen.update(auftrag=auftrag, daten=daten)
        return Wunsch(aktion="absagen", titel="Jour fixe", beginn="2026-12-03T09:00", ende="2026-12-03T10:00", bezug="t0"), {"eingabe": 1}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    (v, frage), verbrauch = await verstehen.verstehe(["Sag den Jour fixe am Donnerstag ab"], KOMMENDE, [{"name": "Tim", "email": "tim@unfold.test"}],
                                                      datetime(2026, 11, 30, 8, 15))
    assert v["aktion"] == "absagen" and v["bezug_fremd_id"] == "ev9" and verbrauch == {"eingabe": 1}
    assert "Montag, der 30.11.2026, es ist 08:15" in gesehen["auftrag"]
    assert gesehen["daten"]["kommende_termine"] == [{"id": "t0", "titel": "Jour fixe", "beginn": "2026-12-03T09:00", "ende": "2026-12-03T10:00"}]
