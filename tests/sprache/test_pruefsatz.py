import asyncio

import pytest

from server.kern import protokoll
from server.sprache import pruefsatz

VERBRAUCH = {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 900, "ausgabe": 80, "cache_gelesen": 0}


def test_die_faelle_sind_vollstaendig():
    faelle, lagen, probe = pruefsatz.faelle()
    assert len(faelle) >= 25 and {f["gruppe"] for f in faelle} == set(pruefsatz.GRUPPEN) and len({f["name"] for f in faelle}) == len(faelle)
    for fall in faelle:
        assert fall["satz"].strip() and fall["erwartet"].strip() and all(lage in lagen for lage in fall.get("lage", []))
        assert all(wer in ("du", "obtru") and text for wer, text in fall.get("verlauf", [])) and fall.get("auftraege", "laeuft") in probe["auftraege"]
    mit_verlauf = next(f for f in faelle if f["name"] == "Bezug auf die eigene Aufzählung")
    assert [e["role"] for e in pruefsatz.als_verlauf(mit_verlauf)] == ["user", "assistant", "user"] and pruefsatz.als_verlauf(mit_verlauf)[-1]["content"] == "Nummer zwo."
    assert "vor 3 Tagen von Omar Hassan" in pruefsatz.nachschlagbar(probe, {"lage": ["post"]}) and "6 Funde" in pruefsatz.nachschlagbar(probe, {"auftraege": "fertig"})
    assert pruefsatz.nachschlagbar(probe, {}) == "Kein Postfach verbunden."


@pytest.fixture
def modelle(monkeypatch):
    gesehen = {"fragen": [], "urteil": None, "stark": []}

    async def arbeite(auftrag, daten, form):
        gesehen["urteil"] = (auftrag, daten)
        return form(urteile=[pruefsatz.Urteil(nr=f["nr"], richtig="Schneider" not in f["satz"], grund="passt") for f in daten]), VERBRAUCH

    async def stark(auftrag, nachrichten, werkzeuge, fuehre_aus):
        gesehen["stark"].append((auftrag, nachrichten))
        gefunden = await fuehre_aus("postfach_suchen", {"wer": "Omar"})
        if "Schreib Guido" in nachrichten[-1]["content"]:
            await fuehre_aus("postfach_suchen", {"wer": "Guido"})
            await fuehre_aus("mail_entwerfen", {"mail": "m3", "anlass": "Nebenabreden kommen morgen"})
            return "Der Entwurf an Guido liegt unter Heute.", VERBRAUCH, ["postfach_suchen", "postfach_suchen", "mail_entwerfen"]
        return f"Omar hat geschrieben. ({gefunden[:6]})", VERBRAUCH, ["postfach_suchen"]

    class Kopf:
        async def antworte(self, anweisung, verlauf, zaehler=None):
            gesehen["fragen"].append((anweisung, verlauf))
            satz = verlauf[-1]["content"]
            if "schließen" in satz:
                raise RuntimeError("Modell nicht erreichbar")
            zaehler.update(modell="claude-haiku-5-5", eingabe=4000, ausgabe=30, cache_gelesen=0, geschaetzt=False)
            yield "Moment, ich sehe  nach." if ("Omar" in satz or "Guido" in satz) else "Das  weiß ich."

    monkeypatch.setattr(pruefsatz.anbieter, "arbeite", arbeite)
    monkeypatch.setattr(pruefsatz.anbieter, "arbeite_mit_werkzeugen", stark)
    monkeypatch.setattr(pruefsatz.anbieter, "baue_denker", lambda name: Kopf())
    monkeypatch.setattr(pruefsatz.wissen, "fuer", lambda konto, selbst=None: f"{selbst}\n\nGRUNDWISSEN des Kontos")
    return gesehen


async def test_jeder_satz_geht_erst_durch_das_programm_dann_zum_schnellen_und_bei_uebergabe_zum_starken_kopf(personen, modelle):
    chef = personen["nord_inhaber"]
    ergebnis = await pruefsatz.pruefe_alle(chef)
    faelle, lagen, _ = pruefsatz.faelle()
    je = {f["name"]: f for f in ergebnis["faelle"]}
    assert je["Stopp heißt still sein"]["antwort"] == pruefsatz.SCHWEIGT and je["Halber Satz: ein Wort"]["antwort"] == pruefsatz.WARTET
    assert je["Halber Satz mit Komma"]["antwort"] == pruefsatz.WARTET and je["Neueste Mails kurz"]["antwort"] == "Das weiß ich."
    assert len(modelle["fragen"]) == len(faelle) - 3                                         # drei Fälle entscheidet das Programm selbst
    omar = je["Mail von jemandem, der nicht in der Liste steht"]
    assert omar["antwort"].startswith("Moment, ich sehe nach. [nachgesehen mit: postfach_suchen] Omar hat geschrieben. (2 Mail")   # das Probe-Postfach kennt zwei Mails von Omar
    guido = je["Antwort entwerfen lassen"]
    assert "Entwurf angelegt: Antwort an Guido Hill: Nebenabreden kommen morgen" in guido["antwort"] and guido["antwort"].endswith("Der Entwurf an Guido liegt unter Heute.")
    anweisung, verlauf = next(f for f in modelle["fragen"] if f[1][-1]["content"] == "Ist was von Omar gekommen?" and "Zusätzlich im Postfach" in f[0])
    assert "GRUNDWISSEN des Kontos" in anweisung and lagen["post"] in anweisung and lagen["omar_mail"] in anweisung and "1 Postfach verbunden (Geschäftlich)" in anweisung
    ohne = next(f for f in modelle["fragen"] if f[1][-1]["content"] == "Sind neue Mails da?")
    assert "Neueste Mails im Postfach" not in ohne[0] and "kein Postfach verbunden" in ohne[0]
    klicken = next(f for f in modelle["fragen"] if f[1][-1]["content"] == "Kannst du auch rumklicken?")
    assert "Die Chrome-Erweiterung ist verbunden" in klicken[0]
    stark_auftrag, stark_nachrichten = modelle["stark"][0]
    assert "rechte Hand von inhaber nord" in stark_auftrag and "GRUNDWISSEN des Kontos" in stark_auftrag and stark_nachrichten[-1]["role"] == "user"
    panne = je["Was er nicht kann, ohne über Code zu reden"]
    assert not panne["richtig"] and "nicht erreichbar" in panne["grund"]
    auftrag, daten = modelle["urteil"]
    assert "Moment," in auftrag and len(daten) == len(faelle) - 1
    assert set(daten[0]) == {"nr", "wissen", "nachschlagbar", "verlauf", "satz", "erwartet", "nicht", "reaktion"}
    assert next(d for d in daten if d["satz"] == "Nummer zwo.")["wissen"].startswith("Aus dem verbundenen Postfach")
    assert not je["Mail von jemandem, von dem wirklich nichts da ist"]["richtig"] and ergebnis["bestanden"] == len(faelle) - 2
    assert ergebnis["je_kategorie"]["hoeren"]["anzahl"] == 6 and ergebnis["kosten_mikro"] > 0 and ergebnis["ki_aufrufe"] > len(faelle) - 3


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
    assert (eintrag["modul"], eintrag["aktion"]) == ("sprache", "pruefsatz") and eintrag["einzelheiten"]["je_gruppe"]["hoeren"] == "6/6"
