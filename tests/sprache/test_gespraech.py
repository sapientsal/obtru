import asyncio

import pytest

from server.anbieter.tuer import BEGINN, ENDE, FAST_ENDE, WEITER, ZWISCHEN, Zuhoerereignis
from server.sprache.gespraech import Gespraech
from tests.sprache.hilfe import FalscherDenker, FalscherSprecher, FalscherZuhoerer, Uhr


class Aufbau:
    def __init__(self, voreilig=False, **denker):
        self.uhr = Uhr()
        self.ton, self.meldungen, self.berichte = [], [], []
        self.denker = FalscherDenker(uhr=self.uhr, **denker)
        self.sprecher = FalscherSprecher(uhr=self.uhr)
        self.gespraech = Gespraech(
            FalscherZuhoerer(), self.denker, self.sprecher, "Anweisung",
            sende_ton=self._ton, melde=self._melde, bei_antwort=self._bericht,
            voreilig=voreilig, uhr=self.uhr,
        )

    async def _ton(self, daten):
        self.ton.append(daten)

    async def _melde(self, meldung):
        self.meldungen.append(meldung)

    async def _bericht(self, bericht):
        self.berichte.append(bericht)

    async def sag(self, art, text=""):
        await self.gespraech.verarbeite(Zuhoerereignis(art, text))

    async def warte(self):
        while self.gespraech.lauf and self.gespraech.lauf.aufgabe and not self.gespraech.lauf.aufgabe.done():
            await asyncio.sleep(0)
        await asyncio.sleep(0)

    def arten(self):
        return [meldung["art"] for meldung in self.meldungen]


async def test_frage_wird_satzweise_beantwortet_und_gemerkt():
    a = Aufbau()
    await a.sag(BEGINN)
    await a.sag(ZWISCHEN, "Was ist")
    await a.sag(ENDE, "Was ist heute wichtig?")
    await a.warte()
    assert a.ton == ["<Guten Morgen.>".encode(), "<Heute ist viel los.>".encode()]
    assert a.arten()[:6] == ["stopp", "hoert", "gehoert", "gehoert", "denkt", "spricht"]
    assert a.arten()[-1] == "antwort_fertig"
    assert a.meldungen[-2] == {"art": "ton", "zeichen": 33}       # der Text läuft exakt mit dem Ton mit, bis zum letzten Buchstaben
    assert {"art": "antwort_text", "text": "Guten Morgen. Heute ist viel los."} in a.meldungen
    stelle = a.arten().index("ton")
    assert a.arten()[stelle - 1] in ("spricht", "antwort_text")   # Text und Marke kommen vor dem Ton
    assert a.gespraech.verlauf == [
        {"role": "user", "content": "Was ist heute wichtig?"},
        {"role": "assistant", "content": "Guten Morgen. Heute ist viel los."},
    ]
    assert a.berichte[0]["abgebrochen"] is False and a.berichte[0]["kopf"] == "probe"


async def test_zweite_frage_kennt_die_erste():
    a = Aufbau()
    await a.sag(ENDE, "Erste Frage?")
    await a.warte()
    await a.sag(ENDE, "Zweite Frage?")
    await a.warte()
    assert [n["content"] for n in a.denker.aufrufe[1][1]] == [
        "Erste Frage?", "Guten Morgen. Heute ist viel los.", "Zweite Frage?"]


async def test_antwortzeit_wird_ab_dem_letzten_gesprochenen_ton_gemessen():
    a = Aufbau(dauer=0.5, stuecke=("Guten Morgen.",))
    a.sprecher.dauer = 0.1
    laut = bytes([0, 40]) * 160
    await a.gespraech.ton(laut)            # zuletzt gesprochen bei 100.0
    a.uhr.zeit = 100.3                     # Ende erkannt nach 0,3 s
    await a.sag(ENDE, "Frage?")
    await a.warte()
    assert a.berichte[0]["schritte"] == {
        "ende_erkennen": 0.3, "denken": 0.5, "stimme": 0.1, "antwortzeit": 0.9}


async def test_reinreden_stoppt_die_antwort_sofort():
    a = Aufbau()
    a.sprecher.haengt = asyncio.Event()    # die Stimme ist mitten im ersten Satz
    await a.sag(ENDE, "Erzähl mir alles.")
    for _ in range(10):
        await asyncio.sleep(0)
    assert len(a.ton) == 1
    await a.sag(BEGINN)
    assert a.gespraech.lauf is None
    assert "stopp" in a.arten()
    assert a.berichte[0]["abgebrochen"] is True
    assert len(a.ton) == 1                 # danach kommt kein Ton mehr
    assert a.gespraech.verlauf[0]["content"] == "Erzähl mir alles."


