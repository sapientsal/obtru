# auftraege

Hintergrundläufe: Dinge, die regelmäßig von selbst geschehen, ohne dass
jemand die App offen hat.

- `plan.py`: welche Läufe es gibt. Ein Modul meldet seinen Lauf über
  `tuer.registriere(art, ab_stunde, ablauf)` an. Verdrahtet wird das in
  `server/app.py`, damit dieses Modul kein anderes kennen muss.
- `ablage.py`: merkt sich je Person, Art und Tag, was schon gelaufen ist.
  Ein Lauf geschieht dadurch höchstens einmal am Tag, auch nach einem
  Neustart des Servers.
- `takt.py`: der Taktgeber. Alle paar Minuten schaut er, was fällig ist.

Gelaufen wird nur für Konten, die Obtru in den letzten Tagen selbst benutzt
haben. Spätere, längere Aufträge mit mehreren Schritten (Etappe 4,
Scheibe 4) bauen auf diesem Modul auf.
