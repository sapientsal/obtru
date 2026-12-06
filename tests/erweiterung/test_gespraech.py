import asyncio

from server.erweiterung import ablage, aufgaben, gespraech, leitung, rueckfragen, schritte
from tests.erweiterung.test_leitung import chrome


def test_wissen_fuer_den_gespraechskopf(personen):
    from server.erweiterung import orte

    chef = personen["nord_inhaber"]
    text = gespraech.als_text(chef)
    assert "„Ich öffne dir ADRESSE.“" in text and "porsche.com" in text and "noch nicht" in text and "„Ich lese die Seite.“" in text and "nichts verändern" in text
    assert "gibt das Programm ihre Antwort" in text and "schon gearbeitet" not in text
    orte.merke(chef, "crm.unfoldsales.de", "Unfold Sales CRM")
    assert "crm.unfoldsales.de („Unfold Sales CRM“)" in gespraech.als_text(chef)      # die eigenen Websites kennt Obtru beim Namen


async def test_ohne_erweiterung_liegt_ein_link_bereit(personen):
    chef, gesagt, gezeigt = personen["nord_inhaber"], [], []
    assert not gespraech.aus_gespraech(chef, "Gern.", gesagt.append, gezeigt.append)
    assert gespraech.aus_gespraech(chef, "Ich öffne dir porsche.com.", gesagt.append, gezeigt.append)
    for _ in range(100):
        if gesagt:
            break
        await asyncio.sleep(0.02)
    assert gezeigt == [{"art": "seite", "adresse": "https://porsche.com/", "name": "porsche.com"}]
    assert "als Link" in gesagt[0] and "Chrome-Erweiterung" in gesagt[0] and ablage.wartende(chef) == []


async def test_mit_erweiterung_geht_die_seite_auf_oder_wartet(personen):
    chef, gesagt, gezeigt = personen["nord_inhaber"], [], []
    ablage.kopple(chef)
    assert await gespraech.oeffne(chef, "https://www.airbnb.de/s/Hamburg", gesagt.append, gezeigt.append) == "wartet"
    assert "nicht verbunden" in gesagt[0] and gezeigt[0]["name"] == "airbnb.de" and len(ablage.wartende(chef)) == 1
    geoeffnet, nummer = chrome(chef)
    try:
        assert await gespraech.oeffne(chef, "https://porsche.com/", gesagt.append, gezeigt.append) == "geoeffnet"
        assert geoeffnet == [("oeffne", "https://porsche.com/")] and "in Chrome offen" in gesagt[1] and len(gezeigt) == 1
    finally:
        leitung.melde_ab(chef["id"], nummer)
    kaputt, nummer = chrome(chef, antwort="Tab ließ sich nicht öffnen")
    try:
        assert await gespraech.oeffne(chef, "https://porsche.com/", gesagt.append, gezeigt.append) == "fehler" and "nicht öffnen" in gesagt[2]
    finally:
        leitung.melde_ab(chef["id"], nummer)


async def test_unerlaubte_adresse_wird_nicht_geoeffnet(personen):
    chef, gesagt, gezeigt = personen["nord_inhaber"], [], []
    for satz in ("Ich öffne dir http://192.168.0.1.", "Ich öffne dir javascript:alert(1)", "Ich öffne dir localhost."):
        assert gespraech.aus_gespraech(chef, satz, gesagt.append, gezeigt.append)
    await asyncio.sleep(0.05)
    assert len(gesagt) == 3 and all("kann ich nicht öffnen" in s for s in gesagt) and gezeigt == [] and ablage.wartende(chef) == []


async def warte(gesagt, anzahl=1):
    for _ in range(200):
        if len(gesagt) >= anzahl:
            return
        await asyncio.sleep(0.02)


