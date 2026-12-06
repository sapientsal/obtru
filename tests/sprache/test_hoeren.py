from server.sprache import hoeren


def test_stopp_heisst_still_sein():
    for satz in ("Stop.", "Stopp!", "stopp", "Halt.", "Okay, stopp.", "Ja danke, reicht.", "Sei still.", "Hör auf bitte.", "Obtru, stopp mal.", "Schon gut."):
        assert hoeren.ist_ruhe(satz), satz
    for satz in ("Stopp das Senden an die Händler.", "Halt die Agenten an.", "Hör auf zu senden.", "Halte mir den Termin frei.", "Reicht das Budget noch?",
                 "Ja, ich halte die raus.", "", "Danke."):
        assert not hoeren.ist_ruhe(satz), satz


def test_halbe_saetze_aus_den_echten_gespraechen():
    for satz in ("Ich", "Und in der Regel,", "Kannst du", "Also wenn", "Ich wollte noch", "Göttingen und", "Hm"):
        assert hoeren.unvollstaendig(satz), satz
    for satz in ("Ja", "Nein.", "Danke.", "Nummer zwo.", "Stop.", "Öffne Porsche bitte.", "Was geht ab?", "Kannst du auch rumklicken?", "Schnell", "3",
                 "Ja, mach mal.", "Ruf die Mails neu ab.", "Wie lange dauert denn gründlich?", "", "Ich hab aber heute eine neue E-Mail bekommen, die hast du noch nicht mit aufgenommen von Dirk."):
        assert not hoeren.unvollstaendig(satz), satz


def test_kurze_bitten_die_auf_das_oder_mal_enden_sind_fertig():
    """Analyse vom 03.12.2026: „Mach das“ galt als halber Satz, und Obtru wartete über eine Sekunde, obwohl die Antwort schon fertig war."""
    for satz in ("Mach das", "Zeig mir die", "Lies mal", "Ja mach mal", "Das auch"):
        assert not hoeren.unvollstaendig(satz), satz
    for satz in ("Ich wollte noch", "Kannst du", "Und dann ist"):
        assert hoeren.unvollstaendig(satz), satz
    assert hoeren.GEDULD_SEKUNDEN <= 1.0
