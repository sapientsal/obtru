import pytest

from server.portale import browser


def test_bereich_und_erlaubte_adressen():
    assert browser.bereich("https://app.crm.unfoldsales.de/login") == "unfoldsales.de"
    assert browser.bereich("http://localhost:8000/x") == "localhost"
    assert browser.erlaubt("https://crm.unfoldsales.de/statistik", "unfoldsales.de")
    assert browser.erlaubt("https://unfoldsales.de/", "unfoldsales.de")
    assert not browser.erlaubt("https://unfoldsales.de.boese.com/", "unfoldsales.de")
    assert not browser.erlaubt("https://example.org/", "unfoldsales.de")
    assert browser.erlaubt_in("https://login.accountable.eu/x", {"accountable.de", "accountable.eu"})
    assert not browser.erlaubt_in("https://boese.com/", {"accountable.de", "accountable.eu"})
    assert not browser.erlaubt("javascript:alert(1)", "unfoldsales.de") and not browser.erlaubt("file:///etc/passwd", "unfoldsales.de")


async def test_liest_seite_und_bleibt_im_portal(portal):
    async with browser.oeffne(portal.adresse, {"cookies": [{"name": "sitzung", "value": "ok", "domain": "localhost", "path": "/"}], "origins": []}) as kontext:
        seite = await kontext.new_page()
        await browser.gehe_zu(seite, f"{portal.adresse}/statistik")
        gelesen = await browser.lies(seite)
        assert gelesen["titel"] == "Statistik" and "Verträge gestern: 12" in gelesen["text"]
        assert [v["text"] for v in gelesen["verweise"]] == ["Übersicht", "Kunden", "Statistik", "Hilfe", "Gebiete"]    # ohne Abmelden, Löschen …
        gebiete = gelesen["verweise"][-1]
        assert (gebiete["ziel"], gebiete["im_menue"]) == ("", True) and gebiete["rolle"] in ("knopf", "tab")
        await browser.klicke(seite, gebiete)
        assert "Freie Gebiete: 7" in await seite.inner_text("body") and seite.url.endswith("/statistik")
        with pytest.raises(browser.PortalFehler, match="nicht an"):
            await browser.klicke(seite, {"nr": 99, "text": "Alles löschen"})
        assert gelesen["verweise"][1]["ziel"] == f"{portal.adresse}/kunden" and "Statistik" in gelesen["ueberschriften"]
        try:
            await seite.goto("https://example.org/hilfe")
            hinaus = True
        except Exception:
            hinaus = False
        assert not hinaus and seite.url.startswith(portal.adresse)              # andere Seiten öffnet der Browser nicht
        assert (await browser.bildschirmfoto(seite))[:2] == b"\xff\xd8"


async def test_gelernte_seite_ueber_ihren_klickweg_oeffnen(portal):
    zustand = {"cookies": [{"name": "sitzung", "value": "ok", "domain": "localhost", "path": "/"}], "origins": []}
    async with browser.oeffne(portal.adresse, zustand) as kontext:
        seite = await kontext.new_page()
        await browser.oeffne_seite(seite, f"{portal.adresse}/start", {"adresse": f"{portal.adresse}/start#obtru:Gebiete", "weg": ["Gebiete"]},
                                   kontext.bereiche)
        assert "Freie Gebiete: 7" in await seite.inner_text("body")
        with pytest.raises(browser.PortalFehler, match="gibt es nicht mehr"):
            await browser.oeffne_seite(seite, f"{portal.adresse}/start", {"adresse": f"{portal.adresse}/start#obtru:Teams", "weg": ["Teams"]},
                                       kontext.bereiche)
        with pytest.raises(browser.PortalFehler, match="außerhalb"):
            await browser.oeffne_seite(seite, f"{portal.adresse}/start", {"adresse": "https://example.org/x", "weg": []}, kontext.bereiche)


async def test_erkennt_anklickbares_in_webapps(portal):
    zustand = {"cookies": [{"name": "sitzung", "value": "ok", "domain": "localhost", "path": "/"}], "origins": []}
    async with browser.oeffne(portal.adresse, zustand) as kontext:
        seite = await kontext.new_page()
        await browser.gehe_zu(seite, f"{portal.adresse}/app/umsatz")
        gelesen = await browser.lies(seite)
        art = {v["text"]: (v["rolle"], v["im_menue"]) for v in gelesen["verweise"]}
        assert art["Umsatz"] == ("knopf", True) and art["Gestern"] == ("tab", True) and "Neuer Vertrag" not in art and "Abmelden" not in art
        assert gelesen["titel"] == "Umsatz" and gelesen["ueberschrift"] == "Umsatz"
        await browser.klicke(seite, next(v for v in gelesen["verweise"] if v["text"] == "Gestern"))
        assert "Verträge Gestern: 15" in await seite.inner_text("body")
        nochmal = await browser.lies(seite)                         # alte Markierungen stören nicht
        nummern = [v["nr"] for v in nochmal["verweise"]]
        assert len(nummern) == len(set(nummern)) == await seite.locator("[data-obtru-nr]").count() - 2   # minus die zwei gefährlichen


async def test_ein_menuepunkt_der_nicht_reagiert_wird_ausgelassen(portal):
    from server.portale import browser
    from server.portale.browser import PortalFehler

    async with browser.oeffne(portal.adresse) as kontext:
        seite = await kontext.new_page()
        await seite.set_content('<nav><button>Statistik</button></nav>')
        verweis = next(v for v in (await browser.lies(seite))["verweise"] if v["text"] == "Statistik")
        await seite.evaluate("document.querySelector('nav').style.display = 'none'")      # etwa von einem Fenster verdeckt
        with pytest.raises(PortalFehler, match="nicht anklicken"):
            await browser.klicke(seite, verweis)


async def test_ein_verdeckter_menuepunkt_wird_direkt_ausgeloest(portal):
    from server.portale import browser

    async with browser.oeffne(portal.adresse) as kontext:
        seite = await kontext.new_page()
        await seite.set_content('<nav><button onclick="document.body.append(\'Auftraggeber: Nordwind\')">Akquise</button></nav>'
                                '<div style="position:fixed;inset:0;z-index:9"></div>')      # eine unsichtbare Fläche liegt über dem Menü
        verweis = next(v for v in (await browser.lies(seite))["verweise"] if v["text"] == "Akquise")
        await browser.klicke(seite, verweis)
        assert "Auftraggeber: Nordwind" in await seite.inner_text("body")
