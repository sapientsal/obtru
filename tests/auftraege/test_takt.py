import asyncio
from datetime import datetime

from server.auftraege import ablage, plan, takt
from server.kern import protokoll
from server.kern.tuer import protokolliere

FRUEH = datetime(2026, 11, 26, 5, 30, tzinfo=takt.ORT)
MORGEN = datetime(2026, 11, 26, 6, 10, tzinfo=takt.ORT)


async def test_runde_laeuft_einmal_am_tag_fuer_aktive_konten(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    await asyncio.to_thread(protokolliere, chef["firma_id"], "sprache", "gespraech", chef["id"])      # nur der Chef war aktiv
    gelaufen = []

    async def ablauf(konto):
        gelaufen.append(konto["email"])

    plan.leere()
    plan.registriere("aufgefallen", 6, ablauf)
    try:
        assert await takt.runde(FRUEH) == 0 and gelaufen == []                 # noch zu früh
        assert await takt.runde(MORGEN) == 1 and gelaufen == ["inhaber@nord.test"]
        assert await takt.runde(MORGEN) == 0 and len(gelaufen) == 1            # heute schon gelaufen
        assert await asyncio.to_thread(ablage.stand, chef, "aufgefallen", MORGEN.date()) == "fertig"
        assert await asyncio.to_thread(ablage.stand, mitarbeiter, "aufgefallen", MORGEN.date()) is None
        assert await takt.runde(MORGEN.replace(day=27)) == 1                   # am nächsten Tag wieder
    finally:
        plan.leere()


async def test_fehler_wird_festgehalten_und_haelt_nichts_auf(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    for wer in (chef, mitarbeiter):
        await asyncio.to_thread(protokolliere, wer["firma_id"], "sprache", "gespraech", wer["id"])
    gelaufen = []

    async def ablauf(konto):
        if konto["id"] == chef["id"]:
            raise RuntimeError("Arbeitskopf nicht erreichbar")
        gelaufen.append(konto["email"])

    plan.leere()
    plan.registriere("aufgefallen", 6, ablauf)
    try:
        assert await takt.runde(MORGEN) == 2 and gelaufen == ["mitarbeiter@nord.test"]
        assert await asyncio.to_thread(ablage.stand, chef, "aufgefallen", MORGEN.date()) == "fehler"
        eintrag = next(e for e in await asyncio.to_thread(protokoll.lies, chef) if e["modul"] == "auftraege")
        assert eintrag["ergebnis"] == "fehler" and "nicht erreichbar" in eintrag["einzelheiten"]["fehler"]
        # Was der Hintergrundlauf selbst protokolliert, zählt nicht als Benutzung.
        assert await takt.runde(MORGEN) == 0
    finally:
        plan.leere()


async def test_taktgeber_startet_und_stoppt():
    takt.starte()
    erste = takt._aufgabe
    takt.starte()
    assert takt._aufgabe is erste and not erste.done()
    takt.stoppe()
    await asyncio.sleep(0)
    assert takt._aufgabe is None and erste.cancelled()


async def test_takt_lauf_wiederholt_sich_nach_der_frist(personen):
    chef = personen["nord_inhaber"]
    await asyncio.to_thread(protokolliere, chef["firma_id"], "sprache", "gespraech", chef["id"])
    gelaufen = []

    async def ablauf(konto):
        gelaufen.append(konto["email"])
        if len(gelaufen) == 2:
            raise RuntimeError("Microsoft nicht erreichbar")

    plan.leere()
    takt._zuletzt.clear()
    plan.registriere_takt("post", 15, ablauf)
    try:
        assert await takt.runde(FRUEH) == 1                                         # läuft zu jeder Tageszeit
        assert await takt.runde(FRUEH.replace(minute=40)) == 0                      # erst 10 Minuten her
        assert await takt.runde(FRUEH.replace(minute=46)) == 1 and len(gelaufen) == 2   # Fehler hält nichts auf
        assert await takt.runde(MORGEN) == 1 and len(gelaufen) == 3
        eintrag = next(e for e in await asyncio.to_thread(protokoll.lies, chef) if e["modul"] == "auftraege")
        assert (eintrag["aktion"], eintrag["ergebnis"]) == ("post", "fehler")
    finally:
        plan.leere()
        takt._zuletzt.clear()


async def test_auf_zuruf_laeuft_alles_sofort_und_langsames_im_hintergrund(personen):
    chef, gelaufen, tor = personen["nord_inhaber"], [], asyncio.Event()

    async def schnell(konto):
        gelaufen.append("post")

    async def langsam(konto):
        await tor.wait()
        gelaufen.append("portale")

    async def kaputt(konto):
        raise RuntimeError("weg")

    plan.leere()
    takt._zuletzt.clear()
    plan.registriere_takt("post", 5, schnell)
    plan.registriere_takt("portale", 240, langsam, beim_start_minuten=60)
    plan.registriere_takt("vertrieb", 60, kaputt)
    try:
        takt._zuletzt.clear()
        takt._zuletzt[("post", chef["id"])] = 2_000_000_000.0 - 600                    # lief vor Minuten: wird trotzdem neu geholt
        ergebnis = await takt.frische_auf(chef, frist_sekunden=0.2, jetzt=2_000_000_000.0)
        assert sorted(ergebnis["gelaufen"]) == ["post", "vertrieb"] and ergebnis["laeuft_noch"] == ["portale"] and gelaufen == ["post"]
        assert await takt.frische_auf(chef, jetzt=2_000_000_010.0) == {"gelaufen": [], "laeuft_noch": []}       # eben erst gelaufen
        spaeter = await takt.frische_auf(chef, frist_sekunden=0.2, jetzt=2_000_000_000.0 + 20 * 60, beim_start=True)
        assert sorted(spaeter["gelaufen"]) == ["post", "vertrieb"]                # 20 Minuten später, neues Gespräch: das teure Portal noch nicht
        tor.set()
        await asyncio.sleep(0.05)
        assert gelaufen == ["post", "post", "portale"] and not takt._auf_zuruf
        assert (await asyncio.to_thread(protokoll.lies, chef))[0]["aktion"] == "vertrieb"                # der Fehler steht im Protokoll
    finally:
        plan.leere()
        takt._zuletzt.clear()
