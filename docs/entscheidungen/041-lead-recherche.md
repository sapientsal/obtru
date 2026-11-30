# 041 Lead-Recherche und Anrufliste

**Stand:** 30.11.2026 · mit Salem entschieden · vor Baustein 5 des Gedächtnisses (Entscheidung 037)

Salem hat entschieden, die Lead-Recherche vor Baustein 5 einzuschieben, obwohl
Entscheidung 031 „keine große Lead-Plattform“ vorsah. Diese Notiz hält die
Recherche, die Absprachen und Salems Antworten fest. Gebaut wird in den
Schritten unter „Reihenfolge“. Der Code liegt in `server/leads`.

## Ziel (Salem)

- Ein Angebot für **alle Kunden**, branchenübergreifend: Der Kunde sagt, was er
  sucht („Welche Netzbetreiber suchen gerade Vertriebspartner?“, „Wo verkaufen
  sich Solaranlagen gerade gut?“), Obtru liefert **Orte** und **Firmen** mit
  „Warum jetzt“, Quelle und Datum.
- Je Firma eine **Lead-Karte**: Firma, Warum jetzt, zuständige Person (Name,
  Rolle, Abteilung), E-Mail, Telefon, Gesprächseinstieg. So genau und aktuell
  wie möglich.
- Eine **schön geordnete Anrufliste** in Obtru, Anrufen direkt aus Obtru.
- Test auf **Testfirma Nord** als „unfold sales“ (Glasfaser-Vertrieb), nur
  Deutschland. Beispiel: Netzbetreiber, die neue Agenturen/Vertriebspartner
  suchen, und Orte mit laufender Vorvermarktung.
- Nicht gewünscht: nur Impressum-Daten als Ergebnis; Tabellen-Import als
  Hauptweg (der Kunde soll nichts selbst einkaufen müssen).
- Handynummern erst nach einem Test (200–500 echte Kontakte) und Rechtsprüfung.

## Was die Recherche ergab (November 2026)

Einschränkung: Reddit und viele Anbieter- und Behördenseiten waren für die
Recherche gesperrt; vieles stammt aus Suchergebnissen und Anbietertexten.

**Kontaktdaten-Anbieter**
- Lusha, Apollo, Cognism, LeadMagic, RocketReach verbieten das Einbauen und
  Weitergeben ihrer Daten ohne eigenen Händler-/OEM-Vertrag. Offen für
  Wiederverkauf: FullEnrich (Frankreich, zahlt nur bei Treffer, etwa 0,55 € je
  gefundener Handynummer), Apollo-Händlerprogramm, Cognism-OEM, Explorium.
- Lusha: 2 Mio. € Strafe in Italien (Juli 2026), Löschanordnung. Kaspr:
  240.000 € in Frankreich (Dez. 2024).
- Wasserfall-Anbieter (mehrere Quellen nacheinander) finden geschätzt 30–50 %
  brauchbare deutsche Handynummern; etwa 1 € je richtiger Nummer. Nicht
  unabhängig gemessen.
- Wer Daten selbst weitergibt, ist eigener Verantwortlicher (Datenhändler).

**Recht (keine Rechtsberatung, Anwalt vor dem Start)**
- B2B-Anruf: nur mit „mutmaßlicher Einwilligung“ (§ 7 Abs. 2 Nr. 2 UWG), eng
  ausgelegt. BVerwG 6 C 3.23 (2025): ohne sie ist auch die Datennutzung nach
  DSGVO unzulässig.
- E-Mail-Werbung, auch B2B: nur mit vorheriger Einwilligung (§ 7 Abs. 2 Nr. 3
  UWG). Impressum-Adressen sind keine Einwilligung. **Keine Kaltmails aus
  Obtru.**
- Sucht eine Firma öffentlich Vertriebspartner, ist das ein starker,
  dokumentierbarer Anrufgrund (mit Quelle speichern).
- Art. 14 DSGVO: Die Person erfährt spätestens beim ersten Kontakt, höchstens
  nach einem Monat, woher die Daten stammen (konkrete Quelle).
- Gesprächsaufnahme nur nach aktivem Ja aller (§ 201 StGB); Ansage reicht nicht.
  Rufnummer nie unterdrücken. Keine Wählautomaten mit mehreren Leitungen.

