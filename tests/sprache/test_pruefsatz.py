import asyncio

import pytest

from server.kern import protokoll
from server.sprache import pruefsatz

VERBRAUCH = {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 900, "ausgabe": 80, "cache_gelesen": 0}


def test_die_faelle_sind_vollstaendig():
    faelle, lagen = pruefsatz.faelle()
    assert len(faelle) >= 20 and {f["gruppe"] for f in faelle} == set(pruefsatz.GRUPPEN) and len({f["name"] for f in faelle}) == len(faelle)
    for fall in faelle:
        assert fall["satz"].strip() and fall["erwartet"].strip() and all(lage in lagen for lage in fall.get("lage", []))
        assert all(wer in ("du", "obtru") and text for wer, text in fall.get("verlauf", []))
    mit_verlauf = next(f for f in faelle if f["name"] == "Bezug auf die eigene Aufzählung")
    assert [e["role"] for e in pruefsatz.als_verlauf(mit_verlauf)] == ["user", "assistant", "user"] and pruefsatz.als_verlauf(mit_verlauf)[-1]["content"] == "Nummer zwo."


@pytest.fixture
def modelle(monkeypatch):
    gesehen = {"fragen": [], "urteil": None}

    async def arbeite(auftrag, daten, form):
        gesehen["urteil"] = (auftrag, daten)
        return form(urteile=[pruefsatz.Urteil(nr=f["nr"], richtig="Omar" not in f["satz"], grund="passt") for f in daten]), VERBRAUCH

    class Kopf:
        async def antworte(self, anweisung, verlauf, zaehler=None):
            gesehen["fragen"].append((anweisung, verlauf))
            if "Schließen" in verlauf[-1]["content"] or "schließen" in verlauf[-1]["content"]:
                raise RuntimeError("Modell nicht erreichbar")
            zaehler.update(modell="claude-haiku-5-5", eingabe=4000, ausgabe=30, cache_gelesen=0, geschaetzt=False)
            yield "Das  sehe "
            yield "ich nach."

    monkeypatch.setattr(pruefsatz.anbieter, "arbeite", arbeite)
    monkeypatch.setattr(pruefsatz.anbieter, "baue_denker", lambda name: Kopf())
    monkeypatch.setattr(pruefsatz.wissen, "fuer", lambda konto: "GRUNDWISSEN des Kontos")
    return gesehen


async def test_jeder_satz_geht_erst_durch_das_programm_dann_zum_gespraechskopf(personen, modelle):
    chef = personen["nord_inhaber"]
    ergebnis = await pruefsatz.pruefe_alle(chef)
    faelle, lagen = pruefsatz.faelle()
    je = {f["name"]: f for f in ergebnis["faelle"]}
    assert je["Stopp heißt still sein"]["antwort"] == pruefsatz.SCHWEIGT and je["Halber Satz: ein Wort"]["antwort"] == pruefsatz.WARTET
    assert je["Halber Satz mit Komma"]["antwort"] == pruefsatz.WARTET and je["Neueste Mails kurz"]["antwort"] == "Das sehe ich nach."
    assert len(modelle["fragen"]) == len(faelle) - 3                                         # drei Fälle entscheidet das Programm selbst
    anweisung, verlauf = next(f for f in modelle["fragen"] if f[1][-1]["content"] == "Ist was von Omar gekommen?" and "Zusätzlich im Postfach" in f[0])
    assert "GRUNDWISSEN des Kontos" in anweisung and lagen["post"] in anweisung and lagen["omar_mail"] in anweisung and "Du bist Obtru" in anweisung
    ohne = next(f for f in modelle["fragen"] if f[1][-1]["content"] == "Sind neue Mails da?")
    assert "Neueste Mails im Postfach" not in ohne[0]                                          # ohne Baustein kein Postfach
    panne = je["Was er nicht kann, ohne über Code zu reden"]
    assert not panne["richtig"] and "nicht erreichbar" in panne["grund"]
    auftrag, daten = modelle["urteil"]
    assert "feste Sätze" in auftrag and len(daten) == len(faelle) - 1 and set(daten[0]) == {"nr", "wissen", "verlauf", "satz", "erwartet", "nicht", "reaktion"}
    assert next(d for d in daten if d["satz"] == "Nummer zwo.")["wissen"].startswith("Aus dem verbundenen Postfach")
    omar = [f for f in ergebnis["faelle"] if "Omar" in f["frage"]]
    assert len(omar) == 3 and not any(f["richtig"] for f in omar) and ergebnis["bestanden"] == len(faelle) - 4
    assert ergebnis["je_kategorie"]["hoeren"]["anzahl"] == 5 and ergebnis["kosten_mikro"] > 0 and ergebnis["ki_aufrufe"] == len(faelle) - 3


async def test_start_im_hintergrund_bucht_und_haelt_fest(personen, modelle, monkeypatch):
    chef = personen["nord_inhaber"]
    monkeypatch.setattr(pruefsatz, "_stand", {"laeuft": False, "seit": None, "ergebnis": None})
    assert pruefsatz.starte(chef) and not pruefsatz.starte(chef)
    for _ in range(300):
        if not pruefsatz.stand()["laeuft"]:
            break
        await asyncio.sleep(0.02)
    assert pruefsatz.stand()["ergebnis"]["anzahl"] == len(pruefsatz.faelle()[0])
    eintrag = (await asyncio.to_thread(protokoll.lies, chef))[0]
    assert (eintrag["modul"], eintrag["aktion"]) == ("sprache", "pruefsatz") and eintrag["einzelheiten"]["je_gruppe"]["hoeren"] == "5/5"
