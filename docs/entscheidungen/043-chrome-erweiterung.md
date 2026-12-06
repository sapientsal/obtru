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

## Nachtrag 01.12.2026: Scheibe 3, nachsehen über mehrere Seiten

- **Die Schleife sitzt auf dem Server** (`server/erweiterung/schritte.py`):
  lesen, der Arbeitskopf wählt den nächsten Schritt, das Programm prüft und
  führt aus, wieder lesen. Höchstens sechs Schritte, eine Sekunde Pause.
- **Was erlaubt ist, entscheidet das Programm.** Die Erweiterung zählt die
  Stellen auf, die Obtru anklicken darf: Links auf https-Seiten, Reiter,
  Aufklapper, „mehr anzeigen“, Blättern. Gesperrt nach Wortliste: abmelden,
  kaufen, bestellen, bezahlen, senden, speichern, löschen, anmelden,
  registrieren, abonnieren, zustimmen, teilen, herunterladen und Ähnliches,
  dazu alles innerhalb von Formularen.
- **Der Arbeitskopf wählt nur eine Nummer** aus dieser Liste. Er kann keine
  eigene Adresse bilden; so kann eine Seite ihn nicht dazu bringen, Daten in
  eine Adresse zu schreiben. Links prüft der Server noch einmal (nur https,
  nur öffentliche Rechner) und öffnet sie im Obtru-Tab.
- **Cookie-Fenster:** Obtru darf ablehnen („Alle ablehnen“, „Nur
  notwendige“), nie zustimmen. Das ist die Wahl, die am wenigsten preisgibt.
- **Sichtbar und anhaltbar:** Schild auf der Seite mit Stopp-Knopf; der Lauf
  steht unter Agenten und lässt sich dort und im Gespräch stoppen.
- Führt ein Link auf eine andere Website, fragt Chrome dort wieder um
  Erlaubnis, bevor Obtru liest.

## Nachtrag 01.12.2026: Scheibe 4, Aufgaben erledigen, Seitenleiste

Salem will, dass Obtru auf Websites handeln kann wie vergleichbare
Browser-Assistenten: ausfüllen, absenden, lange Aufgaben, Seitenleiste.

- **Was ein Ja braucht, steht im Programm** (`regeln.py`), nicht in der
  Anweisung an die KI. Ansehen und Felder ausfüllen gehen ohne Ja: Es ist
  sichtbar und nichts ist abgeschickt. Alles, was abschickt oder verändert
  (Art „aktion“), braucht ein Ja; die Frage nennt, was ausgefüllt wurde.
  Das weicht vom ersten Wortlaut „ausfüllen immer mit Ja“ ab: Das Ja steht
  vor dem Abschicken, nicht vor jedem Feld.
- **„Hier nicht mehr fragen“ je Website und Person.** Dann laufen
  unverfängliche Schritte (suchen, filtern, weiter) allein. Heikles nach
  Wortliste (kaufen, buchen, bezahlen, senden, löschen, anmelden, speichern,
  veröffentlichen …) braucht immer ein Ja und kann eine Website nie auf
  „allein“ stellen.
- **Erst der Plan.** Vor dem ersten Schritt zeigt Obtru drei bis sechs
  Punkte und wartet auf ein Ja. Bis zu 40 Schritte; nach 20 fragt er nach.
- **Rückfrage und Übergabe.** Fehlt eine Angabe, fragt Obtru. Anmelden,
  Passwort, Bestätigungscode, Captcha und Bezahlen macht die Person selbst;
  Obtru wartet. Passwort- und Kartenfelder zählt die Erweiterung gar nicht
  erst auf.
- **Wo das Ja gegeben wird:** Seitenleiste, Fenster am Symbol, App,
  Gespräch. Nie in der Website selbst, weil eine Seite ein eingeblendetes
  Feld verdecken oder verfälschen könnte. Im Gespräch prüft das Programm die
  Worte der Person selbst; der feste Satz des Gesprächskopfs allein reicht
  nicht.
- **Kein Bildschirmfoto.** Chrome erlaubt es nur mit dem Recht für alle
  Websites oder über den Debugger. Stattdessen bekommt der Arbeitskopf den
  Aufbau der Seite als Text. Ob eine freiwillige Stufe mit breitem Recht
  dazukommt, entscheidet Salem.
- Je Person läuft eine Aufgabe. Jeder Schritt steht im Protokoll, mit dem
  Vermerk, ob ein Ja eingeholt wurde.