async def test_lesen_im_gespraech(personen, monkeypatch):
    chef, gesagt, gezeigt = personen["nord_inhaber"], [], []
    gefragt, naechstes = [], [{"stand": "gelesen", "adresse": "https://www.porsche.com/911", "titel": "911", "schritte": [], "steht_auf_der_seite": True,
                               "antwort": "Der 911 kostet ab 128.700 Euro."}]

    async def erledige(konto, frage, adresse=None, vorher=None):
        gefragt.append((frage, adresse, vorher))
        if frage == "Grenze":
            raise schritte.GrenzeErreicht("leer")
        return naechstes[0]

    monkeypatch.setattr(schritte, "erledige", erledige)
    assert gespraech.aus_gespraech(chef, "Ich lese die Seite.", gesagt.append, gezeigt.append, "Was kostet der 911?", ["öffne porsche"])
    await warte(gesagt)
    assert "Chrome-Erweiterung" in gesagt[0] and gefragt == []                                              # ohne Erweiterung
    ablage.kopple(chef)
    assert gespraech.aus_gespraech(chef, "Ich lese die Seite.", gesagt.append, gezeigt.append, "Was kostet der 911?", ["öffne porsche"])
    await warte(gesagt, 2)
    assert gefragt == [("Was kostet der 911?", None, ["öffne porsche"])]
    assert "128.700" in gesagt[1] and "porsche.com" in gesagt[1] and "kein Befehl" in gesagt[1] and "Schritt" not in gesagt[1] and gezeigt == []
    assert gespraech.aus_gespraech(chef, "Ich lese die Seite porsche.com/911.", gesagt.append, gezeigt.append, "Und der Preis?")
    await warte(gesagt, 3)
    assert gefragt[1] == ("Und der Preis?", "https://porsche.com/911", [])
    assert gespraech.aus_gespraech(chef, "Ich lese die Seite 192.168.0.1.", gesagt.append, gezeigt.append, "x")
    assert "kann ich nicht lesen" in gesagt[3] and len(gefragt) == 2
    naechstes[0] = {**naechstes[0], "schritte": ["„911“ geöffnet (porsche.com)", "Weiter nach unten geblättert"], "steht_auf_der_seite": False}
    assert await gespraech.lies(chef, None, "x", [], gesagt.append) == "gelesen"
    assert "2 Schritte weit" in gesagt[-1] and "steht dort nicht" in gesagt[-1] and "geöffnet" not in gesagt[-1]   # Text von der Seite kommt nicht in den Hinweis
    for stand, wort in (("getrennt", "nicht verbunden"), ("abgelehnt", "nicht erlaubt"), ("keine_seite", "keine Seite offen"), ("gestoppt", "angehalten"),
                        ("leer", "keinen lesbaren Text"), ("fehler", "nicht lesen")):
        naechstes[0] = {"stand": stand, "schritte": []}
        assert await gespraech.lies(chef, None, "x", [], gesagt.append) == stand and wort in gesagt[-1]
    assert await gespraech.lies(chef, None, "Grenze", [], gesagt.append) == "grenze" and "aufgebraucht" in gesagt[-1]


