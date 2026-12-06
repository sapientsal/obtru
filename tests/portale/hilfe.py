"""Ein nachgebauter Arbeitskopf, der wie der echte durch das Testportal findet."""

from server.portale.lesen import Schritt

VERBRAUCH = {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 3000, "ausgabe": 80, "cache_gelesen": 0}


def kopf(aufrufe: list):
    async def arbeite(auftrag, daten, form, beilagen=None):
        aufrufe.append(daten)
        seite, besucht = daten["seite"], {eintrag["adresse"] for eintrag in daten["bisher"]}
        inhalt = "Verträge pro Tag und Woche" if "gestern" in seite["text"] else f"Seite {seite['titel']}"
        if "gestern" in seite["text"]:
            zahl = seite["text"].split("gestern")[1].strip(": \t\n").split()[0]
            return Schritt(art="antwort", antwort=f"Gestern wurden {zahl} Verträge gemacht.", seite_inhalt=inhalt), VERBRAUCH
        gelernt = next((k["adresse"] for k in daten["karte"] if "Verträge" in k["inhalt"] and k["adresse"] not in besucht), None)
        if gelernt:
            return Schritt(art="gehe_zu", adresse=gelernt, seite_inhalt=inhalt), VERBRAUCH
        verweis = next((v for v in seite["verweise"] if v["text"] in ("Statistik", "Auswertungen") and v["ziel"] not in besucht), None)
        if verweis:
            return Schritt(art="gehe_zu", nr=verweis["nr"], seite_inhalt=inhalt), VERBRAUCH
        return Schritt(art="nicht_gefunden", antwort="Ich sehe nur Kunden.", seite_inhalt=inhalt), VERBRAUCH
    return arbeite