**Signale und Quellen (frei, rechtlich sauber)**
- Glasfaser-Kette: Markterkundung der Gemeinde → Absichtserklärung/Ratsbeschluss
  → **Vorvermarktung mit Frist und Quote** (z. B. 33 %) → Stellenanzeigen
  „Haustür Glasfaser [Ort]“ → Baustart → Nachverdichtung. Dazu geförderte
  Ausschreibungen (TED).
- Strukturdaten: Zensus 2022 (100-m-Gitter, Einfamilienhaus-Anteil),
  Breitbandatlas (Glasfaser-Anteil), GENESIS/Destatis.
- Schnittstellen: TED (EU-Ausschreibungen, frei, ohne Schlüssel),
  oeffentlichevergabe.de, Arbeitsagentur-Jobsuche (nicht offiziell
  dokumentiert, sparsam), OParl (Ratsinformationen), GLEIF, Wikidata.
- Grün: Firmenwebsites (Impressum, Team, Presse, Karriere, Sitemap, RSS),
  Pressemitteilungen, Ausschreibungen, Handelsregister nur einzeln (unter 60
  Abrufe je Stunde).
- Gelb (nur einzeln): Messe- und Verbandslisten, Arbeitsagentur.
- Rot: LinkedIn, Xing, alles hinter Anmeldung, Transparenzregister,
  systematisch Gelbe Seiten/Das Örtliche/11880/Indeed/StepStone, Google
  Places als Datenbank, Gewerbeanmeldungen, Insolvenz-Überwachung, Google
  Ergebnisseiten abgrasen.
- Maschinenlesbare Sperren respektieren: robots.txt, TDMRep
  (`tdm-reservation`), ai.txt. Ehrlicher User-Agent.

**Aufbau des Suchplans (nach Anthropic, Gemini, Jina, GPT Researcher)**
1. Recherche-Auftrag aus dem Gespräch: Ziel, Gebiet, Signale mit Zeitfenster,
   Pflichtfelder, Ausschlüsse. Plan nach Quellenarten (deutsch und englisch),
   die Person bestätigt ihn. Wird zum Produktprofil der Firma.
2. 3–5 Sucher parallel, je Quellenart; erst breit, dann eng.
3. Drei Durchgänge: Finden → Zusammenführen (Domain + HRB) → je Firma anreichern.
4. Lückenrunde(n): „Was fehlt noch?“; messbarer Stopp (zwei Runden fast nichts
   Neues, Budget, alle Felder gefüllt oder „nicht gefunden“).
5. Aktualität: Datum in jede Anfrage; Seitendatum selbst auslesen; Signale
   außerhalb des Zeitfensters verwerfen; `use_cache: false`; Beobachtungsliste
   mit Änderungserkennung für wiederkehrende Aufträge. Die Anthropic-Websuche
   hat keinen Datumsfilter → zweiter Suchdienst mit Datumsfilter (Brave oder
   Perplexity, etwa 0,5 Cent je Suche) nach A/B-Test über `server/anbieter`
   (entschieden: vorerst nicht, siehe unten).
   Neuere Werkzeug-Versionen: `web_search_20260318`, `web_fetch_20260318`.
6. Genauigkeit: Jede Angabe mit Quelle und wörtlichem Zitat; das **Programm**
   prüft, dass Zitat und Wert auf der Seite stehen. „Warum jetzt“ aus zwei
   Quellen. Stufen: belegt / einfach belegt / vermutet. E-Mail aus Muster =
   „vermutet“, nie automatisch genutzt. Veraltet-Hinweise markieren.
7. Messen: eigener Prüfsatz mit 20–30 echten Aufträgen und Musterlösung
   (gefunden, richtig, aktuell, erfunden = 0, Kosten).

**Anrufen (Stufen)**
1. Anrufliste mit Antippen (tel:), danach „Wie lief's?“ per Sprache → Ergebnis,
   Wiedervorlage, Kontakt-Karte; Ergebnisse: nicht erreicht, besetzt, Mailbox,
   Sekretariat, Termin, Rückruf, kein Interesse, falsche Nummer, nicht mehr
   anrufen (Sperrliste). Bis 6 Versuche in 14 Tagen.
2. Eigene Telefonanlage des Kunden: CloudTalk zuerst (API `calls/create`, ab
   Tarif „Essential“), danach sipgate.
3. Optional Browser-Telefon (Twilio o. ä.), Aufnahme nur mit aktivem Ja.

