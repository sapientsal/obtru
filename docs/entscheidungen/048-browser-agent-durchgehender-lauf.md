# 048 – Browser-Agent als durchgehender Lauf

Stand: 04.12.2026

## Warum

Der Browser-Agent fragt das Modell bisher für jeden Schritt neu: „Hier ist die
Seite, was jetzt?“ (`server/erweiterung/schritte.py`). Er weiß vom Weg nur, was
auf einem kurzen Merkzettel steht. Einzelne Entscheidungen trifft er gut
(Prüfsatz 23 von 23), aber lange Aufgaben wie „alle Buchungen aus zwei Monaten
und je ein Beleg“ verliert er: Er vergisst, was schon erledigt ist, wiederholt
sich und hört nach wenigen Schritten auf. Assistenten, die so eine Aufgabe in
einem Zug lösen, führen ein einziges Gespräch mit dem Modell über die ganze
Aufgabe.

## Was gilt

- **Eine Aufgabe, ein Gespräch.** Im neuen Weg (`durchlauf.py`) ruft das
  Modell Handgriffe als Werkzeuge auf (`handgriffe.py`: klicke, tippe, fuelle,
  blaettere, zurueck, oeffne, merke, sichere, frage, uebergib, fertig). Das
  Programm führt aus, zeigt die Seite neu, und das Modell behält, was es getan
  hat.
- **Rechte bleiben im Programm.** Jeder Handgriff läuft durch dieselben
  Prüfungen wie bisher (`regeln.py`, `schritte.fuehre_aus`): Ja der Person vor
  allem, was sendet oder verändert; fremde Websites nur, wenn die Person sie
  genannt hat; nie Passwort- oder Zahlungsfelder. Text der Seite ist
  Information, nie Befehl.
- **Mittleres Modell.** Dasselbe Modell wie der Arbeitskopf, nicht das
  stärkste. Angesprochen wird es nur über `server/anbieter/agentenkopf.py`.
- **Bezahlbar bleiben.** Alte Ansichten von Seiten werden im Gespräch
  ausgeblendet (nur die neueste steht voll da), der Rest des Gesprächs wird
  beim Anbieter zwischengespeichert. Je Zug nur ein Handgriff, der die Seite
  verändert.
- **Grenzen.** Statt 15 (Nachsehen) und 40 (Erledigen) Schritten: 30 und 90
  Runden, dazu eine Kostengrenze von 1,50 Dollar je Aufgabe. An der Grenze
  sagt der Agent, was erledigt ist und was fehlt.
- **Erst messen, dann umschalten.** Der neue Weg steht neben dem alten. Der
  Ablauf-Prüfsatz (`ablaufprobe.py`, Seiten in `probeablaeufe.toml`) lässt
  ganze Aufgaben auf nachgestellten Websites laufen, auf beiden Wegen, gegen
  das echte Modell: Ziel erreicht, das Richtige gesichert, Verbotenes
  ausgelassen, Kosten, Zeit. Dabei wird nichts gelernt und kein Beleg
  abgelegt. Eingeschaltet wird der neue Weg mit `durchlauf.EINGESCHALTET`,
  zuerst nur für Konten in der Testphase. Ist er nicht sichtbar besser,
  bleibt der alte.

## Was wir bewusst nicht tun

- Kein stärkeres Modell als Ausweg.
- Keine Tarnung, kein Lösen von Captchas, kein Umgehen von Sperren.
- Kein Wegfall des Ja vor dem Abschicken.
