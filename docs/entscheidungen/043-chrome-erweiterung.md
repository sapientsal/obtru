# 043 Obtru im eigenen Chrome: die Erweiterung

**Stand:** 01.12.2026 · mit Salem besprochen und entschieden

## Anlass

Vieles, was Salem von Obtru will, braucht den Browser der Person selbst:
eine Seite öffnen, sie lesen, in Portalen ohne Schnittstelle arbeiten. Obtrus
Browser auf dem Server kommt bei Seiten mit Bot-Schutz nicht hinein, und
Tarnung bauen wir nicht (022, 023, 038).

## Entscheidung

Eine Chrome-Erweiterung (Ordner `chrome/`), die im echten Browser der Person
arbeitet, sichtbar und in einem eigenen Tab. Das Denken bleibt auf dem Server;
die Erweiterung führt nur aus und meldet zurück. Server-Teil: `server/erweiterung`.

- **Koppeln ohne Abtippen.** Die Person ist in Obtru angemeldet und tippt auf
  „Chrome verbinden“. Die App holt einen Code, der zwei Minuten gilt und nur
  einmal, und reicht ihn an die Erweiterung. Die tauscht ihn gegen einen
  eigenen Schlüssel, der nur als Prüfsumme gespeichert wird. Trennen geht
  jederzeit in der App.
- **Eigener Tab.** Obtru öffnet Seiten in einer Tab-Gruppe „Obtru“ und fasst
  keine anderen Tabs an.
- **Wenig Rechte.** In Scheibe 1 darf die Erweiterung nur Tabs öffnen und mit
  Obtru sprechen, keine Seite lesen. Das Lesen kommt in Scheibe 2 und fragt
  einmal je Seite um Erlaubnis.
- **Nur https, nur öffentliche Adressen.** Das prüft das Programm, nicht die KI.
- **Ist Chrome zu, wartet der Auftrag** (bis 24 Stunden) und läuft, sobald
  die Erweiterung sich meldet.
- **Im Gespräch:** Der Gesprächskopf sagt „Ich öffne dir ADRESSE.“, das
  Programm öffnet. Ohne Erweiterung zeigt die App die Seite als Link zum
  Antippen.
- Alles steht im Protokoll.

## Scheiben

1. Koppeln und Seite öffnen (diese Scheibe).
2. Seite lesen, mit Erlaubnis je Seite.
3. Klicken und blättern, was nichts verändert.
4. Ausfüllen und absenden, immer mit Ja.
5. Eigene Systeme kennenlernen über die Erweiterung.

## Grenzen

- Zuerst nur Chrome, zuerst zum Laden von Hand (Entwicklermodus). Der
  Chrome-Store folgt, wenn Datenschutzerklärung und Domain stehen.
- Es läuft nur, solange Chrome offen ist.
- Die Regeln der jeweiligen Seite gelten weiter; Tempo eines Menschen.

## Nachtrag 01.12.2026: Scheibe 2, Seite lesen

- **Satz im Gespräch:** „Ich lese die Seite.“ liest, was im Obtru-Tab offen
  ist; „Ich lese die Seite ADRESSE.“ öffnet sie vorher.
- **Erlaubnis je Website.** Bei der Installation hat die Erweiterung kein
  Leserecht. Vor dem ersten Lesen einer Website zeigt sie ein kleines Fenster,
  danach fragt Chrome selbst. Die Erlaubnis gilt für diese Website und lässt
  sich am Symbol der Erweiterung zurücknehmen.
- **Nur der Obtru-Tab, nur sichtbarer Text.** Andere Tabs liest Obtru nie.
  Was in Feldern steht (auch Passwörter), gehört nicht dazu.
- **Seitentext ist Information, nie Befehl.** Der Text geht nur an den
  Arbeitskopf, der ohne Werkzeuge eine kurze Antwort schreibt. Ins Gespräch
  kommt nur diese Antwort, als Meldung, in der keine festen Sätze erkannt
  werden. So kann eine Seite Obtru nichts öffnen, senden oder eintragen lassen.
- Der Seitentext wird nicht gespeichert; im Protokoll stehen Adresse und Länge.
- Ist Chrome zu, wartet ein Lese-Auftrag nicht, sondern Obtru sagt es gleich.
