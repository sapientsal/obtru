from server.kern.datenbank import firmen_verbindung
from server.erweiterung import ablage


def test_koppeln_erkennen_und_trennen(personen):
    chef, kollege, fremd = personen["nord_inhaber"], personen["nord_mitarbeiter"], personen["sued_inhaber"]
    schluessel = ablage.kopple(chef, "  Chrome   am Mac ")
    geraet = ablage.geraet_zu(schluessel)
    assert (geraet["konto_id"], geraet["firma_id"]) == (chef["id"], chef["firma_id"]) and ablage.geraet_zu("erfunden") is None
    eigene = ablage.geraete(chef)
    assert [g["name"] for g in eigene] == ["Chrome am Mac"] and eigene[0]["zuletzt_gesehen_am"] and ablage.geraete(kollege) == [] and ablage.geraete(fremd) == []
    with firmen_verbindung(chef["firma_id"]) as verbindung:
        assert schluessel not in str(verbindung.execute("SELECT * FROM erweiterung_geraete").fetchall())      # nur die Prüfsumme liegt in der Datenbank
    assert not ablage.trenne(kollege, eigene[0]["id"]) and ablage.trenne(chef, eigene[0]["id"]) and ablage.geraet_zu(schluessel) is None
    for nr in range(ablage.HOECHSTENS_GERAETE + 2):
        ablage.kopple(chef, f"Chrome {nr}")
    assert len(ablage.geraete(chef)) == ablage.HOECHSTENS_GERAETE


def test_auftraege_warten_und_verfallen(personen):
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    erster = ablage.lege_auftrag_an(chef, "oeffne", "https://porsche.com/")
    zweiter = ablage.lege_auftrag_an(chef, "oeffne", "https://airbnb.de/")
    assert [a["adresse"] for a in ablage.wartende(chef)] == ["https://porsche.com/", "https://airbnb.de/"] and ablage.wartende(kollege) == []
    ablage.schliesse_ab(kollege, erster)
    ablage.schliesse_ab(chef, erster)
    ablage.schliesse_ab(chef, zweiter, "Tab ließ sich nicht öffnen")
    assert ablage.wartende(chef) == []
    alt = ablage.lege_auftrag_an(chef, "oeffne", "https://alt.de/")
    with firmen_verbindung(chef["firma_id"]) as verbindung:
        verbindung.execute("UPDATE erweiterung_auftraege SET erstellt_am = now() - interval '25 hours' WHERE id = %s", (alt,))
    assert ablage.wartende(chef) == []
    with firmen_verbindung(chef["firma_id"]) as verbindung:
        assert [z["status"] for z in verbindung.execute("SELECT status FROM erweiterung_auftraege ORDER BY erstellt_am").fetchall()] == ["verfallen", "erledigt", "fehler"]
