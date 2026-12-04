"""Die Websites, auf denen Obtru für eine Person schon gearbeitet hat (Entscheidung 046).

Aus Salems Test: Er musste „crm.unfoldsales.de“ fünfmal sagen und buchstabieren. Ein Mensch merkt sich nach dem ersten
Mal, was „das CRM“ ist. Hier steht je Person, welche Rechner sie mit Obtru besucht hat und wie die Seite dort heißt.
"""

import re

from server.erweiterung.erfahrung import PROBE
from server.kern.tuer import firmen_verbindung

HOECHSTENS = 15


def merke(konto: dict, bereich: str, titel: str = "") -> None:
    """Hält fest, dass Obtru für die Person auf dieser Website war. Der Titel wird nur gesetzt, wenn er etwas sagt."""
    if not 3 <= len(bereich) <= 253 or PROBE.get():
        return
    titel = " ".join(titel.split())[:120]
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("INSERT INTO erweiterung_orte (firma_id, konto_id, bereich, titel) VALUES (%s, %s, %s, %s) ON CONFLICT (konto_id, bereich) "
                           "DO UPDATE SET anzahl = erweiterung_orte.anzahl + 1, zuletzt = now(), "
                           "titel = CASE WHEN EXCLUDED.titel <> '' THEN EXCLUDED.titel ELSE erweiterung_orte.titel END",
                           (konto["firma_id"], konto["id"], bereich.lower(), titel))


def liste(konto: dict) -> list[dict]:
    """Die Websites der Person, die zuletzt besuchten zuerst: {bereich, titel, anzahl}."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("SELECT bereich, titel, anzahl FROM erweiterung_orte WHERE konto_id = %s ORDER BY zuletzt DESC LIMIT %s",
                                  (konto["id"], HOECHSTENS)).fetchall()


def finde(orte: list[dict], gesagt: str) -> str | None:
    """Welche bekannte Website die Person meint, wenn sie nur einen Namen sagt („das CRM“, „Booking“). None, wenn keine oder mehrere passen."""
    worte = [w for w in re.findall(r"[a-zäöüß0-9]{3,}", gesagt.lower()) if w not in ("das", "die", "der", "mein", "meine", "meinem", "unser", "unsere", "seite", "website")]
    treffer = [ort["bereich"] for ort in orte if any(w in re.split(r"[.\-]", ort["bereich"]) or w in ort["titel"].lower().split() for w in worte)]
    return treffer[0] if len(set(treffer)) == 1 else None


def namen(orte: list[dict]) -> list[str]:
    """Wie diese Websites heißen, für die Spracherkennung und zum Abgleich verhörter Namen: Titel und Rechner."""
    return list(dict.fromkeys(name for ort in orte for name in (ort["titel"], ort["bereich"]) if name))


def als_text(orte: list[dict]) -> str:
    if not orte:
        return ""
    return ("Websites, auf denen du für die Person schon gearbeitet hast: " + ", ".join(f"{o['bereich']}" + (f" („{o['titel']}“)" if o["titel"] else "") for o in orte)
            + ". Meint die Person eine davon (etwa „das CRM“ oder nur den Namen), nimm deren Adresse und frag nicht noch einmal danach.")
