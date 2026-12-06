from server.erweiterung import erfahrung


def test_adresse_ohne_anhang_und_nur_schritte_die_weiterfuehren():
    assert erfahrung.ohne_anhang("https://secure.booking.com/mytrips.de.html?sid=geheim123&label=x#oben") == "https://secure.booking.com/mytrips.de.html"
    assert erfahrung.ohne_anhang("http://unsicher.de/") == "" and erfahrung.ohne_anhang("quatsch") == ""
    schritte = ["„Salem Rmeihi“ angeklickt", "„Buchungen & Reisen“ geöffnet (secure.booking.com)", "„geheim@mail.de“ in „E-Mail“ eingetragen",
                "„Suchen“ angeklickt (ging nicht: die Person hat Nein gesagt)", "Beleg „Aurich“ gesichert", "Gemerkt: Umsatz 44.800 €", "linkedin.com geöffnet"]
    assert erfahrung.weg_aus(schritte) == ["„Salem Rmeihi“ angeklickt", "„Buchungen & Reisen“ geöffnet (secure.booking.com)", "linkedin.com geöffnet"]


def test_unterseiten_und_wege_je_person_und_website(personen):
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    assert erfahrung.fuer(chef, "booking.com", "Zeig meine Buchungen") == {"unterseiten": [], "wege": []}
    besucht = {"https://www.booking.com/?sid=abc": "Booking.com", "https://secure.booking.com/mytrips.de.html?sid=abc": "Buchungen & Reisen"}
    erfahrung.merke(chef, "booking.com", "Zeig mir meine Buchungen im November", ["„Salem Rmeihi“ angeklickt", "„Buchungen & Reisen“ geöffnet (secure.booking.com)"], besucht, True)
    erfahrung.merke(chef, "booking.com", "Such ein Hotel in Hamburg", ["„Hamburg“ in „Wohin?“ eingetragen", "„Suchen“ angeklickt"], {"https://www.booking.com/?x=1": ""}, True)
    erfahrung.merke(chef, "booking.com", "Ging schief", ["„Flüge“ geöffnet (booking.com)"], {}, False)                 # nicht geklappt: kein Weg
    wissen = erfahrung.fuer(chef, "booking.com", "Hol mir die Buchungen vom November")
    assert wissen["wege"][0] == {"aufgabe": "Zeig mir meine Buchungen im November", "weg": ["„Salem Rmeihi“ angeklickt", "„Buchungen & Reisen“ geöffnet (secure.booking.com)"]}
    assert len(wissen["wege"]) == 2 and {"titel": "Booking.com", "adresse": "https://www.booking.com/"} in wissen["unterseiten"]
    assert "sid" not in str(wissen) and "Hamburg" not in str(wissen["wege"][1]["weg"])                                    # keine Sitzungskennung, nichts Eingetipptes
    assert {"titel": "Buchungen & Reisen", "adresse": "https://secure.booking.com/mytrips.de.html"} in wissen["unterseiten"]       # auch von secure.booking.com
    assert erfahrung.fuer(chef, "secure.booking.com", "x")["unterseiten"] == wissen["unterseiten"] and erfahrung.stamm("www.Booking.com") == "booking.com"
    assert erfahrung.fuer(kollege, "booking.com", "Buchungen") == {"unterseiten": [], "wege": []}
    assert erfahrung.fuer(personen["sued_inhaber"], "booking.com", "Buchungen") == {"unterseiten": [], "wege": []}
