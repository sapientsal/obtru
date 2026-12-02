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
