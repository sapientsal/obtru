import asyncio

import pytest

from server.portale import browser, live, pin
from server.portale.browser import PortalFehler


@pytest.mark.parametrize("art", ["feld", "knoepfe"])
async def test_name_antippen_und_pin_eingeben(portal, art):
    portal.pin_art = art
    ergebnis = await pin.melde_an(f"{portal.adresse}/login", "Salem Rmeihi", "4711")
    assert ergebnis["nach_dem_login"] == f"{portal.adresse}/start" and portal.angemeldet_mit == [("Salem Rmeihi", "4711")]
    assert "4711" not in str(ergebnis) and [c["name"] for c in ergebnis["zustand"]["cookies"]] == ["sitzung"]


async def test_falsche_pin_und_unbekannter_name(portal):
    portal.pin_art = "feld"
    with pytest.raises(PortalFehler, match="Stimmen Name und PIN") as gescheitert:
        await pin.melde_an(f"{portal.adresse}/login", "Salem Rmeihi", "0000")
    assert gescheitert.value.bild[:2] == b"\xff\xd8"
    with pytest.raises(PortalFehler, match="finde „Erika“"):
        await pin.melde_an(f"{portal.adresse}/login", "Erika", "4711")


async def test_findet_obtru_den_namen_nicht_tippt_die_person_selbst(portal):
    portal.pin_art = "feld"
    ansicht = live.Live()

    # Obtru kennt nur einen falschen Namen. Die Person wählt im Bild selbst und tippt die PIN.
    async def waehlt_selbst(seite_der_person=None):
        while not (ansicht.zustand == "braucht_dich" and ansicht.bild):
            await asyncio.sleep(0.05)
        assert "Namen" in ansicht.meldung
        ansicht.weiter.set()                                             # „Weiter“: Die Person sagt, sie ist drin

    ergebnis, _ = await asyncio.gather(pin.melde_an(f"{portal.adresse}/login", "Erika", "4711", ansicht), waehlt_selbst())
    assert ergebnis["nach_dem_login"].endswith("/login")                 # sie hat „Weiter“ gesagt, also übernimmt Obtru


def test_login_seite_erkennen():
    class Seite:
        url = "https://crm.firma.de/login?weiter=1"

    assert pin.auf_login_seite(Seite(), "https://crm.firma.de/login/")
    assert not pin.auf_login_seite(Seite(), "https://crm.firma.de/")
    assert pin.auf_login_seite_ist_start("https://crm.firma.de/", "https://crm.firma.de")
    assert not pin.auf_login_seite_ist_start("https://crm.firma.de/start", "https://crm.firma.de/login")
