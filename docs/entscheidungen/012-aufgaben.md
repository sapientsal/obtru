# 012 Aufgaben: wer sieht was, was gilt sofort

**Entschieden (26.11.2026, Salem):**
- **Sichtbarkeit.** Mitarbeiter sehen ihre eigenen Aufgaben und geben nur
  sich selbst welche. Inhaber und Führungskraft sehen alle Aufgaben der
  Firma und dürfen jedem welche geben.
- **Aus dem Gespräch.** Bittet jemand ausdrücklich darum („Trag ein …“,
  „Erinner mich …“), gilt die Aufgabe sofort. Was Obtru nur nebenbei
  heraushört, wird ein Vorschlag mit „Übernehmen“ und „Verwerfen“. Aufgaben
  für andere Personen sind aus dem Gespräch immer erst ein Vorschlag.
- **Oberfläche.** Die untere Leiste (Heute, Aufgaben, Kern, Gedächtnis,
  Mehr) kommt mit dieser Scheibe. „Heute“ ist vorerst schlicht: Begrüßung,
  fällige Aufgaben, was auf ein Ja wartet. Die Zeile „Obtru arbeitet gerade“
  folgt mit den Meetings.

**Dazu festgelegt beim Bauen:**
- Aufgaben sind ein eigenes Modul `server/aufgaben`, getrennt vom Gedächtnis.
- Ein Vorschlag gehört der Person, in deren Gespräch er entstand. Nur sie
  sieht ihn und entscheidet.
- Zusagen („Ich melde mich nächste Woche“) sind eine Art von Aufgabe. Dass
  Obtru von sich aus nachfasst, kommt später.
- Abhaken darf, wer die Aufgabe erledigen soll, und die Leitung. Ändern und
  löschen darf, wer sie angelegt hat, und die Leitung.
