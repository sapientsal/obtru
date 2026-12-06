from datetime import date

import pytest

from server.gedaechtnis import ablage, aufraeumen
from server.kern.tuer import firmen_verbindung


def eintrag(konto, text, art="vorhaben", bereich="ich"):
    return ablage.lege_an(konto, bereich, art, text, "gesagt")


def texte(konto, bereich="ich"):
    return sorted(e["text"] for e in ablage.liste(konto)[bereich])


def test_veraltet_stimmt_noch_oder_vorbei(personen):
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    a, b = eintrag(chef, "Du baust einen Webshop."), eintrag(chef, "Du suchst ein Büro.")
    assert aufraeumen.schlage_vor(chef, "ich", "veraltet", [a], zusatz="2026-08-01") and not aufraeumen.schlage_vor(chef, "ich", "veraltet", [a], zusatz="2026-08-01")
    assert aufraeumen.schlage_vor(chef, "ich", "veraltet", [b], zusatz="2026-08-01")
    offen = aufraeumen.offene(chef)
    assert [v["eintraege"][0]["text"] for v in offen] == ["Du baust einen Webshop.", "Du suchst ein Büro."] and aufraeumen.offene(kollege) == []
    assert aufraeumen.frage(offen[0]).startswith("Stimmt noch: „Du baust einen Webshop.“? (zuletzt bestätigt am ")
    assert aufraeumen.entscheide(kollege, offen[0]["id"], "stimmt") is None and aufraeumen.entscheide(chef, offen[0]["id"], "zusammen") is None
    assert aufraeumen.entscheide(chef, offen[0]["id"], "stimmt") == "bestaetigt" and aufraeumen.entscheide(chef, offen[0]["id"], "stimmt") is None
    assert aufraeumen.entscheide(chef, offen[1]["id"], "vorbei") == "beendet"
    assert texte(chef) == ["Du baust einen Webshop."] and aufraeumen.offene(chef) == []
    assert [f["text"] for f in ablage.frueher(chef)] == ["Du suchst ein Büro."]                    # nichts verschwindet still
    assert ablage.stelle_wieder_her(chef, b) and texte(chef) == ["Du baust einen Webshop.", "Du suchst ein Büro."]
    assert not ablage.stelle_wieder_her(chef, b) and not ablage.stelle_wieder_her(kollege, a)


def test_doppeltes_zusammenfuehren_oder_lassen(personen):
    chef = personen["nord_inhaber"]
    a, b, c = eintrag(chef, "Du schreibst kurz.", "stil"), eintrag(chef, "Du magst kurze Mails.", "stil"), eintrag(chef, "Du duzt Kunden.", "stil")
    assert aufraeumen.schlage_vor(chef, "ich", "doppelt", [a, b], "Du schreibst Mails kurz.", "Beide sagen dasselbe.")
    assert not aufraeumen.schlage_vor(chef, "ich", "doppelt", [b, a], "Anders formuliert")           # dieselben zwei, andere Reihenfolge
    assert aufraeumen.schlage_vor(chef, "ich", "doppelt", [a, c], "Du schreibst kurz und duzt.")
    erster, zweiter = aufraeumen.offene(chef)
    assert "Zusammenführen zu „Du schreibst Mails kurz.“?" in aufraeumen.frage(erster)
    assert aufraeumen.entscheide(chef, erster["id"], "zusammen") == "zusammengefuehrt"
    assert texte(chef) == ["Du duzt Kunden.", "Du schreibst Mails kurz."]
    neu = next(e for e in ablage.liste(chef)["ich"] if e["text"] == "Du schreibst Mails kurz.")
    assert neu["quelle"] == aufraeumen.QUELLE and {f["abgeloest_durch"] for f in ablage.frueher(chef)} == {neu["id"]}
    assert aufraeumen.offene(chef) == []                                                             # der zweite Vorschlag hat sich erledigt: a gilt nicht mehr
    d = eintrag(chef, "Du duzt alle Kunden.", "stil")
    aufraeumen.schlage_vor(chef, "ich", "doppelt", [c, d], "Du duzt Kunden.")
    assert aufraeumen.entscheide(chef, aufraeumen.offene(chef)[0]["id"], "lassen") == "gelassen" and len(texte(chef)) == 3
    assert not aufraeumen.schlage_vor(chef, "ich", "doppelt", [d, c], "Noch einmal")                 # Abgelehntes kommt nicht wieder
    with pytest.raises(ValueError):
        ablage.fuehre_zusammen(chef, [c], "x")