async def test_abbruch_vor_dem_ersten_ton_wird_nicht_gemerkt():
    a = Aufbau(stuecke=("Ein Satz ohne Ende",))
    a.denker.dauer = 0
    hold = asyncio.Event()

    async def haenge(anweisung, verlauf, zaehler=None):
        await hold.wait()
        yield "nie"

    a.denker.antworte = haenge
    await a.sag(ENDE, "Frage?")
    await asyncio.sleep(0)
    await a.sag(BEGINN)
    assert a.ton == [] and a.gespraech.verlauf == []
    assert a.berichte[0]["abgebrochen"] is True and a.berichte[0]["antwort"] == ""


async def test_beim_sprechbeginn_wird_die_verbindung_gewaermt_aber_nicht_staendig():
    a = Aufbau()
    await a.sag(BEGINN)
    await a.sag(BEGINN)
    await asyncio.sleep(0)
    assert a.denker.gewaermt == 1
    a.uhr.zeit += 30
    await a.sag(BEGINN)
    await asyncio.sleep(0)
    assert a.denker.gewaermt == 2


async def test_voreilig_bereitet_vor_und_gibt_erst_beim_sicheren_ende_frei():
    a = Aufbau(voreilig=True)
    await a.sag(FAST_ENDE, "Wann ist mein Termin?")
    for _ in range(10):
        await asyncio.sleep(0)
    assert len(a.denker.aufrufe) == 1      # denkt schon
    assert a.ton == []                     # aber noch nichts zu hören
    await a.sag(ENDE, "Wann ist mein Termin?")
    await a.warte()
    assert len(a.denker.aufrufe) == 1      # dieselbe Antwort, nicht neu gedacht
    assert len(a.ton) == 2
    assert a.berichte[0]["vorbereitet"] is True
    assert a.berichte[0]["schritte"]["denken"] >= 0


async def test_voreilig_wird_verworfen_wenn_der_mensch_weiterspricht():
    a = Aufbau(voreilig=True)
    await a.sag(FAST_ENDE, "Wann ist mein Termin")
    await a.sag(WEITER)
    assert a.gespraech.lauf is None
    await a.sag(ENDE, "Wann ist mein Termin morgen?")
    await a.warte()
    assert a.denker.aufrufe[-1][1][-1]["content"] == "Wann ist mein Termin morgen?"
    assert a.gespraech.verlauf[0]["content"] == "Wann ist mein Termin morgen?"
    assert len(a.berichte) == 1


async def test_verworfene_vorbereitung_wird_beim_verbrauch_mitgezaehlt():
    a = Aufbau(voreilig=True)
    await a.sag(FAST_ENDE, "Wann ist mein Termin")
    for _ in range(10):
        await asyncio.sleep(0)
    await a.sag(WEITER)
    await a.sag(ENDE, "Wann ist mein Termin morgen?")
    await a.warte()
    bericht = a.berichte[0]
    assert bericht["verbrauch"]["denken"]["eingabe"] == 1000
    assert bericht["verbrauch"]["sprechen"]["zeichen"] == len("Guten Morgen.") + len("Heute ist viel los.")
    assert len(bericht["verworfen"]) == 1 and bericht["verworfen"][0]["denken"]["eingabe"] == 1000
    await a.sag(ENDE, "Noch eine Frage?")
    await a.warte()
    assert a.berichte[1]["verworfen"] == []


async def test_voreilig_mit_anderem_endtext_denkt_neu():
    a = Aufbau(voreilig=True)
    await a.sag(FAST_ENDE, "Wann ist mein")
    await a.sag(ENDE, "Wann ist mein Termin?")
    await a.warte()
    assert a.berichte[0]["frage"] == "Wann ist mein Termin?" and a.berichte[0]["vorbereitet"] is False


async def test_ohne_voreilig_wird_nichts_vorbereitet():
    a = Aufbau(voreilig=False)
    await a.sag(FAST_ENDE, "Wann ist mein Termin?")
    assert a.gespraech.lauf is None


async def test_fehler_des_anbieters_wird_gemeldet_statt_zu_schweigen():
    a = Aufbau(fehler=RuntimeError("Anbieter nicht erreichbar"))
    await a.sag(ENDE, "Frage?")
    await a.warte()
    assert {"art": "fehler", "text": "Anbieter nicht erreichbar"} in a.meldungen
    assert a.berichte[0]["fehler"] == "Anbieter nicht erreichbar"


