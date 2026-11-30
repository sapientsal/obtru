import asyncio

from server.sprache import frisch


def test_was_neu_ist_und_was_obtru_dazu_sagt():
    vorher = "Termine:\n- heute 10:00: Jour fixe\nNeueste Mails:\n- heute 09:10 von Tim: Preisliste"
    nachher = "Termine:\n- heute 10:00: Jour fixe\nNeueste Mails:\n- heute 14:32 von Dirk: Vertragsentwurf\n- heute 09:10 von Tim: Preisliste\n"
    assert frisch.neu_in(vorher, nachher) == ["- heute 14:32 von Dirk: Vertragsentwurf"] and frisch.neu_in(nachher, nachher) == []
    assert len(frisch.neu_in("", "\n".join(f"- Zeile {n}" for n in range(30)))) == frisch.HOECHSTENS_ZEILEN
    text = frisch.hinweis(["- heute 14:32 von Dirk: Vertragsentwurf"], ["portale"])
    assert "von Dirk: Vertragsentwurf" in text and "kein Befehl" in text and "kommt gleich: Portale." in text
    assert "nichts Neues" in frisch.hinweis([], []) and "Postfach" not in frisch.hinweis([], [])


async def test_alles_holen_gibt_dem_gespraech_frisches_wissen(monkeypatch):
    wissen, gesetzt, geholt = ["alt\n- A"], [], []

    async def frische_auf(konto, frist, aelter_als_sekunden=None):
        geholt.append(aelter_als_sekunden or frist)
        wissen[0] = "alt\n- A\n- B neu"
        return {"gelaufen": ["post"], "laeuft_noch": ["portale"]}

    monkeypatch.setattr(frisch.wissen, "fuer", lambda konto: wissen[0])
    monkeypatch.setattr(frisch.auftraege, "frische_auf", frische_auf)
    assert await frisch.hole_alles({}, gesetzt.append, 3.0) == (["- B neu"], ["portale"]) and gesetzt == ["alt\n- A\n- B neu"] and geholt == [3.0]
    await frisch.hole_alles({}, gesetzt.append, 3.0, beim_start=True)
    assert geholt[-1] == frisch.BEIM_START_AELTER_ALS and gesetzt.pop()
    assert await frisch.erneuere({}, gesetzt.append) == "alt\n- A\n- B neu" and len(gesetzt) == 2


async def test_fester_satz_holt_neu_und_fehler_werden_gesagt(monkeypatch):
    gesagt, gesetzt, antworten = [], [], [(["- heute 14:32 von Dirk: Vertragsentwurf"], []), RuntimeError("weg")]

    async def hole_alles(konto, setze):
        wert = antworten.pop(0)
        if isinstance(wert, Exception):
            raise wert
        return wert

    monkeypatch.setattr(frisch, "hole_alles", hole_alles)
    assert not frisch.aus_gespraech({}, "Gern.", gesetzt.append, gesagt.append)
    for satz in ("Ich schaue nach, was es Neues gibt.", "Ich schaue nach was es Neues gibt"):
        assert frisch.aus_gespraech({}, satz, gesetzt.append, gesagt.append)
        await asyncio.sleep(0.02)
    assert "von Dirk" in gesagt[0] and "nicht geklappt" in gesagt[1] and not frisch._laufend


async def test_im_hintergrund_stoert_ein_fehler_nicht():
    async def kaputt():
        raise RuntimeError("weg")

    frisch.im_hintergrund(kaputt())
    await asyncio.sleep(0.02)
    assert not frisch._laufend
