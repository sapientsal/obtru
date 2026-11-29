from datetime import date, datetime

from server.anbieter import tuer as anbieter
from server.briefing import ablage, erstellen, quellen
from server.briefing.erstellen import Text
from server.briefing.quellen import Teil
from server.kern import protokoll

TAG = date(2026, 11, 29)
MORGENS = datetime(2026, 11, 29, 7, 0)
VERBRAUCH = {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 800, "ausgabe": 90, "cache_gelesen": 0}


async def test_ruhiger_tag_ohne_ki(personen, monkeypatch):
    async def arbeite(*a, **k):
        raise AssertionError("ohne Stoff kein Aufruf")

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    briefing = await erstellen.erstelle(personen["nord_inhaber"], TAG, jetzt=MORGENS)
    assert briefing["text"] == "Guten Morgen, inhaber. Heute ist es ruhig: Nichts wartet auf dein Ja und nichts ist fällig."
    assert (briefing["quelle"], briefing["punkte"]) == ("vorlage", [])


async def test_ki_schreibt_aus_den_fakten_und_es_bleibt_fuer_den_tag(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    quellen.registriere_quelle("aufgaben", "Aufgaben", 10, lambda konto: Teil(["Heute fällig: König nachfassen."], {"heute_faellig": ["König"]}))
    gesehen = []

    async def arbeite(auftrag, daten, form):
        gesehen.append((auftrag, daten, form))
        return Text(kopfzeile="Heute  eine Sache.", text="Guten Morgen, inhaber.  Heute fällig: König nachfassen."), VERBRAUCH

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    briefing = await erstellen.erstelle(chef, TAG, jetzt=MORGENS)
    assert (briefing["text"], briefing["quelle"]) == ("Guten Morgen, inhaber. Heute fällig: König nachfassen.", "ki")
    assert briefing["kopfzeile"] == "Heute eine Sache."
    assert briefing["punkte"] == [{"bereich": "Aufgaben", "text": "Heute fällig: König nachfassen.", "ziel": "heute", "handeln": True}]
    auftrag, daten, form = gesehen[0]
    assert "Sonntag" in auftrag and "Guten Morgen, inhaber." in auftrag and form is Text
    assert daten["Aufgaben"] == {"kurz": ["Heute fällig: König nachfassen."], "heute_faellig": ["König"]}
    assert daten["heute"] == {"datum": "2026-11-29", "wochentag": "Sonntag", "uhrzeit": "07:00"}
    await erstellen.erstelle(chef, TAG, jetzt=MORGENS)
    assert len(gesehen) == 1                                                    # am selben Tag nicht noch einmal
    await erstellen.erstelle(chef, TAG, neu=True, jetzt=MORGENS)
    assert len(gesehen) == 2
    assert any(e["aktion"] == "briefing_geschrieben" for e in protokoll.lies(chef))


async def test_ohne_ki_aus_den_saetzen_der_quellen(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    quellen.registriere_quelle("a", "Aufgaben", 10, lambda konto: Teil(["Heute fällig: König nachfassen."]))
    quellen.registriere_quelle("b", "Agenten", 50, lambda konto: Teil(["Über Nacht: 2 neue Listen."]))

    async def arbeite(*a, **k):
        raise anbieter.AnbieterFehler("gestört")

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    briefing = await erstellen.erstelle(chef, TAG, jetzt=datetime(2026, 11, 29, 14, 0))
    assert briefing["text"] == "Guten Tag, inhaber. Heute fällig: König nachfassen. Über Nacht: 2 neue Listen."
    assert briefing["quelle"] == "vorlage"


async def test_morgenlauf_meldet_sich_und_text_fuers_gespraech(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    gemeldet = []
    monkeypatch.setattr(erstellen.mitteilungen, "melde", lambda *a: gemeldet.append(a) or "gesendet")
    monkeypatch.setattr(erstellen, "heute", lambda: TAG)
    assert erstellen.als_text(chef) == ""
    await erstellen.morgens(chef)
    assert ablage.vom_tag(chef, TAG) and "Heute ist es ruhig" in erstellen.als_text(chef)
    assert gemeldet == [(chef, "briefing", "Dein Briefing ist da", "Ruhiger Tag. Nichts wartet auf dich.", "heute", "briefing:2026-11-29")]
    ablage.merke_gehoert(chef, TAG)
    await erstellen.morgens(chef)
    assert len(gemeldet) == 1                                   # schon gehört: keine Mitteilung mehr


def test_kopfzeile_ohne_ki():
    handeln = quellen.Quelle("a", "Aufgaben", 10, lambda k: None)
    wissen = quellen.Quelle("b", "Agenten", 50, lambda k: None)
    assert erstellen.vorlage_kopfzeile([]) == "Ruhiger Tag. Nichts wartet auf dich."
    assert erstellen.vorlage_kopfzeile([(handeln, Teil(["Heute fällig: König."])), (wissen, Teil(["Über Nacht: 2 Listen."]))]) == "Heute fällig: König."
    assert erstellen.vorlage_kopfzeile([(handeln, Teil(["a", "b"])), (wissen, Teil(["c"]))]) == "2 Punkte für heute."
    assert erstellen.vorlage_kopfzeile([(wissen, Teil(["c"]))]) == "Ruhiger Tag. Nur ein paar Neuigkeiten."


async def test_auch_unerwartete_fehler_der_ki_lassen_das_briefing_entstehen(personen, monkeypatch):
    quellen.registriere_quelle("a", "Aufgaben", 10, lambda konto: Teil(["Heute fällig: König nachfassen."]))

    async def arbeite(*a, **k):
        raise TypeError("kein Schlüssel")

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    briefing = await erstellen.erstelle(personen["nord_inhaber"], TAG, jetzt=MORGENS)
    assert briefing["quelle"] == "vorlage" and briefing["text"].endswith("König nachfassen.")
