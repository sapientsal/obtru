import httpx

from server.anbieter import seiten


def test_nur_oeffentliche_adressen(monkeypatch):
    rechner = {"firma.de": "93.184.216.34", "intern.firma.de": "10.0.0.5", "lokal": "127.0.0.1"}
    def schlage_nach(name, port):
        if name not in rechner:
            raise OSError("unbekannt")
        return [(0, 0, 0, "", (rechner[name], 0))]

    monkeypatch.setattr(seiten.socket, "getaddrinfo", schlage_nach)
    assert seiten.oeffentlich("https://firma.de/presse")
    assert not seiten.oeffentlich("https://intern.firma.de/") and not seiten.oeffentlich("http://lokal/")
    assert not seiten.oeffentlich("ftp://firma.de/") and not seiten.oeffentlich("file:///etc/passwd") and not seiten.oeffentlich("https://unbekannt.test/")


def test_text_und_robots():
    assert seiten.als_text("<html><script>x=1</script><p>Wir suchen&nbsp;<b>Vertriebspartner</b>.</p><style>p{}</style></html>") == "Wir suchen Vertriebspartner ."
    assert seiten.als_text('<a href="mailto:m.muster@firma.de?subject=x">Mail</a> <a href="tel:+495511234">Anruf</a>') == "Mail Anruf m.muster@firma.de +495511234"
    robots = "User-agent: *\nDisallow: /intern/\n\nUser-agent: ObtruBot\nDisallow: /presse/geheim"
    assert seiten.erlaubt_laut_robots(None, "https://firma.de/x") and seiten.erlaubt_laut_robots(robots, "https://firma.de/presse/neu")
    assert not seiten.erlaubt_laut_robots(robots, "https://firma.de/presse/geheim") and "ObtruBot" in seiten.KOPF["User-Agent"]


async def test_lesen_mit_weiterleitung_robots_und_sperren(monkeypatch):
    monkeypatch.setattr(seiten, "oeffentlich", lambda adresse: "intern" not in adresse)
    seiten_im_netz = {
        "https://firma.de/robots.txt": (200, "User-agent: *\nDisallow: /privat/", {}),
        "https://firma.de/alt": (301, "", {"location": "/presse"}),
        "https://firma.de/presse": (200, "<p>Wir suchen Vertriebspartner.</p>", {"content-type": "text/html; charset=utf-8"}),
        "https://firma.de/privat/x": (200, "geheim", {}),
        "https://firma.de/zu-intern": (302, "", {"location": "https://intern.firma.de/"}),
        "https://firma.de/bild": (200, "PNG", {"content-type": "image/png"}),
        "https://zu.de/robots.txt": (403, "", {}),
        "https://zu.de/seite": (200, "offen", {}),
    }

    def antworte(anfrage: httpx.Request) -> httpx.Response:
        assert "ObtruBot" in anfrage.headers["user-agent"]
        status, text, kopf = seiten_im_netz.get(str(anfrage.url), (404, "", {}))
        return httpx.Response(status, text=text, headers=kopf)

    echt = httpx.AsyncClient
    monkeypatch.setattr(seiten.httpx, "AsyncClient", lambda **k: echt(transport=httpx.MockTransport(antworte), **k))
    assert await seiten.lies("https://firma.de/alt") == "Wir suchen Vertriebspartner."
    assert await seiten.lies("https://firma.de/privat/x") is None            # robots.txt verbietet es
    assert await seiten.lies("https://firma.de/zu-intern") is None           # Weiterleitung ins eigene Netz
    assert await seiten.lies("https://firma.de/bild") is None and await seiten.lies("https://firma.de/fehlt") is None
    assert await seiten.lies("https://zu.de/seite") is None                  # die Seite will keine Programme
    assert await seiten.lies("https://intern.firma.de/") is None
