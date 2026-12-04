# Sprach-Test (Etappe 2)

Ziel: Antwort in unter einer Sekunde bei 20 festen Fragen, dann
Entscheidung für eine Bauweise.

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

## Die festen Sätze

Stand 26.11.2026: Die 30 Sätze stehen in `server/sprache/testsaetze.toml`,
passend zu Salems echter Lage statt zur erfundenen Beispielfirma. Jeder Satz
wird in der Web-App einmal eingesprochen („Testsätze einsprechen und
messen“). Der Testlauf spielt die Aufnahmen dem Gespräch vor, als würde
gerade gesprochen, mit den Einstellungen aus dem Sprach-Test.

Jeder Satz hat eine Erwartung: beantworten, nicht wissen (zugeben statt
raten), vorbereiten (Auftrag, Verweis auf Freigabe) oder nachfragen.
Automatisch gemessen werden Antwortzeit und wie gut der Satz verstanden
wurde. Ob die Antwort inhaltlich passt, beurteilt ein Mensch.

Die Aufnahmen liegen nur auf dem Server, je Konto, nur in der Test-Umgebung.

## Wie wir daraus lernen

Jeder Durchlauf wird mit Einstellungen, erkanntem Text, Antwort und Zeiten
gespeichert. Daraus verbessern wir gezielt: Anweisung an das Modell,
Reihenfolge der Schritte, Anbieter, Regler. Die Modelle selbst trainieren
wir nicht. Die Sätze werden zur Prüfsammlung, die später bei jeder Änderung
durchläuft.
