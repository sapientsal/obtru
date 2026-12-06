import asyncio

import pytest

from server.portale import anmelden, live
from server.portale.browser import PortalFehler

KAESTCHEN = (110 / live.BREITE, 310 / live.HOEHE)


async def person(ansicht, klicks, weiter=True):
    """Wartet, bis sie gebraucht wird, tippt ins Bild und sagt dann „Anmelden“."""
    for _ in range(200):
        if ansicht.zustand == "braucht_dich" and ansicht.bild:
            break
        await asyncio.sleep(0.05)
    assert ansicht.bild[:2] == b"\xff\xd8" and "Mensch" in ansicht.meldung
    for x, y in klicks:
        ansicht.klicke(x, y)
    await asyncio.sleep(1.2)
    if weiter:
        ansicht.weiter.set()


async def test_mensch_pruefung_klickt_die_person_selbst(portal):
    portal.mit_pruefung = True
    with pytest.raises(PortalFehler, match="nicht geklappt"):                  # ohne Live-Ansicht kommt Obtru nicht hinein
        await anmelden.melde_an(f"{portal.adresse}/login", "salem@unfold.test", "richtig")
    ansicht = live.Live()
    ergebnis, _ = await asyncio.gather(anmelden.melde_an(f"{portal.adresse}/login", "salem@unfold.test", "richtig", ansicht),
                                       person(ansicht, [KAESTCHEN]))
    assert ergebnis["nach_dem_login"].endswith("/start") and portal.angemeldet_mit[-1] == ("salem@unfold.test", "richtig")


async def test_die_person_kann_auch_im_bild_auf_anmelden_tippen(portal):
    portal.mit_pruefung = True
    ansicht = live.Live()
    knopf = (110 / live.BREITE, 410 / live.HOEHE)
    ergebnis, _ = await asyncio.gather(anmelden.melde_an(f"{portal.adresse}/login", "salem@unfold.test", "richtig", ansicht),
                                       person(ansicht, [KAESTCHEN, knopf], weiter=False))
    assert ergebnis["nach_dem_login"].endswith("/start")


async def test_abbrechen(portal):
    portal.mit_pruefung = True
    ansicht = live.Live()

    async def bricht_ab():
        while ansicht.zustand != "braucht_dich":
            await asyncio.sleep(0.05)
        ansicht.abbruch.set()

    with pytest.raises(PortalFehler, match="Abgebrochen"):
        await asyncio.gather(anmelden.melde_an(f"{portal.adresse}/login", "salem@unfold.test", "richtig", ansicht), bricht_ab())


async def test_zeit_ist_um_und_klicks_bleiben_im_bild():
    ansicht = live.Live()
    ansicht.klicke(1.7, -3)
    assert ansicht.klicks.get_nowait() == ("klick", 1.0, 0.0)
    ansicht.tippe("1234")
    assert ansicht.klicks.get_nowait() == ("text", "1234", 0.0)

    class Seite:
        async def screenshot(self, **werte):
            return b"\xff\xd8"

    async def nie():
        return False

    with pytest.raises(PortalFehler, match="Zeit ist um"):
        await live.begleite(Seite(), ansicht, nie, nie, dauer=0.3)


async def test_bestaetigungscode_tippt_die_person_ein(portal):
    portal.mit_code = True
    ansicht = live.Live()

    async def person():
        while not (ansicht.zustand == "braucht_dich" and ansicht.bild):
            await asyncio.sleep(0.05)
        assert "Bestätigungscode" in ansicht.meldung
        ansicht.tippe("123456")
        await asyncio.sleep(0.8)
        ansicht.weiter.set()

    ergebnis, _ = await asyncio.gather(anmelden.melde_an(f"{portal.adresse}/login", "salem@unfold.test", "richtig", ansicht), person())
    assert ergebnis["nach_dem_login"].endswith("/start") and [c["name"] for c in ergebnis["zustand"]["cookies"]] == ["sitzung"]


async def test_wie_hubspot_mit_authenticator_code(portal):
    portal.zweistufig = portal.mit_wahl = portal.mit_code = True
    ansicht = live.Live()

    async def person():
        while not (ansicht.zustand == "braucht_dich" and ansicht.bild):
            await asyncio.sleep(0.05)
        assert "Bestätigungscode" in ansicht.meldung
        ansicht.tippe("123456")
        await asyncio.sleep(0.8)
        ansicht.weiter.set()

    ergebnis, _ = await asyncio.gather(anmelden.melde_an(f"{portal.adresse}/login", "omar@2trde.test", "richtig", ansicht), person())
    assert ergebnis["nach_dem_login"].endswith("/start")


async def test_findet_obtru_keinen_passwort_weg_hilft_die_person_im_bild(portal):
    portal.zweistufig = portal.ohne_passwort = True
    ansicht = live.Live()

    async def bricht_ab():
        while ansicht.zustand != "braucht_dich":
            await asyncio.sleep(0.05)
        assert "braucht es dich" in ansicht.meldung
        ansicht.abbruch.set()

    with pytest.raises(PortalFehler, match="Abgebrochen"):
        await asyncio.gather(anmelden.melde_an(f"{portal.adresse}/login", "omar@2trde.test", "richtig", ansicht), bricht_ab())


async def test_anmeldelink_aus_der_mail_oeffnet_obtru_selbst(portal):
    portal.mit_link = True
    ansicht = live.Live()

    async def person():
        while not (ansicht.zustand == "braucht_dich" and ansicht.bild):
            await asyncio.sleep(0.05)
        ansicht.tippe("https://example.org/boese")                             # fremde Adresse: bleibt zu
        await asyncio.sleep(1.0)
        assert "gehört nicht zum Portal" in ansicht.meldung
        ansicht.tippe(f"  {portal.adresse}/magisch?t=einmalig ")

    ergebnis, _ = await asyncio.gather(anmelden.melde_an(f"{portal.adresse}/login", "omar@2trde.test", "richtig", ansicht), person())
    assert ergebnis["nach_dem_login"].endswith("/start") and "/magisch" in portal.besucht


def test_link_oder_text():
    ansicht = live.Live()
    ansicht.tippe("https://app.hubspot.com/x?y=1")
    ansicht.tippe("1234")
    assert ansicht.klicks.get_nowait()[0] == "adresse" and ansicht.klicks.get_nowait()[0] == "text"


async def test_konto_mit_eigener_anmeldung_beim_identitaetsanbieter(portal):
    portal.mit_sso = True
    ansicht = live.Live()

    async def person():
        while not (ansicht.zustand == "braucht_dich" and ansicht.bild):
            await asyncio.sleep(0.05)
        assert "noch eine Anmeldung" in ansicht.meldung
        ansicht.tippe("omar")
        await asyncio.sleep(0.8)
        ansicht.weiter.set()

    ergebnis, _ = await asyncio.gather(anmelden.melde_an(f"{portal.adresse}/login", "omar@2trde.test", "richtig", ansicht,
                                                         f"{portal.adresse}/konto/7/deals"), person())
    assert ergebnis["nach_dem_login"].endswith("/konto/7/deals") and ("idp", "omar") in portal.angemeldet_mit


async def test_ohne_live_ansicht_bleibt_es_beim_login_des_portals(portal):
    portal.mit_sso = True
    ergebnis = await anmelden.melde_an(f"{portal.adresse}/login", "omar@2trde.test", "richtig", None, f"{portal.adresse}/konto/7/deals")
    assert ergebnis["nach_dem_login"].endswith("/start")
