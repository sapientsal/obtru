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
