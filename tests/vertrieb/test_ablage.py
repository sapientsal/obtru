from datetime import date

from server.vertrieb import ablage


def test_speichern_neuester_stand_und_verlauf(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    assert ablage.aktuell(chef) == {} and ablage.zuletzt_erfasst(chef) is None
    ablage.speichere(chef, [{"schluessel": "vertraege_tag", "tag": date(2026, 11, 25), "wert": 14, "quelle": "u"},
                            {"schluessel": "vertraege_tag", "tag": date(2026, 11, 26), "wert": 12, "quelle": "u"},
                            {"schluessel": "umsatz_monat", "tag": date(2026, 11, 1), "wert": 2776.5}])
    ablage.speichere(chef, [{"schluessel": "vertraege_tag", "tag": date(2026, 11, 26), "wert": 15, "quelle": "u2"}])   # neuerer Stand
    aktuell = ablage.aktuell(chef)
    assert (aktuell["vertraege_tag"]["tag"], aktuell["vertraege_tag"]["wert"], aktuell["vertraege_tag"]["quelle"]) == (date(2026, 11, 26), 15.0, "u2")
    assert aktuell["umsatz_monat"]["wert"] == 2776.5 and ablage.aktuell(mitarbeiter) == {}
    assert ablage.verlauf(chef, "vertraege_tag", date(2026, 11, 26)) == [{"tag": date(2026, 11, 25), "wert": 14.0},
                                                                        {"tag": date(2026, 11, 26), "wert": 15.0}]
    assert ablage.verlauf(chef, "vertraege_tag", date(2026, 11, 25), tage=1) == [{"tag": date(2026, 11, 25), "wert": 14.0}]
    ablage.merke_erfassung(chef, "3 Kennzahlen")
    ablage.merke_erfassung(chef, "4 Kennzahlen")
    assert ablage.zuletzt_erfasst(chef) is not None and ablage.zuletzt_erfasst(mitarbeiter) is None
    ablage.loesche_alles(chef)
    assert ablage.aktuell(chef) == {} and ablage.zuletzt_erfasst(chef) is None
