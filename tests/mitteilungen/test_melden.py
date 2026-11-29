from datetime import datetime

from server.mitteilungen import ablage, melden
from tests.mitteilungen.conftest import abo

MITTAGS = datetime(2026, 11, 30, 12, 0)
NACHTS = datetime(2026, 11, 30, 23, 30)


def melde_an(konto, *geraete):
    for g in geraete:
        ablage.speichere_abo(konto, g["endpunkt"], g["p256dh"], g["auth"], g["geraet"])


def test_ruhezeit():
    assert melden.ist_ruhezeit(23, 21, 7) and melden.ist_ruhezeit(6, 21, 7) and not melden.ist_ruhezeit(7, 21, 7)
    assert melden.ist_ruhezeit(13, 12, 14) and not melden.ist_ruhezeit(14, 12, 14) and not melden.ist_ruhezeit(3, 5, 5)


def test_an_alle_geraete_einmal_und_abgemeldete_fallen_weg(personen, mit_tresor, push):
    chef = personen["nord_inhaber"]
    gesendet, weg = push
    assert melden.melde(chef, "braucht_dich", "3 Mails liegen bereit", "", "angebote", "a:1", MITTAGS) == "ohne_geraet"
    melde_an(chef, abo(1), abo(2))
    weg.add(abo(2)["endpunkt"])
    assert melden.melde(chef, "antworten", "König hat Interesse", "5 Corsa", "angebote", "antwort:1", MITTAGS) == "gesendet"
    assert gesendet == [("https://web.push.apple.com/geraet-1", {"titel": "König hat Interesse", "text": "5 Corsa", "ziel": "angebote",
                                                                 "art": "antworten"})]
    assert [a["geraet"] for a in ablage.abos(chef)] == ["iPhone 1"]          # das abgemeldete Gerät ist weg
    assert melden.melde(chef, "antworten", "König hat Interesse", "5 Corsa", "angebote", "antwort:1", MITTAGS) == "schon_gemeldet"
    assert len(gesendet) == 1


def test_still_nachts_und_ausgeschaltete_arten_und_drosseln(personen, mit_tresor, push, monkeypatch):
    chef = personen["nord_inhaber"]
    gesendet, _ = push
    melde_an(chef, abo(1))
    assert melden.melde(chef, "fehler", "Post-Agent: Senden", "", "agenten", "f:1", NACHTS) == "still"
    ablage.setze_einstellungen(chef, ["fehler"], 21, 7)
    assert melden.melde(chef, "fehler", "Post-Agent: Senden", "", "agenten", "f:2", MITTAGS) == "still"
    monkeypatch.setattr(melden, "HOECHSTENS_JE_STUNDE", 2)
    assert [melden.melde(chef, "braucht_dich", f"Nr {n}", "", "heute", f"b:{n}", MITTAGS) for n in range(3)] == ["gesendet", "gesendet", "gedrosselt"]
    assert len(gesendet) == 2
    assert melden.melde(chef, "probe", "Probe", "", "heute", "p:1", NACHTS) == "gesendet"          # die Probe kommt immer


def test_wirft_nie(personen, monkeypatch):
    def kaputt(*a):
        raise RuntimeError("Datenbank weg")

    monkeypatch.setattr(melden, "entscheide", kaputt)
    assert melden.melde(personen["nord_inhaber"], "fehler", "x") == "fehler"
