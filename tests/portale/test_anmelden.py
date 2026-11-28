import pytest

from server.portale import anmelden, browser
from server.portale.browser import PortalFehler


async def test_anmelden_merkt_sich_nur_die_anmeldung(portal):
    ergebnis = await anmelden.melde_an(f"{portal.adresse}/login", "salem@unfold.test", "richtig")
    assert portal.angemeldet_mit == [("salem@unfold.test", "richtig")]
    assert ergebnis["nach_dem_login"] == f"{portal.adresse}/start"
    assert "richtig" not in str(ergebnis)                                       # kein Passwort im Gespeicherten
    assert [c["name"] for c in ergebnis["zustand"]["cookies"]] == ["sitzung"] and ergebnis["bereiche"] == ["localhost"]
    async with browser.oeffne(portal.adresse, ergebnis["zustand"]) as kontext:  # mit der Anmeldung wieder hinein
        seite = await kontext.new_page()
        await browser.gehe_zu(seite, f"{portal.adresse}/statistik")
        assert await anmelden.noch_angemeldet(seite) and "Verträge gestern" in await seite.inner_text("body")
    async with browser.oeffne(portal.adresse) as kontext:                         # ohne Anmeldung: Login-Seite
        seite = await kontext.new_page()
        await browser.gehe_zu(seite, f"{portal.adresse}/statistik")
        assert not await anmelden.noch_angemeldet(seite)


async def test_zweistufige_anmeldung(portal):
    portal.zweistufig = True
    ergebnis = await anmelden.melde_an(f"{portal.adresse}/login", "salem@unfold.test", "richtig")
    assert ergebnis["nach_dem_login"].endswith("/start")


async def test_verstaendliche_fehler(portal):
    with pytest.raises(PortalFehler, match="nicht geklappt. Die Seite zeigt: „Falsches Passwort“") as gescheitert:
        await anmelden.melde_an(f"{portal.adresse}/login", "salem@unfold.test", "falsch")
    assert gescheitert.value.bild[:2] == b"\xff\xd8"                              # ein Bild davon, wie die Seite aussah
    portal.mit_code = True
    with pytest.raises(PortalFehler, match="Bestätigungscode"):
        await anmelden.melde_an(f"{portal.adresse}/login", "salem@unfold.test", "richtig")
    with pytest.raises(PortalFehler, match="kein Anmeldefeld"):
        await anmelden.melde_an(f"{portal.adresse}/code", "salem@unfold.test", "richtig")


async def test_anmelden_ueber_den_knopf(portal):
    portal.mit_knopf = True                     # Enter schickt hier nichts ab
    ergebnis = await anmelden.melde_an(f"{portal.adresse}/login", "salem@unfold.test", "richtig")
    assert ergebnis["nach_dem_login"].endswith("/start")


async def test_wie_hubspot_cookies_ablehnen_und_passwort_waehlen(portal):
    portal.zweistufig = portal.mit_wahl = True
    ergebnis = await anmelden.melde_an(f"{portal.adresse}/login", "omar@2trde.test", "richtig")
    assert ergebnis["nach_dem_login"].endswith("/start") and portal.angemeldet_mit == [("omar@2trde.test", "richtig")]
    assert "/vergessen" not in portal.besucht                                    # „Passwort vergessen?“ bleibt unberührt


async def test_ohne_passwort_weg_eine_klare_meldung(portal):
    portal.zweistufig = portal.ohne_passwort = True
    with pytest.raises(PortalFehler, match="kein Feld für das Passwort"):
        await anmelden.melde_an(f"{portal.adresse}/login", "omar@2trde.test", "richtig")


def test_die_anmeldung_bei_google_behaelt_obtru_nicht():
    zustand = {"cookies": [{"domain": ".hubspot.com", "name": "a"}, {"domain": "accounts.google.com", "name": "b"}],
               "origins": [{"origin": "https://app.hubspot.com"}, {"origin": "https://accounts.google.com"}]}
    eigenes = anmelden._nur_eigenes(zustand, {"hubspot.com"})
    assert [c["name"] for c in eigenes["cookies"]] == ["a"] and eigenes["origins"] == [{"origin": "https://app.hubspot.com"}]
    assert anmelden._pfadkern("https://app.hubspot.com/contacts/7986410/objects/0-3/views/1/list") == "/contacts/7986410"