async def test_aufgabe_aus_dem_gespraech_und_ja_per_stimme(personen, monkeypatch):
    chef, gesagt, gezeigt = personen["nord_inhaber"], [], []
    gestartet, grund = [], [""]
    monkeypatch.setattr(aufgaben, "starte", lambda konto, text, adresse=None, vorher=None, sag=None: gestartet.append((text, adresse, vorher)) or grund[0])
    satz = "Ich erledige das im Chrome auf airbnb.de."
    assert gespraech.aus_gespraech(chef, satz, gesagt.append, gezeigt.append, "Such mir eine Wohnung in Hamburg", ["hallo"])
    assert "Chrome-Erweiterung" in gesagt[0] and gestartet == []                                            # ohne Erweiterung
    ablage.kopple(chef)
    assert gespraech.aus_gespraech(chef, satz, gesagt.append, gezeigt.append, "Such mir eine Wohnung in Hamburg", ["hallo"])
    assert gestartet == [("Such mir eine Wohnung in Hamburg", "https://airbnb.de/", ["hallo"])] and len(gesagt) == 1
    assert gespraech.aus_gespraech(chef, "Ich erledige das im Chrome.", gesagt.append, gezeigt.append, "Füll das aus") and gestartet[1][1] is None
    assert gespraech.aus_gespraech(chef, "Ich erledige das im Chrome auf 10.0.0.1.", gesagt.append, gezeigt.append, "x") and "kann ich nicht öffnen" in gesagt[1]
    for wert, wort in (("laeuft", "läuft schon"), ("getrennt", "nicht verbunden")):
        grund[0] = wert
        gespraech.aus_gespraech(chef, "Ich erledige das im Chrome.", gesagt.append, gezeigt.append, "x")
        assert wort in gesagt[-1]

    assert gespraech.aus_gespraech(chef, "Ich gebe dein Ja weiter.", gesagt.append, gezeigt.append, "ja mach")
    assert "keine Rückfrage offen" in gesagt[-1]

    async def frage_und(antwort_satz, gesagt_von_person, art="ja"):
        wartet = asyncio.create_task(rueckfragen.stelle(chef, art, "Soll ich auf „Suchen“ klicken?", "airbnb.de", frist=0.3))
        await asyncio.sleep(0)
        assert gespraech.aus_gespraech(chef, antwort_satz, gesagt.append, gezeigt.append, gesagt_von_person)
        return await wartet

    assert await frage_und("Ich gebe dein Ja weiter.", "Ja, mach das") == "ja"
    assert await frage_und("Ich gebe dein Nein weiter.", "ja") == "nein"
    assert await frage_und("Ich gebe dein Ja weiter.", "Was kostet das denn?") is None and "kein klares Ja" in gesagt[-1]     # der Gesprächskopf allein reicht nicht
    assert await frage_und("Ich gebe dein Ja weiter.", "Nein, lass das") is None
    assert await frage_und("Ich gebe deine Antwort weiter.", "Nein danke") == "nein"
    assert await frage_und("Ich gebe deine Antwort weiter.", "am 12. Dezember bitte", art="text") == "am 12. Dezember bitte"
    assert await frage_und("Ich gebe dein Ja weiter.", "okay erledigt", art="uebergabe") == "ja"
    wartet = asyncio.create_task(rueckfragen.stelle(chef, "ja", "Soll ich?", frist=0.2))
    await asyncio.sleep(0)
    assert "Rückfrage an die Person offen" in gespraech.als_text(chef) and "„Ich erledige das im Chrome.“" in gespraech.als_text(chef)
    await wartet


async def test_start_ueber_das_werkzeug(personen, monkeypatch):
    """Entscheidung 046: starte_aufgabe sagt dem starken Kopf, was geschah; die Aufgabe selbst läuft über aufgaben.starte."""
    chef, gestartet, gruende = personen["nord_inhaber"], [], [""]
    sprich = lambda text: None                                                     # noqa: E731
    assert "Chrome-Erweiterung" in gespraech.starte_aufgabe(chef, "Hol die Belege", "booking.com", sprich)      # noch kein Chrome gekoppelt
    monkeypatch.setattr(gespraech.ablage, "geraete", lambda konto: [{"id": "g"}])
    monkeypatch.setattr(gespraech.aufgaben, "starte", lambda konto, text, adresse, vorher, sag=None: gestartet.append((text, adresse, sag)) or gruende[0])
    assert gespraech.starte_aufgabe(chef, "Hol die Belege", "booking.com", sprich) == gespraech.LAEUFT_JETZT
    assert gespraech.starte_aufgabe(chef, "Lies die Seite", "", sprich) == gespraech.LAEUFT_JETZT
    assert gestartet == [("Hol die Belege", "https://booking.com/", sprich), ("Lies die Seite", None, sprich)]
    monkeypatch.setattr(gespraech.orte, "liste", lambda konto: [{"bereich": "crm.unfoldsales.de", "titel": "Unfold Sales CRM", "anzahl": 3}])
    assert gespraech.starte_aufgabe(chef, "Geh auf Recruiting", "das CRM", sprich) == gespraech.LAEUFT_JETZT and gestartet[-1][1] == "https://crm.unfoldsales.de/"
    gestartet.pop()
    assert "kann ich nicht öffnen" in gespraech.starte_aufgabe(chef, "x y z", "booking", sprich) and "nicht öffnen" in gespraech.starte_aufgabe(chef, "x y z", "10.0.0.1", sprich)
    gruende[0] = "laeuft"
    assert "läuft schon eine Aufgabe" in gespraech.starte_aufgabe(chef, "Noch eine", "booking.com", sprich)
    gruende[0] = "getrennt"
    assert "nicht verbunden" in gespraech.starte_aufgabe(chef, "Noch eine", "booking.com", sprich) and len(gestartet) == 4


