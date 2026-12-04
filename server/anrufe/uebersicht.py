"""Die Übersicht für die Leitung (Entscheidung 050): je Person Zahlen und Schwerpunkte aus ihren ausgewerteten Anrufen.

Das Programm rechnet nur mit Noten und Zählwerten. Mitschrift, Zitate, Kundennamen und der Coaching-Text bleiben bei
der Person, die telefoniert hat. Schwächen nennt die Übersicht erst ab einigen Anrufen, damit ein einzelnes schlechtes
Gespräch niemanden abstempelt. Eine Rangliste gibt es nicht: Die Personen stehen nach Namen geordnet.
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from server.anrufe import ablage
from server.aufgaben import tuer as aufgaben
from server.meetings import tuer as meetings

MINDESTENS_ANRUFE = 3          # darunter keine Aussage über Stärken und Schwächen
PHASE = {"einstieg": "Einstieg", "bedarf": "Bedarf erfragen", "nutzen": "Nutzen zeigen", "einwaende": "Umgang mit Einwänden", "abschluss": "Nächsten Schritt festmachen"}
TAGE = (7, 30, 90)


def zahl(wert: float) -> str:
    return f"{wert:.1f}".replace(".", ",")


def _schnitt(werte: list[float]) -> float | None:
    return round(sum(werte) / len(werte), 1) if werte else None


def fasse(name: str, anrufe: list[dict], folgen: dict) -> dict:
    """Eine Person: anrufe = [{auswertung, kennzahlen}] in zeitlicher Folge, folgen = {erledigt, offen, ueberfaellig, ohne_freigabe}."""
    echte = [a for a in anrufe if a["auswertung"].get("verkaeufer") and a["auswertung"].get("gesamt")]          # ohne „kein Kundengespräch“
    noten = [a["auswertung"]["gesamt"] for a in echte]
    phasen = {phase: _schnitt([p["note"] for a in echte for p in a["auswertung"].get("phasen", []) if p["phase"] == phase and p["note"] > 0]) for phase in PHASE}
    einwaende = [e["bewertung"] for a in echte for e in a["auswertung"].get("einwaende", [])]
    ergebnisse: dict[str, int] = {}
    for a in echte:
        ergebnisse[a["auswertung"].get("ergebnis", "offen")] = ergebnisse.get(a["auswertung"].get("ergebnis", "offen"), 0) + 1
    rede, fragen = _schnitt([a["kennzahlen"]["redeanteil"] for a in echte if "redeanteil" in a["kennzahlen"]]), _schnitt([a["kennzahlen"]["fragen"] for a in echte if "fragen" in a["kennzahlen"]])
    haelfte = len(noten) // 2
    person = {"name": name, "anrufe": len(echte), "gesamt": _schnitt(noten), "trend": round(_schnitt(noten[haelfte:]) - _schnitt(noten[:haelfte]), 1) if len(noten) >= 6 else None,
              "ergebnisse": ergebnisse, "phasen": [{"phase": phase, "name": PHASE[phase], "schnitt": schnitt} for phase, schnitt in phasen.items()],
              "redeanteil": round(rede) if rede is not None else None, "fragen": fragen,
              "einwaende": {art: einwaende.count(art) for art in ("gut", "ausbaufaehig", "uebergangen")}, "folgen": folgen, "staerken": [], "schwaechen": []}
    if len(echte) < MINDESTENS_ANRUFE:
        return person
    for phase, schnitt in phasen.items():
        if schnitt is not None and schnitt <= 2.9:
            person["schwaechen"].append(f"{PHASE[phase]}: im Schnitt {zahl(schnitt)} von 5")
        elif schnitt is not None and schnitt >= 4:
            person["staerken"].append(f"{PHASE[phase]}: im Schnitt {zahl(schnitt)} von 5")
    if rede is not None and rede > 60:
        person["schwaechen"].append(f"Redet selbst viel: {round(rede)} % Redeanteil")
    if fragen is not None and fragen < 4:
        person["schwaechen"].append(f"Stellt wenige Fragen: im Schnitt {zahl(fragen)} je Anruf")
    if len(einwaende) >= 3 and einwaende.count("uebergangen") / len(einwaende) >= 0.4:
        person["schwaechen"].append(f"Übergeht Einwände: {einwaende.count('uebergangen')} von {len(einwaende)}")
    elif len(einwaende) >= 3 and einwaende.count("gut") / len(einwaende) >= 0.7:
        person["staerken"].append(f"Löst Einwände gut: {einwaende.count('gut')} von {len(einwaende)}")
    if ergebnisse.get("offen", 0) / len(echte) >= 0.5:
        person["schwaechen"].append(f"Oft kein fester nächster Schritt: {ergebnisse['offen']} von {len(echte)} Anrufen enden offen")
    if folgen.get("ueberfaellig"):
        person["schwaechen"].append(f"Folgeaufgaben aus Anrufen überfällig: {folgen['ueberfaellig']}")
    if folgen.get("ohne_freigabe", 0) >= 2:
        person["schwaechen"].append(f"{folgen['ohne_freigabe']} Anrufe warten noch auf die Freigabe ihrer Folgeschritte")
    return person


def team(konto: dict, tage: int = 30, jetzt: datetime | None = None) -> dict:
    """Die Übersicht für die Leitung über die letzten Tage. Wirft PermissionError, wenn das Konto nicht leitet."""
    if not aufgaben.ist_leitung(konto):
        raise PermissionError("Die Übersicht sieht nur die Leitung")
    tage = tage if tage in TAGE else 30
    seit = (jetzt or datetime.now(ZoneInfo("Europe/Berlin"))) - timedelta(days=tage)
    je: dict = {}
    for zeile in ablage.team(konto, seit):
        je.setdefault(zeile["konto_id"], {"name": zeile["name"], "anrufe": []})["anrufe"].append(zeile)
    erledigt, wartend = aufgaben.folgen_aus_anrufen(konto, seit.date()), meetings.anrufe_ohne_freigabe(konto)
    personen = [fasse(p["name"], p["anrufe"], {"erledigt": 0, "offen": 0, "ueberfaellig": 0, **erledigt.get(nummer, {}), "ohne_freigabe": wartend.get(nummer, 0)})
                for nummer, p in je.items()]
    return {"tage": tage, "mindestens_anrufe": MINDESTENS_ANRUFE, "personen": sorted(personen, key=lambda p: p["name"].lower())}
