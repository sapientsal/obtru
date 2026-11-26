# 014 Mithören: live mitlesen, Stimmen erst danach genau

**Gemessen (26.11.2026):** Ein deutsches Gespräch mit drei künstlichen
Stimmen, 42 Sekunden, dem Mitschreiber (Deepgram Nova-3) vorgespielt.
- Text: 98 von 100 Wörtern richtig, live wie am Stück.
- Stimmen live: nur zwei von drei getrennt, 71 % der Wörter bei der
  richtigen Stimme.
- Stimmen am Stück nach dem Ende: alle drei getrennt, 98 %.
Künstliche Stimmen ohne Raumhall sind der einfache Fall. Am Tisch mit einem
Handy wird es schwerer. Das zeigt erst ein echter Test.

**Entschieden (Salem):** Während des Meetings läuft die Mitschrift live mit,
ohne Namen. Nach dem Beenden wird die Aufnahme einmal am Stück ausgewertet,
erst dann werden Stimmen zugeordnet.

**Was das für den Ton heißt (ergänzt Entscheidung 013):** Der Ton liegt
dafür vorübergehend als Datei auf dem Server. Er wird direkt nach der
Auswertung gelöscht, auch wenn sie scheitert. Dauerhaft gespeichert wird er
weiterhin nie.

**Dazu festgelegt beim Bauen:**
- Stimmen heißen „Stimme 1, 2, 3“. Nach dem Meeting gibt man ihnen einen
  Namen oder ordnet sie einer Person der Firma zu.
- Scheitert die Auswertung am Stück, bleibt die Live-Mitschrift.
- Die Live-Mitschrift wird während des Meetings zwischengespeichert. Reißt
  die Verbindung ab, lässt sich das Meeting damit trotzdem sortieren.
- Kosten: live plus Auswertung am Stück, zusammen grob 1,1 Dollar je Stunde
  laut Preisliste. Die Preise sind ungeprüft.
