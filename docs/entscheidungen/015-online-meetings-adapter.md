# 015 Online-Meetings und Anbindungen als Adapter

**Entschieden (26.11.2026, Salem):**
- **Weg für Online-Meetings.** Zuerst „Ton des Rechners“: Man ist am
  Rechner im Meeting, teilt in Chrome oder Edge den Ton des Meeting-Tabs,
  Obtru schreibt mit. Kein neues Konto, keine Zusatzkosten. Der Weg „Obtru
  tritt als Teilnehmer bei“ (über einen Dienst wie Recall.ai) wird später
  als weiterer Adapter eingehängt.
- **Wer schaltet.** Anbindungen schalten Inhaber und Führungskraft. Alle
  anderen sehen nur, was eingeschaltet ist.

**So ist es gebaut:**
- Ein Modul `server/anbindungen` hält je Firma fest, welche Adapter an
  sind. Welche Adapter es gibt, steht im Programm. Fehlt eine Wahl, gilt
  der Standard des Adapters.
- Meetings kennen „Quellen“. Jede Quelle liefert eine Mitschrift mit
  Sprechern, danach läuft für alle dieselbe Sortierung und Freigabe.
- Outlook und weitere Anbindungen (Etappe 4) hängen sich an dieselbe
  Stelle. Vorgezogen ist nur dieses Fundament, nicht die Anbindungen selbst.

**Bekannte Grenzen von „Ton des Rechners“:** nur am Rechner, nicht am
Handy; nicht in Safari oder Firefox. Läuft Teams oder Zoom als eigenes
Programm statt im Browser, hängt es vom Betriebssystem ab, ob der Ton
greifbar ist. Für die anderen Teilnehmer ist das Mithören nicht sichtbar,
man muss es ansagen.

**Nicht gebaut:** ein eigener Teilnehmer direkt für Teams und Zoom ohne
Zwischendienst. Das bräuchte eine Zulassung bei Microsoft und Zoom.
