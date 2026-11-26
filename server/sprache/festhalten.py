"""Hält fest, was ein Gespräch verbraucht hat: Protokoll, Kosten, Sprechzeit."""

from server.kern.tuer import berechne_kosten, buche_verbrauch, kosten_zuhoeren, protokolliere


def halte_fest(konto: dict, bericht: dict, einstellungen: dict) -> None:
    """Jede Antwort landet mit Text, Zeiten und Kosten im Protokoll und im Verbrauch."""
    antwortzeit = bericht["schritte"].get("antwortzeit")
    kosten = berechne_kosten(bericht["verbrauch"], bericht["verworfen"])
    protokolliere(
        konto["firma_id"], "sprache", "antwort", konto["id"],
        ergebnis="fehler" if bericht["fehler"] else "ok",
        dauer_ms=None if antwortzeit is None else int(antwortzeit * 1000),
        kosten_mikro=kosten["summe"],
        einzelheiten={**bericht, **einstellungen, "kosten": kosten},
    )
    buche_verbrauch(konto["firma_id"], ki_aufrufe=1 + len(bericht["verworfen"]), kosten_mikro=kosten["summe"])


def halte_gespraech_fest(konto: dict, minuten: float, modell: str) -> None:
    """Am Ende eines Gesprächs: Sprechzeit und die Kosten des Zuhörens."""
    zuhoeren = round(kosten_zuhoeren(modell, minuten) or 0)
    protokolliere(konto["firma_id"], "sprache", "gespraech", konto["id"], kosten_mikro=zuhoeren,
                  einzelheiten={"minuten": minuten, "kosten": {"zuhoeren": zuhoeren}})
    buche_verbrauch(konto["firma_id"], sprachminuten=minuten, kosten_mikro=zuhoeren)


def halte_urteil_fest(konto: dict, verbrauch: dict, lauf_id: str) -> None:
    """Der Schiedsrichter kostet auch: einmal je Testlauf."""
    kosten = berechne_kosten({"denken": verbrauch, "sprechen": {}})
    protokolliere(konto["firma_id"], "sprache", "schiedsrichter", konto["id"], kosten_mikro=kosten["summe"],
                  einzelheiten={"testlauf": lauf_id, "verbrauch": verbrauch, "kosten": kosten})
    buche_verbrauch(konto["firma_id"], ki_aufrufe=1, kosten_mikro=kosten["summe"])
