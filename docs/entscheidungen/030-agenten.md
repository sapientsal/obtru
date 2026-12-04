# 030 Agenten: sichtbar machen, was Obtru wirklich tut

**Stand:** 28.11.2026 · Etappe 5b, erste Scheibe

## Entscheidung

- Drei Agenten: **Post-Agent** (Listen aus Gmail, Mails senden, später
  Antworten), **Browser-Agent** (HubSpot und andere Portale: Händler lesen,
  Fragen, Kennenlernen, stündliches Lesen), **Schreib-Agent** (Entwürfe
  schreiben und ändern).
- Jede dieser Arbeiten ist ein **Lauf** in `agent_laeufe`: Aufgabe, jetziger
  Schritt, Fortschritt (aus „25 von 101“ wird der Balken), Ergebnis oder
  Fehler, Beginn und Ende. Die Module melden das an ihren echten
  Arbeitsschritten über `agenten.lauf(…)`. Der Agenten-Tab zeigt also, was
  das Programm tut, nicht was die KI darüber erzählt.
- Das Festhalten darf die Arbeit nie stören: Klappt es nicht, arbeitet das
  Modul trotzdem weiter.
- Routine ohne Wirkung (stündlich nachgeschaut, nichts Neues; stündliches
  Lesen der Portale ohne Fehler) bleibt nicht stehen. Fehler bleiben immer.
- Läufe, die eine Stunde nichts melden, gelten als unterbrochen (etwa durch
  einen Neustart). Nach 30 Tagen räumt Obtru Läufe weg.
- Der Tab steht in der Leiste: Heute · Aufgaben · Kern · Agenten · Mehr. Das
  Gedächtnis ist dafür unter „Mehr“ gewandert.

## Nebenbei

`server/portale/ablauf.py` war über 300 Zeilen: Die Liste der Portale steht
jetzt in `verzeichnis.py`, das Kennenlernen in `kennenlernen.py`.

## Nachtrag (0.44.0): Pläne aus dem Gespräch

- Sagt die Person mehrere Dinge auf einmal oder etwas für später, antwortet der
  Gesprächskopf mit „Ich lege einen Plan an.“ Der Arbeitskopf zerlegt das
  Gesagte in Schritte, aber nur in solche, die die Module beim Start angemeldet
  haben: Listen holen, Händler lesen, Mails neu schreiben, eine Mail anpassen,
  einen Händler weglassen, zum Senden hinlegen (Angebote), erinnern
  (Aufgaben), nachschauen (Portale). Unbekannte Schritte fallen weg, was nicht
  geht, sagt Obtru.
- Ausgeführt wird jeder Schritt vom Programm, nacheinander. Scheitert einer,
  geht es mit dem nächsten weiter. Obtru liest den Plan vor dem Start vor und
  sagt am Ende, was herauskam.
- Senden ist kein Schritt. Ein Plan kann Mails nur zum Senden hinlegen; im
  Gespräch erscheint dann „Ja, senden“.
- Der Plan steht in `agent_plaene` und im Agenten-Tab mit jedem Schritt (○ offen,
  ● läuft, ✓ fertig, ✗ Fehler). Auf „Heute“ zeigt die Lagezeile den laufenden
  Schritt.
