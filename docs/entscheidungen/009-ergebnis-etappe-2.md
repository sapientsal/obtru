# 009 Ergebnis von Etappe 2 (Sprach-Test)

Stand 26.11.2026.

## Was gebaut wurde

Die Kette aus Zuhören (Deepgram Flux), Denken (Claude Haiku 5.5 ohne
Nachdenk-Modus) und Sprechen (ElevenLabs Flash, laufend). Dazu: Unterbrechen,
frühes Vorbereiten der Antwort, Zeitmessung je Schritt, Kostenrechnung je
Antwort, 30 feste Testsätze mit eingesprochenen Aufnahmen, automatisches
Durchprobieren der Regler und ein Schiedsrichter (Claude Opus 5.5), der die
Antworten beurteilt.

## Was gemessen wurde

30 Sätze, eingesprochen von Salem, deutsche Stimme, übliche Regler
(Satzende 0,7, früh ab 0,4):

| Messwert | Ergebnis |
|---|---|
| Mittlere Antwortzeit | 1,16 s |
| Unter 1 Sekunde | 7 von 30 |
| Langsamste | 1,95 s |
| Richtig verstanden | 97 % |
| Richtig reagiert (Schiedsrichter) | 27 von 30 |
| Kurz genug (Schiedsrichter) | 29 von 30 |

Mit schärferen Reglern (Satzende 0,5, früh ab 0,3) lag die Mitte bei 1,04 s
und 9 von 30 unter einer Sekunde, ohne abgeschnittene Sätze. Die
Unterschiede zwischen den Stellungen liegen teils im Zufall eines Laufs.

Die Zeit verteilt sich auf: Satzende erkennen 0,34 bis 0,52 s, Denken 0,39
bis 0,50 s, Stimme 0,26 s.

## Entschieden

- Das Ziel „unter einer Sekunde bei 18 von 20“ ist nicht erreicht. Salem
  empfindet die Pause von gut einer Sekunde im Gespräch als in Ordnung.
  Etappe 2 gilt damit als abgeschlossen. Der Bauplan sieht vor, dass die
  anderen Etappen weiterlaufen und an der Sprache nebenher gearbeitet wird.
- Claude bleibt Gesprächskopf. OpenAI war auf diesem Server durchgehend
  langsamer.
- Die zweite Bauweise (Sprachmodell, das direkt hört und spricht) wird
  vorerst nicht gebaut, siehe 008.

## Offen

- Ein schnellerer Gesprächskopf (Groq, etwa 0,3 s Ersparnis) ist der einzige
  große Hebel. Als Messung nachzuholen, bevor fremde Kunden kommen.
- Bekannte inhaltliche Schwächen: Hörfehler am Satzanfang („Trag ein“),
  gelegentlich eine unbelegte Behauptung („das CRM läuft“). Das ist eine
  Grenze des schnellen Modells; schwere Fragen gehören später zum großen
  Modell im Hintergrund.
- Kosten: Die Stimme macht über 90 % der Sprachkosten aus. Kurze Antworten
  sind deshalb auch eine Kostenfrage. Die Preise sind noch nicht mit den
  Abrechnungen der Anbieter abgeglichen.
- Gedehnte Wörter bei der laufenden Stimme: Gegentest von Salem steht aus.
