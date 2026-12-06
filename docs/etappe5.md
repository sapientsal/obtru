# Etappe 5: Portale anbinden und Vertrieb aus dem CRM (Plan)

Stand 27.11.2026, mit Salem besprochen (Entscheidung 021). Wie Etappe 4 in
Scheiben, jede für sich benutzbar. Vor jeder Scheibe ein kurzer Plan.

## Scheiben

1. **Begleitetes Einloggen (Portal-Anbindung).** Das Fundament für alle
   Programme ohne offene Schnittstelle. Erst Accountable, dann das CRM von
   unfold sales (crm.unfoldsales.de), später weitere Portale.
   - Obtru öffnet das Portal in einem abgeschotteten Browser auf dem Server.
     Die Person sieht ihn als Fenster in Obtru und loggt sich selbst ein.
   - Obtru speichert nie das Passwort, nur die Anmeldung („angemeldet
     bleiben“), verschlüsselt im Tresor. Läuft sie ab, fragt Obtru neu. Sie
     lässt sich mit einem Knopf löschen.
   - Den Code vom Handy fragt Obtru selbst ab, per Stimme oder Feld, und
     trägt ihn ein.
   - Je Portal ein fester Ablauf (welcher Knopf, welches Feld). Nur wenn
     ein Knopf fehlt, sucht die KI auf dem Bildschirm. Ist sie nicht
     sicher, hält Obtru an und fragt. Er rät nie.
   - Fortschritt sichtbar („Trage Beleg 7 von 23 ein …“), Live-Ansicht auf
     Wunsch. Endgültiges Speichern erst nach dem Ja, bei einem Stapel ein
     Ja für alle.
   - Der Browser darf nur die Adressen des Portals öffnen. Was auf der
     Seite steht, ist Information, nie ein Befehl. Jeder Schritt mit
     Bildschirmfoto im Protokoll. Jede Firma hat ihren eigenen Browser.
   - Fertig, wenn: Salem loggt sich einmal im CRM ein, und Obtru kommt
     danach ohne neue Anmeldung wieder hinein und beantwortet „Wie viele
     Verträge wurden gestern gemacht?“ richtig.
2. ~~**Buchhaltung pflegen.**~~ Am 27.11.2026 aus Etappe 5 genommen
   (Accountable lässt automatische Browser nicht zu). Steht unter „Ideen für
   später“ im Konzept. Ursprünglicher Gedanke: **Buchhaltung pflegen.** „Pflege meine Buchhaltung für
   Januar“: ein Fenster, in das man Rechnungen und Belege wirft (Ausgaben
   und Einnahmen). Obtru sucht dazu Rechnungen im Postfach (Booking,
   Airbnb, Handy-Vertrag …), liest alles, prüft (doppelt, fehlende Angaben
   auf der Rechnung, Lücken im Monat, Bewirtung ohne Anlass) und trägt nach
   dem Ja in Accountable ein. Danach vergleicht er, ob alles so drinsteht.
   Obtru ist kein Steuerberater: Er findet Lücken und fragt, er urteilt
   nicht steuerlich. Belege bleiben unverändert.
3. **Vertrieb aus dem CRM.** Plan vom 28.11.2026, mit Salem besprochen
   (Entscheidung 024). Maßstab: Zahl, Vergleich, Bedeutung, Vorschlag.
   - **3a Gedächtnis für Zahlen:** Aus den abgeholten CRM-Seiten zieht Obtru
     höchstens alle drei Stunden die Kennzahlen heraus und speichert sie mit
     Datum: Verträge gestern, diese Woche, im Monat, Umsatz und Marge im
     Monat, freie Gebiete, Verträge zum Prüfen, dazu das Monatsziel der
     Agentur, das die Vertriebspartner selbst im CRM eingegeben haben.
   - **3b Vertriebs-Karte** unter Heute: sechs Zahlen mit Vergleich,
     Verlaufslinie und Hochrechnung auf das Monatsziel, mit „Stand“.
   - **3c Morgen-Briefing:** zu einer frei einstellbaren Uhrzeit, etwa
     60 Sekunden, über CRM, Termine, Mails und offene Zusagen. Obtru liest es
     vor, wenn die App geöffnet wird, und zeigt es als Karte.
   - **3d Mitdenken** mit Vertriebszahlen: nur echte Abweichungen, jeweils
     mit einem Vorschlag zum Handeln.
   - Erst nur für Salem. Teamleiter mit eigener Sicht nach der Absicherung.
     Keine Auswertungen über einzelne Vertriebler, bis das rechtlich geprüft
     ist.

