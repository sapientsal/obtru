import asyncio

from server.kontakte import ablage, gespraech, quellen


def test_verzeichnis_der_namen(personen):
    chef = personen["nord_inhaber"]
    assert gespraech.als_text(chef) == ""
    ablage.lege_karte_an(chef, "Autohaus König", "firma", "Händler")
    quellen.registriere("Händler-Angebote", lambda k, n: [], lambda k: [{"name": "Autohaus König"}, {"name": "Allcars GmbH"}])
    text = gespraech.als_text(chef)
    assert text.startswith("Menschen und Firmen, zu denen du etwas weißt: Autohaus König (Händler), Allcars GmbH (Händler-Angebote).")
    assert "„Ich schaue mir die Karte von NAME an.“" in text


def test_anweisung_ehrlich_ohne_karte():
    assert "noch keine Karte" in gespraech.anweisung("Petra", "Was ist mit Petra?", "")
    assert "Lies nicht alles vor" in gespraech.anweisung("König", "?", "Autohaus König · Händler")


async def test_fester_satz_holt_die_karte(personen):
    chef = personen["nord_inhaber"]
    k = ablage.lege_karte_an(chef, "Autohaus König", "firma", "Händler")
    ablage.lege_fakt_an(chef, k["id"], "vorliebe", "Will per Sie angeschrieben werden.")
    gesagt = []
    assert not gespraech.aus_gespraech(chef, "Klar.", "?", gesagt.append)
    assert gespraech.aus_gespraech(chef, "Ich schaue mir die Karte von König an.", "Was muss ich über König wissen?", gesagt.append)
    for _ in range(50):
        if gesagt:
            break
        await asyncio.sleep(0.02)
    assert "Will per Sie" in gesagt[0] and "Was muss ich über König wissen?" in gesagt[0]