async def test_eroeffnung_obtru_spricht_zuerst_und_die_mitschrift_merkt_nur_echte_aussagen():
    a = Aufbau()
    a.gespraech.eroeffne("(Beginn)")
    await a.warte()
    assert a.ton and a.berichte[0]["eroeffnung"] is True and a.berichte[0]["frage"] == ""
    await a.sag(ENDE, "Ich bin Salem.")
    await a.warte()
    assert [n["content"] for n in a.denker.aufrufe[1][1]][:2] == ["(Beginn)", "Guten Morgen. Heute ist viel los."]
    assert a.gespraech.mitschrift == [
        {"role": "assistant", "content": "Guten Morgen. Heute ist viel los."},
        {"role": "user", "content": "Ich bin Salem."},
        {"role": "assistant", "content": "Guten Morgen. Heute ist viel los."},
    ]


async def test_leeres_ende_wird_uebergangen():
    a = Aufbau()
    await a.sag(ENDE, "  ")
    assert a.gespraech.lauf is None and a.meldungen == []


async def test_laufe_liest_ereignisse_bis_der_zuhoerer_schliesst():
    a = Aufbau()
    zuhoerer = a.gespraech.zuhoerer
    zuhoerer.sag(ENDE, "Frage?")
    aufgabe = asyncio.create_task(a.gespraech.laufe())
    for _ in range(20):
        await asyncio.sleep(0)
    await zuhoerer.schliesse()
    await aufgabe
    assert len(a.berichte) == 1
    await a.gespraech.ton(b"\x00\x00")
    assert zuhoerer.ton == [b"\x00\x00"]


async def test_reinreden_stoppt_auch_ton_der_im_browser_noch_laeuft():
    """Der Server ist mit der Antwort fertig, der Browser spielt sie aber noch ab."""
    a = Aufbau()
    await a.sag(ENDE, "Erzähl mir alles.")
    await a.warte()
    assert a.gespraech.lauf is None
    a.meldungen.clear()
    await a.sag(BEGINN)
    assert a.arten() == ["stopp", "hoert"]


async def test_melde_dich_spricht_sofort_oder_nach_der_laufenden_antwort():
    a = Aufbau()
    a.gespraech.melde_dich("(Antwort aus dem CRM)")                # gerade still: sofort
    await a.warte()
    assert len(a.berichte) == 1 and a.berichte[0]["eroeffnung"] is True
    await a.sag(ENDE, "Und sonst?")
    a.gespraech.melde_dich("(Antwort aus Accountable)")            # spricht gerade: danach
    assert a.gespraech.lauf.frage == "Und sonst?"
    await a.warte()
    await a.warte()
    assert [b["eroeffnung"] for b in a.berichte] == [True, False, True]
    assert [aufruf[1][-1]["content"] for aufruf in a.denker.aufrufe][-1] == "(Antwort aus Accountable)"


async def test_getippt_statt_gesprochen():
    a = Aufbau()
    await a.gespraech.getippt("  Was ist   heute wichtig? ")
    await a.warte()
    assert a.meldungen[:3] == [{"art": "stopp"}, {"art": "gehoert", "text": "Was ist heute wichtig?", "fertig": True}, {"art": "denkt"}]
    assert a.gespraech.verlauf[0] == {"role": "user", "content": "Was ist heute wichtig?"} and a.ton
    await a.gespraech.getippt("   ")                                 # leer: nichts geschieht
    assert len(a.berichte) == 1


async def test_getippt_unterbricht_eine_laufende_antwort():
    a = Aufbau()
    a.sprecher.haengt = asyncio.Event()
    await a.sag(ENDE, "Erzähl mir alles.")
    for _ in range(10):
        await asyncio.sleep(0)
    await a.gespraech.getippt("Stopp, lieber das Wichtigste.")
    assert a.berichte[0]["abgebrochen"] is True and a.gespraech.lauf.frage == "Stopp, lieber das Wichtigste."


async def test_stopp_macht_still_und_ruft_das_programm_statt_des_gespraechskopfs():
    """Aus den echten Gesprächen: Auf „Stop.“ antwortete Obtru „Ich halte die Agenten an.“ Jetzt schweigt er."""
    a, gerufen = Aufbau(), []

    async def bei_ruhe():
        gerufen.append("ruhe")

    a.gespraech.bei_ruhe = bei_ruhe
    await a.sag(BEGINN)
    await a.sag(ENDE, "Was ist heute wichtig?")
    await a.sag(BEGINN)                                          # die Person redet in die Antwort hinein
    await a.sag(ENDE, "Stop.")
    await a.warte()
    assert a.arten()[-2:] == ["gehoert", "still"] and gerufen == ["ruhe"] and a.gespraech.lauf is None
    assert all(eintrag["content"] != "Stop." for eintrag in a.gespraech.verlauf)       # kein Aufruf des Gesprächskopfs dafür