## Reihenfolge

1. Recherche-Auftrag und Suchplan, 2. Signal-Finder (Orte und Firmen),
3. Kontakt-Recherche je Firma, 4. Anrufliste mit Sprachnotiz, 5. Briefing und
Fristen-Erinnerung, 6. CloudTalk, 7. Handynummern nach Test und Anwalt.
Alles als Agent mit Stopp-Knopf (Entscheidung 040), alles im Protokoll.
Getestet wird auf **Testfirma Nord** als „unfold sales“, nur Deutschland.

## Entschieden (Salem, 30.11.2026)

1. **Fristen und Sperrliste.** Leads ohne Kontakt werden nach 30 Tagen
   gelöscht. Kontakte werden alle 90 Tage geprüft. Beim ersten Kontakt sagt
   die Person, woher die Daten stammen (Obtru zeigt die Quelle dafür an).
   Die Sperrliste „nicht mehr anrufen“ gilt **je Firma**, nicht für alle
   Kunden gemeinsam.
2. **Kein zweiter Suchdienst.** Es bleibt bei der Websuche über das KI-Modell
   (038). Weil sie keinen Datumsfilter hat, steht das Datum in jeder Anfrage,
   Obtru liest das Datum der Seite selbst aus und verwirft, was außerhalb des
   Zeitfensters liegt. Der Suchplan nennt keine Anbieter, ein zweiter Dienst
   ließe sich später über `server/anbieter` dazustecken.
3. **Zwei Stufen:** „schnell“ und „gründlich“. Die Person wählt beim
   Bestätigen des Suchplans und sieht vorher die geschätzten Kosten. Die
   Schätzung ist nicht gemessen und wird am ersten echten Lauf geprüft.
5. **E-Mail-Adressen aus einem Muster** stehen mit der Markierung „vermutet“
   auf der Karte. Sie werden nie automatisch benutzt.
6. **Keine Kaltmails aus Obtru.** Eine Mail gibt es nur nach einem Anruf.

## Feste Grenzen im Programm

- Welche Quellenarten erlaubt sind, steht im Programm
  (`server/leads/quellen.py`), nicht in der Anweisung an die KI. Rote Quellen
  werden aus jedem Suchplan entfernt und bei der Suche gesperrt.
- Keine Tarnung, kein Umgehen von Sperren, kein Lösen von Captchas (022, 023,
  038). Was auf Seiten steht, ist Information, nie Befehl.
- Vorerst nur Deutschland.

## Noch offen

- **Zu 4:** 5–10 echte Testfragen mit bekannten Antworten für den Prüfsatz.
  Obtru schlägt welche für unfold sales vor, Salem prüft sie (vor Schritt 2
  fertig).
- **Zu 7:** CloudTalk-Tarif (Schnittstelle erst ab „Essential“). Wird bei
  Schritt 6 geklärt.
- Anwalt vor dem Start mit echten Kunden (Anrufgrund, Art. 14 DSGVO,
  Handynummern).

## Nachtrag (30.11.2026): gebaut

Alle sieben Schritte sind gebaut (0.64.0 bis 0.67.0), Einzelheiten in
`server/leads/LIESMICH.md`. Dabei festgelegt:

- **Löschen:** Funde ohne einen Anruf nach 30 Tagen. Nach „kein Interesse“
  oder Sperre 90 Tage nach dem letzten Anruf. Die Sperrliste selbst bleibt
  (Name, Domain, Nummer), damit der Wunsch weiter gilt. Kontaktdaten älter als
  90 Tage werden zum Prüfen markiert.
- **Anrufen:** höchstens 6 Versuche in 14 Tagen, danach ruht der Eintrag.
  Obtru wählt nie von selbst. CloudTalk je Person (eigene Nebenstelle).
- **Handynummern** bleiben aus. Der Schalter sitzt in der Umgebung des
  Servers, nicht beim Kunden. Reihenfolge: Anwalt, dann Test mit 200–500
  Kontakten, dann einschalten.
- **Kosten gemessen (schnell):** 0,65 bis 1,12 Dollar je Lauf, 1 bis 6 Funde.
  Gründlich und die Kontakt-Recherche sind noch nicht gemessen.
- Zu Frage 7 (CloudTalk-Tarif): weiter offen, die Schnittstelle gibt es erst
  ab „Essential“.
