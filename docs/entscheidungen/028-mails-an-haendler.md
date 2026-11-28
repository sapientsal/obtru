# 028 Mails an Händler: Entwurf, Freigabe, Senden

**Stand:** 28.11.2026 · Etappe Händler-Angebote, Schritt 3

## Entscheidung

- **Eine Mail je Händler**, mit allen passenden Listen der letzten 7 Tage im
  Anhang (Originaldateien). Kommt eine weitere passende Liste, bevor gesendet
  wurde, schreibt Obtru den Entwurf neu, statt eine zweite Mail anzulegen.
- **Von selbst geschrieben:** wenn eine Liste aus Gmail kommt oder hochgeladen
  wird und nachdem die Händler gelesen wurden; dazu auf Knopfdruck. Händler
  ohne E-Mail-Adresse bekommen keinen Entwurf.
- **Fakten vom Programm, Worte von der KI:** Welche Modelle, wie viele Stück,
  Baujahr, Kilometer und Preis ab stellt das Programm aus der Liste zusammen.
  Der Arbeitskopf formuliert daraus die Mail und darf nichts dazuerfinden.
  Geht das nicht (Fehler, Grenze der KI-Aufrufe erreicht), nimmt Obtru eine
  feste Vorlage mit denselben Fakten. Den Abmelde-Satz hängt immer das
  Programm an.
- **Freigabe im Programm:** Gesendet wird nur, was den Stand „freigegeben“
  hat. Den setzt allein ein Mensch, mit seiner Kennung und der Zeit
  (`freigegeben_von`, `freigegeben_am`). „Alle freigeben“ fragt einmal nach.
  Einzelne Mails lassen sich vorher ändern oder verwerfen; Verworfenes kommt
  nicht wieder.
- **Kein Senden mit Test-Zugang:** Demo-Konten (ohne eigenes Passwort) dürfen
  nicht an echte Händler senden. Erst ein eigenes Konto über eine Einladung.
- **Nie doppelt:** Eine Mail wird beim Senden zuerst als „wird gesendet“
  markiert, dann gesendet. Bricht der Server dazwischen ab, bleibt sie so
  stehen und geht nicht noch einmal raus. Gesendete Zuordnungen werden nie neu
  geschrieben.
- **Senden:** aus dem verbundenen Gmail, nacheinander mit 2 Sekunden Pause, mit
  der BCC-Adresse des CRM. Ins Protokoll kommt, dass gesendet wurde und wie
  viele Anhänge, nicht der Text.

## Warum nicht das allgemeine Freigaben-Modul

Das allgemeine Modul gibt je Aufgabe ein Ja und führt sie sofort aus. Hier geht
es um einen Stapel von 50 bis 100 Mails mit großen Anhängen, die nacheinander
im Hintergrund gehen. Die Freigabe ist trotzdem im Programm und je Mail
nachvollziehbar.

## Offen

- Antworten mit „Abmelden“ erkennt Obtru noch nicht von selbst. Bis dahin
  trägt Omar den Händler in HubSpot aus der Ansicht aus.

## Nachtrag (0.38.0): persönlicher, ohne Abmelde-Satz

- Kein Abmelde-Satz mehr unter den Mails (Salem: gehört nicht hinein).
- Anrede mit Namen: Beim Händler-Lesen erkennt Obtru den Ansprechpartner aus
  der E-Mail-Adresse (jan.lehner@… → Jan Lehner) und prüft ihn am Namen auf
  der Seite des Deals, damit Umlaute stimmen (michael.koehler@… → Michael
  Köhler). Bei allgemeinen Adressen (verkauf@, info@ …) bleibt es bei „Guten
  Tag,“. Herr oder Frau rät Obtru nicht: „Hallo Jan Lehner,“.
- Eigene Unterschrift je Person (statt des Kontonamens).
- „Alle neu schreiben“ schreibt jeden Entwurf neu, außer den von Hand
  geänderten (`bearbeitet`).
