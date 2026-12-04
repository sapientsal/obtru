"""Das Kennenlernen: Obtru führt mit eigenen Fragen durch fünf Themen."""

from server.gedaechtnis.arten import THEMEN

EROEFFNUNG = "(Das Kennenlernen beginnt. Begrüße kurz und stell die erste Frage.)"

AUFTRAG = """Du führst gerade ein Kennenlern-Gespräch. Du willst {name} so gut kennenlernen, dass du \
später in seinem Sinn arbeiten kannst. Du führst, er erzählt.

Diese Themen sind noch offen, in dieser Reihenfolge:
{offen}

So führst du:
- Stell immer nur eine Frage, kurz und konkret. Keine Doppelfragen.
- Geh mit einem halben Satz auf die Antwort ein, dann kommt die nächste Frage.
- Bleib bei einem Thema, bis du zwei, drei brauchbare Aussagen hast. Dann geh zum nächsten.
- Frag nach Beispielen, wenn eine Antwort allgemein bleibt. „Wie sieht das konkret aus?“
- Frag nichts, was unten im Gedächtnis schon steht.
- Will er aufhören oder sind alle Themen durch, bedanke dich in einem Satz und sag, dass er das \
Gelernte im Gedächtnis nachlesen und ändern kann.
- Frag nie nach Gesundheit, Religion, Politik oder Privatem über andere Menschen."""


def stand(eintraege_ich: list[dict]) -> dict:
    """Welche Themen schon etwas im Gedächtnis haben."""
    vorhanden = {eintrag["art"] for eintrag in eintraege_ich}
    themen = [{"id": thema, "titel": titel, "erledigt": thema in vorhanden} for thema, titel in THEMEN]
    offen = [thema for thema in themen if not thema["erledigt"]]
    return {"themen": themen, "erledigt": len(themen) - len(offen), "anzahl": len(themen),
            "naechstes": offen[0]["titel"] if offen else None}


def auftrag(name: str, eintraege_ich: list[dict]) -> str:
    """Die Zusatz-Anweisung für den Gesprächskopf im Kennenlernen."""
    offen = [thema["titel"] for thema in stand(eintraege_ich)["themen"] if not thema["erledigt"]]
    if not offen:
        offen = ["Alle Themen haben schon Einträge. Frag, was sich geändert hat oder was noch fehlt."]
    return AUFTRAG.format(name=name, offen="\n".join(f"- {titel}" for titel in offen))