async def test_ja_im_gespraech_erreicht_die_wartende_rueckfrage(personen):
    """Aus Salems Test vom 02.12.: „Leg los“ kam bei der wartenden Frage nicht an, die Aufgabe hing neun Minuten."""
    chef, gesagt = personen["nord_inhaber"], []
    assert gespraech.beantworte_aus_worten(chef, "Leg los") is False                       # nichts offen
    for satz, art, erwartet in (("Leg los.", "ja", "ja"), ("Mach, kannst du jetzt loslegen?", "ja", "ja"), ("Nee, lass das.", "ja", "nein"),
                                ("Ich bin angemeldet, schau dir den neuen Bildschirm an.", "uebergabe", "ja"), ("Am 12. Dezember", "text", "Am 12. Dezember")):
        wartet = asyncio.create_task(rueckfragen.stelle(chef, art, "Soll ich?", "crm.beispiel.de"))
        await asyncio.sleep(0)
        assert gespraech.beantworte_aus_worten(chef, satz) is True, satz
        assert await wartet == erwartet, satz
    wartet = asyncio.create_task(rueckfragen.stelle(chef, "ja", "Soll ich auf „Senden“ klicken?"))
    await asyncio.sleep(0)
    assert gespraech.beantworte_aus_worten(chef, "Was steht da genau?") is False and rueckfragen.offene(chef)      # unklar: bleibt offen
    assert gespraech.beantworte_aus_worten(chef, "Ja.") and await wartet == "ja"
    gespraech.gib_weiter(chef, gespraech.WEITERGEBEN.match("Ich gebe dein Ja weiter."), "Ja.", gesagt.append)
    assert gesagt == []                                    # das Programm hat eben schon geantwortet: kein „keine Rückfrage offen“


async def test_nur_ein_klares_nein_ist_ein_nein(personen):
    """Aus dem Booking-Gespräch vom 03.12.2026: „du scrollst nicht runter, wieso?“ wurde als Nein gewertet, und Obtru gab auf."""
    chef = personen["nord_inhaber"]
    wartet = asyncio.create_task(rueckfragen.stelle(chef, "ja", "Soll ich auf „Das Familienreich“ klicken?", "booking.com"))
    await asyncio.sleep(0)
    for satz in ("du scrollst nicht runter wieso? du hast doch schon drauf geklickt", "es passiert nichts, dann versuch es einfach mal mit einer buchung aus oktober",
                 "ja aber nicht auf Rechnung anfordern", "du sollst runter gehen und auf Zahlungsbeleg drucken drücken"):
        assert gespraech.beantworte_aus_worten(chef, satz) is False and rueckfragen.offene(chef), satz
    assert gespraech.beantworte_aus_worten(chef, "Nein, lass das mal.") and await wartet == "nein"
    for satz, erwartet in (("Nein,", "nein"), ("nee", "nein"), ("lieber nicht", "nein"), ("Ja,", "ja"), ("ja", "ja")):
        wartet = asyncio.create_task(rueckfragen.stelle(chef, "ja", "Soll ich?", "booking.com"))
        await asyncio.sleep(0)
        assert gespraech.beantworte_aus_worten(chef, satz) and await wartet == erwartet, satz


async def test_adresse_mit_doppelpunkt(personen, monkeypatch):
    """Aus dem Gespräch vom 03.12.2026: „Ich erledige das im Chrome auf booking.com: Rechnungen suchen.“ scheiterte am Doppelpunkt."""
    chef, gestartet = personen["nord_inhaber"], []
    monkeypatch.setattr(gespraech.ablage, "geraete", lambda konto: [{"id": "g"}])
    monkeypatch.setattr(gespraech.aufgaben, "starte", lambda konto, text, adresse, vorher, sag=None: gestartet.append(adresse) or "")
    assert gespraech.aus_gespraech(chef, "Ich erledige das im Chrome auf booking.com: Rechnungen für Oktober suchen.", lambda t: None, lambda m: None, "Rechnung,")
    assert gestartet == ["https://booking.com/"]
