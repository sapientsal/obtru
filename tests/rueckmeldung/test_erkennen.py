import asyncio

from server.rueckmeldung import ablage, erkennen


def test_erkennt_rueckmeldungen_an_den_worten_der_person():
    for satz in ("Das war falsch.", "Nee, das stimmt nicht.", "Du hast mich falsch verstanden", "Du redest viel zu viel", "Das hast du falsch angeklickt",
                 "Es heißt nicht Anvollzelts, es heißt Unfold Sales", "Ich meinte das CRM", "Rückmeldung: zu langsam", "Das habe ich nicht gesagt"):
        assert erkennen.gemeint(satz), satz
    # aus den echten Gesprächen vom 03.12.2026: Diese Sätze gingen verloren, weil nur wenige feste Formulierungen zählten
    for satz in ("Ich finde, wenn ich dir sone kurze Nachricht gebe, dass Du irgendwie zu viel sprichst oder schau dir das mal genauer an später.", "du machst nichts",
                 "du hast jetzt nichtmal ein neuen tab geöffnet also du machst grad wieder nichts", "schon wieder wurde nichts geöffnet",
                 "es passiert nichts, dann versuch es einfach mal mit einer buchung aus oktober", "du scrollst nicht runter wieso? du hast doch schon drauf geklickt"):
        assert erkennen.gemeint(satz), satz
    for satz in ("Was steht heute an?", "Schreib Omar eine Mail.", "Ja, mach das.", "Ist die Rechnung falsch ausgestellt worden?", "Heute passiert viel, nichts davon ist dringend.",
                 "Kannst du die Mail nicht einfach weiterleiten?"):
        assert not erkennen.gemeint(satz), satz


def test_ausschnitt_ist_kurz_und_fest():
    verlauf = [{"role": "user", "content": f"Satz {nr}"} for nr in range(12)] + [{"role": "assistant", "content": "x" * 900}]
    laeufe = [{"agent": "browser", "aufgabe": "Erledigt im Chrome: Anvollzelts", "status": "fertig", "schritt": None, "ergebnis": "Nicht erledigt.", "fehler": ""}] * 9
    ausschnitt = erkennen.baue_ausschnitt(verlauf, laeufe)
    assert len(ausschnitt["gespraech"]) == erkennen.VERLAUF_HOECHSTENS and ausschnitt["gespraech"][-1] == {"wer": "obtru", "text": "x" * 600}
    assert len(ausschnitt["agenten"]) == 6 and ausschnitt["agenten"][0] == {"agent": "browser", "aufgabe": "Erledigt im Chrome: Anvollzelts", "status": "fertig",
                                                                             "schritt": "", "ergebnis": "Nicht erledigt.", "fehler": ""}


async def test_nur_in_der_testphase_wird_festgehalten(personen):
    chef, verlauf = personen["nord_inhaber"], [{"role": "user", "content": "Geh auf Anvollzelts"}, {"role": "assistant", "content": "Ich erledige das im Chrome."}]
    assert erkennen.als_text(chef) == "" and await erkennen.aus_gespraech(chef, "Das war falsch, es heißt Unfold Sales", verlauf) is False
    await asyncio.to_thread(ablage.setze_testphase, "inhaber@nord.test")
    assert "Notiert" in erkennen.als_text(chef) and await erkennen.aus_gespraech(chef, "Was steht heute an?", verlauf) is False
    assert await erkennen.aus_gespraech(chef, "Das war falsch, es heißt Unfold Sales", verlauf) is True
    eintrag = (await asyncio.to_thread(ablage.alle))[0]
    assert eintrag["text"] == "Das war falsch, es heißt Unfold Sales" and eintrag["ausschnitt"]["gespraech"][0] == {"wer": "person", "text": "Geh auf Anvollzelts"}


def test_erkennt_die_saetze_aus_dem_gespraech_vom_03_12():
    """Obtru sagte „Notiert“, gespeichert wurde aber nichts: Diese Sätze waren der Erkennung fremd."""
    for satz in ("Bitte notiere das gesamte Gespräch, sodass ich diesen Fehler im Nachgang beheben kann.",
                 "Das Durchsehen der Mails hat leider nicht geklappt.", "Du machst mich wahnsinnig, du tippst doch gerade in mein Postfach."):
        assert erkennen.gemeint(satz), satz
    for satz in ("Notiere mir bitte einen Termin für morgen.", "Hat der Händler schon geantwortet?"):
        assert not erkennen.gemeint(satz), satz
