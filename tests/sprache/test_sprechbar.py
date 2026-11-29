import asyncio

from server.sprache.sprechbar import Karte, sprechbar, stuecke


def test_betraege_spannen_einheiten_abkuerzungen():
    assert sprechbar("In KW 48 kamen 495 BYD Seal U ab 27.800 €.", {"BYD": "Bi Wai Di"}) == \
        "In Kalenderwoche achtundvierzig kamen vierhundertfünfundneunzig Bi Wai Di Seal U ab siebenundzwanzigtausendachthundert Euro."
    assert sprechbar("Preise 13.100–14.700 €, 8.250–28.889 km, EZ 2023–2025.") == (
        "Preise dreizehntausendhundert bis vierzehntausendsiebenhundert Euro, achttausendzweihundertfünfzig bis "
        "achtundzwanzigtausendachthundertneunundachtzig Kilometer, Erstzulassung zweitausenddreiundzwanzig bis zweitausendfünfundzwanzig.")
    assert sprechbar("5× Corsa für 7.500 € und 1,5 % Rabatt, z. B. 115 kW.") == \
        "fünf Corsa für siebentausendfünfhundert Euro und eins Komma fünf Prozent Rabatt, zum Beispiel hundertfünfzehn Kilowatt."
    assert sprechbar("Kostet 19,90 €") == "Kostet neunzehn Euro neunzig"


def test_daten_uhrzeiten_telefon_und_artikel():
    assert sprechbar("Am 29.11. um 14:30 Uhr, Termin 03.12.2026.") == \
        "Am neunundzwanzigsten November um vierzehn Uhr dreißig, Termin dritter Dezember zweitausendsechsundzwanzig."
    assert sprechbar("Ruf an: 0170 1234567") == "Ruf an: null eins sieben null eins zwei drei vier fünf sechs sieben"
    assert sprechbar("1 Liste, 1 Händler, 1 Mail und Seite 1.") == "eine Liste, ein Händler, eine Mail und Seite eins."
    assert sprechbar("Gegründet 1998, **wichtig** & neu") == "Gegründet neunzehnhundertachtundneunzig, wichtig und neu"
    assert sprechbar("Der e-2008, die A250e") == "Der e-zweitausendacht, die A250e"                # Modellnamen mit Buchstaben bleiben


def test_nur_ganze_stuecke_und_die_karte_rechnet_zurueck():
    async def wort_fuer_wort():
        for teil in ["Wir haben ", "27", ".800", " € ", "für Sie", ". Danke", " schön."]:
            yield teil

    async def sammle():
        karte = Karte()
        return [s async for s in stuecke(wort_fuer_wort(), karte)], karte

    gesagt, karte = asyncio.run(sammle())
    assert gesagt == ["Wir haben siebenundzwanzigtausendachthundert Euro für Sie. ", "Danke schön. "]     # nie eine halbe Zahl
    angezeigt = "Wir haben 27.800 € für Sie. Danke schön."
    assert karte.zurueck(len(gesagt[0])) == angezeigt.index(" Danke") and karte.zurueck(10_000) == len(angezeigt)
    assert karte.zurueck(None) is None and karte.zurueck(0) == 0
