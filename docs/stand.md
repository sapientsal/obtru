# Stand und offene Punkte (Übergabe)

**Stand:** 30.11.2026, Version 0.63.0 live (Branch `claude/serene-volta-snw9q8`,
Coolify baut bei jedem Hochladen).

Diese Datei sagt einer neuen Sitzung, wo wir stehen. Sie wird bei jedem
größeren Schritt aktualisiert.

## Reihenfolge jetzt

Wir sind in **Etappe 5c** (erste vermarktbare Version, `docs/konzept.md` → Etappen).
Danach folgt Etappe 6: drei Test-Agenturen.

1. **Lead-Recherche und Anrufliste** (Entwurf 041). Salem hat entschieden,
   das vor Baustein 5 einzuschieben, obwohl Entscheidung 031 „keine große
   Lead-Plattform“ vorsah. Erst die offenen Fragen in 041 klären, dann bauen.
2. **Gedächtnis Baustein 5: nächtliches Aufräumen** (Entscheidung 037, genau
   beschrieben). Pausiert, kommt direkt nach der Lead-Recherche.
3. **Gedächtnis Baustein 6: Prüfsatz** (037).
4. **Schritt 7 aus 031: Absicherung**, dann die Test-Agenturen.

## Fertig seit der Fokus-Entscheidung 031

Aussprache, Design, Briefing, Mitteilungen, Termine (Outlook, Google,
ICS-Datei), Gedächtnis Bausteine 1–4 (Zeit und Herkunft, Lernen aus
Korrekturen, Gesprächsarchiv, Karten für Menschen), Websuche und
Marktpreis-Vergleich (038), Testfirma übergeben (039), Agenten anhalten (040).

## Offene Punkte, die nicht vergessen werden dürfen

**Sicherheit (vor weiteren echten Kunden, Schritt 7)**
- Die Admin-Seite ist über den Knopf bei den Testkonten für jeden erreichbar.
- Die Testkonten-Knöpfe geben Zugang zu Testfirmen. Omars Daten liegen in der
  übergebenen Firma; prüfen, dass die Übergabe gemacht wurde.

**Omar / 2trde**
- Testfirma Autohandel an Omar übergeben (Admin-Seite, Entscheidung 039),
  falls noch nicht geschehen.
- Nach dem Versand-Stopp am 30.11.: In Omars Gmail prüfen, wie viele Mails an
  Händler wirklich rausgingen; der Rest liegt als Entwurf.
- mobile.de Händler-Schnittstelle, sobald 2trde einen Händlerzugang hat (038).

**Einrichtung durch Salem**
- Google Kalender: `GOOGLE_CLIENT_ID` und `GOOGLE_CLIENT_SECRET` in Coolify
  (Anleitung `docs/google.md`, empfohlen „Extern, in Produktion, ungeprüft“).
- Outlook: Recht `Calendars.ReadWrite` in Azure (`docs/outlook.md`).

**Später (nicht in der laufenden Etappe)**
- Aufbewahrung des Gesprächsarchivs je Firma einstellbar (heute 365 Tage).
- Suche nach Bedeutung (Vektoren) zusätzlich zur Wortsuche.
- Glocke für Mitteilungen in der App, Ruhezeiten einstellbar.
- Kosten je Websuche an einer echten Rechnung prüfen (038).

## Arbeitsweise mit Salem

- Einfaches Deutsch, Salem ist kein Programmierer. Vor größeren Schritten
  erst reden, dann bauen.
- Keine Zugangsdaten in Chat, Repo oder Screenshots.
- Ein anderer Entwickler kann im Repo arbeiten: vor der Arbeit seinen Stand
  holen, darauf aufbauen und seine Änderungen nicht umbauen.
- Nach jeder Version: Tests, Prüfprogramm, Version in `server/app.py`
  erhöhen, hochladen, `/gesund` prüfen.
