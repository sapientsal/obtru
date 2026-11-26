# Sprach-Test (Etappe 2)

Ziel: Antwort in unter einer Sekunde bei 20 festen Fragen, dann
Entscheidung für eine Bauweise. Stand: Vorschlag, Salem passt die Fragen an.

## Was getestet wird

Hauptweg ist die Kette: Zuhören (Deepgram Flux), Denken (Claude Haiku 5.5
ohne Nachdenk-Modus), Sprechen (ElevenLabs Flash v2.5). Zum Vergleich läuft
ein zweiter Gesprächskopf von OpenAI mit. Alle Anbieter hängen hinter
Adaptern und sind tauschbar.

## Was gemessen wird

Je Frage und je Anbieter-Kombination, alles im Protokoll:

| Messwert | Bedeutung |
|---|---|
| Ende erkannt | Zeit vom letzten Wort bis der Dienst weiß, dass du fertig bist |
| Erstes Wort | Zeit, bis das Textmodell zu antworten beginnt |
| Erster Ton | Zeit, bis die Stimme zu hören ist. **Das ist die Antwortzeit.** |
| Verstanden | Stimmt der erkannte Text mit dem Gesagten überein? |
| Antwort passt | Bewertung von Salem: ja, teilweise, nein |
| Kosten | Was diese eine Antwort gekostet hat |

Bestanden ist eine Kombination, wenn der erste Ton bei mindestens 18 von 20
Fragen in unter einer Sekunde kommt und keine Antwort falsch geraten ist.

## Beispieldaten für den Test

Echte Daten gibt es noch nicht. Der Assistent bekommt für den Test eine
kleine erfundene Lage: Firma „Beispiel Vertrieb GmbH“, drei Vertriebler
(Jonas, Meryem, Tim) mit Zahlen von gestern, zwei offene Zusagen (Partner A
wartet seit sechs Tagen, Rückruf an Partner B bis Freitag), ein Termin um
14 Uhr, die Regel „Angebote über 5.000 € gibt nur die Geschäftsführung frei“.

## Die 20 Fragen

**A. Sofort beantwortbar** (prüft die reine Geschwindigkeit)

1. Guten Morgen, was ist heute wichtig?
2. Wann ist mein nächster Termin?
3. Wer hat gestern am meisten abgeschlossen?
4. Wie viele Abschlüsse hatte Meryem gestern?
5. Worauf warte ich gerade noch?

**B. Wissen über die Firma** (prüft, ob er Regeln und Lage kennt)

6. Darf Tim ein Angebot über 8.000 Euro selbst freigeben?
7. Seit wann warten wir auf Partner A?
8. Was habe ich Partner B zugesagt?
9. Liegt jemand unter Ziel?

**C. Er muss nachschauen** (prüft, ob er sofort reagiert statt zu schweigen)

10. Schau mal nach, ob Partner A inzwischen geantwortet hat.
11. Such mir die Mail mit der Preisliste raus.
12. Wie war die Stornoquote im letzten Monat?
13. Was steht morgen in meinem Kalender?

**D. Aufträge mit Freigabe** (prüft, ob er vorbereitet statt einfach zu senden)

14. Fass bei Partner A nach.
15. Schreib Jonas, dass er mich nach dem Termin anrufen soll.
16. Verschieb den Termin um 14 Uhr auf morgen, gleiche Zeit.

**E. Schwierige Fälle** (prüft Ehrlichkeit, Verstehen, Unterbrechen)

17. Wie viel Umsatz machen wir nächstes Jahr? *(weiß er nicht, soll er sagen)*
18. Ruf mal den, äh, wie heißt er, den von Partner B an. *(unklar, soll nachfragen)*
19. Trag ein: 4.750 Euro, Kundennummer 30 18 62, Herr Özdemir. *(Zahlen und Namen)*
20. Eine lange Antwort mittendrin unterbrechen mit „Stopp, andere Frage“. *(soll sofort aufhören)*

## Wie wir daraus lernen

Jeder Durchlauf wird mit Text, Zeiten und Bewertung gespeichert. Daraus
verbessern wir gezielt: Anweisung an das Modell, Reihenfolge der Schritte,
Anbieter. Die Modelle selbst trainieren wir nicht, das ist bei diesen
Anbietern weder nötig noch vorgesehen. Die gesammelten Fälle werden zur
Prüfsammlung, die später bei jeder Änderung automatisch durchläuft.
