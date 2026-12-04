"""Ein kurzer Anruf und ein Urteil dazu, für die Tests der Anrufe."""

from server.anrufe import auswerten

MITSCHRIFT = [
    {"wer": "Stimme 1", "text": "Guten Tag Herr Brandt, Salem Rmeihi von Nordlicht. Haben Sie kurz Zeit? Was beschäftigt Sie im Vertrieb gerade am meisten?"},
    {"wer": "Stimme 2", "text": "Unsere Berichte fehlen ständig. Aber das ist mir zu teuer, ehrlich gesagt. Was kostet das bei acht Leuten?"},
    {"wer": "Stimme 1", "text": "Verstehe. Was kostet es Sie heute, wenn die Hälfte der Berichte fehlt?"},
    {"wer": "Stimme 2", "text": "Bestimmt fünf Stunden die Woche. Schicken Sie mir ein Angebot bis Freitag."},
    {"wer": "Stimme 1", "text": "Mache ich. Ich rufe Sie am Montag um 15 Uhr dazu an, passt das?"},
    {"wer": "Stimme 2", "text": "Ja, Montag um 15 Uhr passt gut. Bis dann und vielen Dank für den Anruf, Herr Rmeihi."},
]

URTEIL = auswerten.Auswertung(
    verkaeufer="Stimme 1", kunde="Herr Brandt", zusammenfassung="Herr Brandt fehlen Berichte. Er findet den Preis hoch und will ein Angebot.",
    ergebnis="angebot", ergebnis_text="Angebot bis Freitag, Rückruf am Montag um 15 Uhr.",
    kundenart={"typ": "preisfokus", "rolle": "entscheider", "interesse": "mittel", "begruendung": "Er fragt zuerst nach dem Preis.", "umgang": "Rechne ihm den Nutzen in Stunden vor."},
    stimmung={"anfang": "reserviert", "ende": "offen", "text": "Die Frage nach den Kosten der fehlenden Berichte hat ihn geöffnet."},
    bedarf=["Vollständige Berichte", "  "],
    phasen=[{"phase": "einstieg", "note": 4, "begruendung": "Klarer Einstieg."}, {"phase": "bedarf", "note": 9, "begruendung": "Gute Gegenfrage."},
            {"phase": "abschluss", "note": 5, "begruendung": "Fester Termin."}],
    einwaende=[{"einwand": "Preis", "zitat": "„Das ist mir zu teuer, ehrlich gesagt.“", "reaktion": "Gegenfrage nach den heutigen Kosten.", "bewertung": "gut", "besser": ""}],
    kaufsignale=[{"zitat": "Schicken Sie mir ein Angebot bis Freitag", "bedeutung": "Er will es schriftlich.", "genutzt": True},
                 {"zitat": "Das hat er nie gesagt", "bedeutung": "Erfunden.", "genutzt": False}],
    staerken=[{"punkt": "Den Preis-Einwand in eine Rechnung gedreht.", "zitat": "Was kostet es Sie heute, wenn die Hälfte der Berichte fehlt?"}],
    verbesserungen=[{"punkt": "Kein Nutzen genannt.", "zitat": "Ein Satz, der nicht fiel", "besser": "„Bei fünf Stunden die Woche rechnet sich das im ersten Monat.“"}],
    naechstes_mal="Nenn nach der Gegenfrage die Rechnung selbst.", vorbereitung=["Angebot für acht Leute", ""], gesamt=12)