def test_widerspruch_und_firmenwissen_nur_fuer_die_leitung(personen):
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    alt, neu = eintrag(chef, "Angebote gibt der Vertrieb frei.", "regel", "firma"), eintrag(chef, "Angebote gibt nur die Geschäftsführung frei.", "regel", "firma")
    assert aufraeumen.schlage_vor(chef, "firma", "widerspruch", [neu, alt], grund="Die zweite Regel ist neuer.")
    assert aufraeumen.offene(kollege) == [] and len(aufraeumen.offene(chef)) == 1
    vorschlag = aufraeumen.offene(chef)[0]
    assert "Was gilt?" in aufraeumen.frage(vorschlag) and aufraeumen.entscheide(kollege, vorschlag["id"], "erstes") is None
    assert aufraeumen.entscheide(chef, vorschlag["id"], "erstes") == "beendet" and texte(chef, "firma") == ["Angebote gibt nur die Geschäftsführung frei."]
    x, y = eintrag(chef, "Du arbeitest montags nicht.", "arbeitsweise"), eintrag(chef, "Du bist montags im Büro.", "arbeitsweise")
    aufraeumen.schlage_vor(chef, "ich", "widerspruch", [x, y])
    assert aufraeumen.entscheide(chef, aufraeumen.offene(chef)[0]["id"], "zweites") == "beendet" and texte(chef) == ["Du bist montags im Büro."]


def test_grenzen_und_gefragt(personen):
    chef = personen["nord_inhaber"]
    nummern = [eintrag(chef, f"Vorhaben {n}") for n in range(aufraeumen.HOECHSTENS_OFFEN + 1)]
    angelegt = [aufraeumen.schlage_vor(chef, "ich", "abgelaufen", [n], grund="Die Messe war im Oktober.") for n in nummern]
    assert angelegt.count(True) == aufraeumen.HOECHSTENS_OFFEN and angelegt[-1] is False
    offen = aufraeumen.offene(chef)
    assert aufraeumen.frage(offen[0]) == "Gilt noch: „Vorhaben 0“? Die Messe war im Oktober."
    aufraeumen.markiere_gefragt(chef, [offen[0]["id"]], date(2026, 12, 2))
    assert aufraeumen.offene(chef)[0]["gefragt_am"] == date(2026, 12, 2) and aufraeumen.offene(chef)[1]["gefragt_am"] is None
    ablage.loesche(chef, nummern[1])                                                                   # vergessen: der Vorschlag dazu fällt weg
    assert len(aufraeumen.offene(chef)) == aufraeumen.HOECHSTENS_OFFEN - 1
    with firmen_verbindung(chef["firma_id"]) as verbindung:
        verbindung.execute("UPDATE gedaechtnis_aufraeumen SET art = 'veraltet', erstellt_am = now() - interval '1 day' WHERE id = %s", (offen[2]["id"],))
    ablage.bestaetige(chef, nummern[2])                                                                # inzwischen im Gespräch bestätigt
    assert offen[2]["id"] not in [v["id"] for v in aufraeumen.offene(chef)]
    for falsch in (("ich", "quatsch", [nummern[0]]), ("alle", "veraltet", [nummern[0]]), ("ich", "veraltet", [])):
        with pytest.raises(ValueError):
            aufraeumen.schlage_vor(chef, *falsch)
