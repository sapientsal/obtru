"""Welche Liste passt zu welchem Händler: feste Regeln, keine KI, damit jede Zuordnung nachvollziehbar ist.

Ein Fahrzeug passt zu einem Händler, wenn
- seine Marke zu den Marken des Händlers gehört (Mercedes-Benz = Mercedes, VW = Volkswagen),
- es höchstens so viele Kilometer hat, wie der Händler will (fehlt eine Angabe, zählt sie nicht),
- es höchstens so alt ist, wie der Händler will (Alter = dieses Jahr minus Baujahr).
Händler ohne Marken bekommen nichts: Von ihnen wissen wir nicht, was sie kaufen.
Was schon als Entwurf geschrieben oder gesendet ist, ändert eine neue Zuordnung nicht.
"""

import re
from datetime import date, datetime, timedelta, timezone

from server.angebote import ablage, antworten
from server.kern.tuer import firmen_verbindung, protokolliere

GLEICHE_MARKEN = {"vw": "volkswagen", "mercedes": "mercedesbenz", "mb": "mercedesbenz", "benz": "mercedesbenz", "bmwi": "bmw",
                  "skoda": "skoda", "škoda": "skoda", "citroen": "citroen", "citroën": "citroen", "landrover": "landrover", "ds": "dsautomobiles"}
NEU_TAGE = 7                     # nach dem Händler-Lesen werden Listen der letzten Woche neu zugeordnet


def marke(text: str) -> str:
    """Eine Marke in einheitlicher Form: klein, ohne Leer- und Sonderzeichen, mit den üblichen Kurzformen."""
    form = re.sub(r"[^a-z0-9šë]", "", (text or "").lower())
    return GLEICHE_MARKEN.get(form, form.replace("š", "s").replace("ë", "e"))


def _gleiche_marke(a: str, b: str) -> bool:
    return bool(a and b) and (a == b or (min(len(a), len(b)) >= 3 and (a.startswith(b) or b.startswith(a))))


def passt(haendler: dict, fahrzeug: dict, jahr: int) -> bool:
    marken = [marke(m) for m in haendler["marken"]]
    if not any(_gleiche_marke(marke(fahrzeug.get("marke", "")), m) for m in marken):
        return False
    if haendler["max_km"] and fahrzeug.get("km") is not None and fahrzeug["km"] > haendler["max_km"]:
        return False
    if haendler["max_jahre"] and fahrzeug.get("jahr") and jahr - fahrzeug["jahr"] > haendler["max_jahre"]:
        return False
    return True


def grund(haendler: dict, fahrzeuge: list[dict], zeilen: list[int], jahr: int) -> str:
    """Der Satz für Omar, etwa „Opel · 12 von 15 Stück passen (bis 50.000 km, ab Baujahr 2023)“."""
    marken = sorted({fahrzeuge[z].get("marke", "") for z in zeilen} - {""})
    passend = sum(fahrzeuge[z]["stueck"] for z in zeilen)
    alle = sum(f["stueck"] for f in fahrzeuge if any(_gleiche_marke(marke(f.get("marke", "")), marke(m)) for m in haendler["marken"]))
    grenzen = [f"bis {haendler['max_km']:,} km".replace(",", ".") if haendler["max_km"] else "",
               f"ab Baujahr {jahr - haendler['max_jahre']}" if haendler["max_jahre"] else ""]
    zusatz = ", ".join(g for g in grenzen if g)
    return f"{', '.join(marken)} · {passend} von {alle} Stück passen" + (f" ({zusatz})" if zusatz else "")


def ordne(fahrzeuge: list[dict], haendler: list[dict], jahr: int) -> list[dict]:
    """Für jeden Händler, zu dem mindestens ein Fahrzeug passt: haendler_id, zeilen, stueck, grund."""
    ergebnis = []
    for h in haendler:
        zeilen = [nr for nr, f in enumerate(fahrzeuge) if passt(h, f, jahr)]
        if zeilen:
            ergebnis.append({"haendler_id": h["id"], "zeilen": zeilen, "stueck": sum(fahrzeuge[z]["stueck"] for z in zeilen),
                             "grund": grund(h, fahrzeuge, zeilen, jahr)})
    return ergebnis


def ordne_liste_zu(konto: dict, liste_id, heute: date | None = None) -> int:
    """Ordnet eine Liste allen Händlern zu und speichert es. Gibt zurück, wie viele Händler passen."""
    liste = ablage.hole(konto, liste_id)
    if liste is None or liste["fehler"]:
        return 0
    abgemeldet = antworten.abgemeldet(konto)               # wer keine Listen mehr will, bekommt auch keine
    haendler = [h for h in ablage.haendler(konto) if not abgemeldet.intersection(e.lower() for e in h["emails"])]
    zuordnungen = ordne(liste["fahrzeuge"], haendler, (heute or date.today()).year)
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("DELETE FROM angebot_zuordnungen WHERE liste_id = %s AND konto_id = %s AND status = 'offen'", (liste_id, konto["id"]))
        for z in zuordnungen:
            verbindung.execute(
                "INSERT INTO angebot_zuordnungen (firma_id, konto_id, liste_id, haendler_id, zeilen, stueck, grund) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s) ON CONFLICT (liste_id, haendler_id) DO NOTHING",
                (konto["firma_id"], konto["id"], liste_id, z["haendler_id"], z["zeilen"], z["stueck"], z["grund"]))
    protokolliere(konto["firma_id"], "angebote", "zugeordnet", konto["id"], einzelheiten={"haendler": len(zuordnungen)})
    return len(zuordnungen)


def ordne_neue_zu(konto: dict) -> int:
    """Nach dem Händler-Lesen: die Listen der letzten Woche neu zuordnen. Gibt zurück, wie viele Listen es waren."""
    grenze = datetime.now(timezone.utc) - timedelta(days=NEU_TAGE)
    listen = [l for l in ablage.liste(konto) if l["eingegangen_am"] >= grenze and not l["fehler"]]
    for liste in listen:
        ordne_liste_zu(konto, liste["id"])
    return len(listen)


def passende(konto: dict, liste_id) -> list[dict]:
    """Die Händler zu einer Liste, mit Grund und Stand, die meisten Stück zuerst."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "SELECT z.id, z.haendler_id, h.name, h.emails, z.stueck, z.grund, z.status FROM angebot_zuordnungen z "
            "JOIN angebot_haendler h ON h.id = z.haendler_id WHERE z.liste_id = %s AND z.konto_id = %s ORDER BY z.stueck DESC, h.name",
            (liste_id, konto["id"])).fetchall()