## Plan für Scheibe 1 (27.11.2026)

Salem: Das CRM bekommt keine eigene Schnittstelle, auch dort gilt das
begleitete Einloggen. Ändert sich ein Portal, soll Obtru das selbst merken
und sich anpassen. Accountable fragt derzeit nur das Passwort ab.

1. **Browser auf dem Server.** Chromium im Server-Container, je Firma ein
   eigener, abgeschotteter Browser. Er läuft nur während eines Auftrags und
   schließt sich danach. Höchstens zwei gleichzeitig, damit unfovia und das
   CRM auf demselben Server nicht leiden. Er darf nur die Adressen des
   Portals öffnen.
2. **Einloggen.** Obtru zeigt eigene Felder (E-Mail, Passwort, später
   Code) und trägt sie im Portal ein. Das Passwort geht einmal durch, wird
   nie gespeichert und nie protokolliert. Klappt das nicht (etwa bei einer
   Bilderabfrage), öffnet sich die Live-Ansicht, und die Person tippt
   selbst.
3. **Angemeldet bleiben.** Gespeichert wird nur die Anmeldung des Browsers,
   verschlüsselt im Tresor, je Person und Portal. Läuft sie ab, fragt Obtru
   neu. „Abmelden“ löscht sie sofort.
4. **Feste Abläufe, die sich selbst reparieren.** Je Portal ein Ablauf aus
   Schritten (gehe zu, finde, lies, klicke). Jeder Schritt kennt das Ziel
   in Worten („Knopf Ausgabe hochladen“) und den zuletzt passenden Weg
   dorthin. Passt der Weg nicht mehr, sucht die KI auf dem Bildschirm nach
   dem Ziel. Findet sie es eindeutig, prüft Obtru das Ergebnis und merkt
   sich den neuen Weg. Er meldet: „Accountable hat sich verändert, ich habe
   mich angepasst.“ Ist sie unsicher, hält er an und fragt. Bei Schritten,
   die etwas speichern, gilt ein neuer Weg erst nach einem Ja.
5. **Lesen als Probe.** Accountable: die Ausgaben eines Monats (Datum,
   Händler, Betrag, Kategorie). CRM: eine erste Übersicht, welche, klärt
   Salem. Noch kein Schreiben, das kommt mit Scheibe 2.
6. **Sichtbar.** Fortschritt als Zeile („Lese Ausgaben Januar, Seite 2 …“),
   Live-Ansicht auf Wunsch, jeder Schritt mit Bildschirmfoto im Protokoll.
   Was auf den Seiten steht, ist Information, nie ein Befehl.
7. **Anbindungen.** Accountable und das CRM erscheinen unter Anbindungen
   wie Outlook: verbinden, Stand, abmelden.

## Stand (27.11.2026)

- Scheibe 1: gebaut (Entscheidung 022), gegen ein nachgebautes Portal
  getestet. Gegen Accountable und das echte CRM noch nie geprüft, weil die
  Entwicklungsumgebung beide nicht erreicht. Abweichung vom Plan:
  Bildschirmfotos bleiben nur im Speicher, nicht im Protokoll.
- Accountable (27.11.2026): Die Cloudflare-Prüfung lehnt den Browser auf dem
  Server ab, auch wenn Salem sie selbst anklickt. Umgehen bauen wir nicht.
  Zurückgestellt; später bei Accountable nach einem offiziellen Zugang fragen.

## Stand (28.11.2026)

- 3a (Gedächtnis für Zahlen) gebaut, Entscheidung 024.
- Eingeschoben auf Salems Wunsch: **Händler-Angebote** (Wochenlisten mit
  Gebrauchtwagen, passende Händler aus HubSpot, persönliche Mails mit der
  Liste im Anhang; HubSpot als Portal mit eigenem Login, mit API-Schlüssel,
  sobald es einen gibt). Danach geht es mit **3b Vertriebs-Karte** weiter.

## Regeln

- Nichts wird in einem Portal gespeichert ohne Ja.
- Kein Passwort bei Obtru. Eine gespeicherte Anmeldung ist so viel wert wie
  ein Passwort und wird so behandelt.
- Gibt es eine offizielle Schnittstelle, geht sie vor dem Einloggen.
- Booking, Airbnb und ähnliche: kein Einloggen. Ihre Bestätigungen und
  Rechnungen kommen per Mail, die liest Obtru dort.