async def test_nach_einem_halben_satz_wartet_obtru_und_nimmt_die_fortsetzung_dazu(monkeypatch):
    """Aus den echten Gesprächen: „Ich“ und „Und in der Regel,“ wurden beantwortet, obwohl die Person noch sprach."""
    from server.sprache import hoeren
    monkeypatch.setattr(hoeren, "GEDULD_SEKUNDEN", 0.05)
    a = Aufbau(voreilig=True)
    await a.sag(BEGINN)
    await a.sag(FAST_ENDE, "Ich")                                # vorbereitet wird auch ein halber Satz, gesprochen aber nicht
    assert a.gespraech.lauf is not None and not a.gespraech.lauf.freigegeben.is_set()
    await a.sag(ENDE, "Ich")
    assert not a.gespraech.lauf.freigegeben.is_set() and "denkt" not in a.arten()
    await a.sag(BEGINN)                                          # sie spricht weiter
    await a.sag(ZWISCHEN, "kannst du")
    assert a.meldungen[-1] == {"art": "gehoert", "text": "Ich kannst du", "fertig": False}
    await a.sag(ENDE, "kannst du auch rumklicken?")
    await a.warte()
    assert a.gespraech.verlauf[0]["content"] == "Ich kannst du auch rumklicken?" and a.arten().count("denkt") == 1
    await asyncio.sleep(0.08)
    assert len(a.gespraech.verlauf) == 2                         # die Wartezeit von vorhin löst nichts mehr aus


async def test_kommt_nach_dem_halben_satz_nichts_mehr_antwortet_obtru_doch(monkeypatch):
    from server.sprache import hoeren
    monkeypatch.setattr(hoeren, "GEDULD_SEKUNDEN", 0.03)
    a = Aufbau()
    await a.sag(BEGINN)
    await a.sag(ENDE, "Und in der Regel,")
    assert a.gespraech.lauf is None
    await asyncio.sleep(0.08)
    await a.warte()
    assert a.gespraech.verlauf[0]["content"] == "Und in der Regel," and a.arten()[-1] == "antwort_fertig"


async def test_sage_spricht_einen_fertigen_text_ohne_den_gespraechskopf():
    """Die Antwort des starken Kopfs wird direkt gesprochen: sofort, oder nach der laufenden Antwort."""
    a = Aufbau()
    a.gespraech.sage("  ")
    assert a.gespraech.lauf is None
    a.gespraech.sage("Omar hat am Montag geschrieben. Soll ich antworten?")
    await a.warte()
    assert a.denker.aufrufe == [] and a.ton and a.berichte[0]["antwort"] == "Omar hat am Montag geschrieben. Soll ich antworten?"
    assert a.berichte[0]["eroeffnung"] is True and a.gespraech.mitschrift == [{"role": "assistant", "content": "Omar hat am Montag geschrieben. Soll ich antworten?"}]
    assert [e["role"] for e in a.gespraech.verlauf] == ["user", "assistant"]
    await a.sag(BEGINN)
    await a.sag(ENDE, "Was ist heute wichtig?")
    a.gespraech.sage("Der Entwurf liegt unter Heute.")                 # kommt, während Obtru noch spricht
    a.gespraech.melde_dich("Sag, dass der Agent fertig ist.")
    await a.warte()
    await a.warte()
    await a.warte()
    assert [b["antwort"] for b in a.berichte][1:3] == ["Guten Morgen. Heute ist viel los.", "Der Entwurf liegt unter Heute."] and len(a.berichte) == 4
    assert len(a.denker.aufrufe) == 2                                   # die Frage und der Hinweis, nicht der fertige Text


async def test_nach_der_geduld_ist_die_antwort_schon_vorbereitet(monkeypatch):
    """Analyse vom 03.12.2026: Klang ein Satz unfertig, begann das Nachdenken erst nach der Wartezeit. Jetzt läuft es schon vorher."""
    from server.sprache import hoeren
    monkeypatch.setattr(hoeren, "GEDULD_SEKUNDEN", 0.05)
    a = Aufbau(voreilig=True)
    await a.sag(BEGINN)
    await a.sag(FAST_ENDE, "Kannst du")
    vorbereitet = a.gespraech.lauf
    await a.sag(ENDE, "Kannst du")
    assert a.gespraech.lauf is vorbereitet and not vorbereitet.freigegeben.is_set()      # dieselbe Antwort bleibt liegen
    await asyncio.sleep(0.09)
    assert vorbereitet.freigegeben.is_set() and vorbereitet.vorbereitet                  # nach der Geduld wird genau sie gesprochen
    await a.warte()
    assert a.gespraech.verlauf[0]["content"] == "Kannst du" and a.arten().count("denkt") == 1
