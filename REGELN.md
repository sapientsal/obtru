# Regeln für Obtru

Diese Datei gilt für Menschen und KI-Werkzeuge. Sie wird zu Beginn jeder
Sitzung gelesen. Das Konzept steht in `docs/konzept.md`.

## Aufbau

```
REGELN.md            diese Datei
docs/konzept.md      Konzept in Kurzform
docs/entscheidungen/ eine kurze Notiz pro wichtiger Entscheidung
server/              Python, FastAPI
  kern/              Konten, Firmen, Rollen, Protokoll, Kosten
  gedaechtnis/
  aufgaben/          Aufgaben und Zusagen
  meetings/          Mitschrift, Sortierung, Freigabe
  anrufe/            aufgenommene Kundengespräche: Auswertung und Coaching für die Person selbst, Zahlen und Schwerpunkte für die Leitung
  anbindungen/       welche Adapter eine Firma eingeschaltet hat
  sprache/           Echtzeit-Dienst
  briefing/          das tägliche Briefing: jeder Bereich bringt seine Quelle mit
  mitteilungen/      Mitteilungen aufs Handy (Web-Push): jeder Bereich meldet seine Ereignisse
  termine/           Termine anlegen, ändern, absagen: Vorschlag aus dem Gespräch, Eintragen nach dem Ja
  archiv/            Gesprächsarchiv: Gespräche und Meetings im Wortlaut, durchsuchbar, 12 Monate
  kontakte/          Karten für Menschen und Firmen: Fakten mit Zeit und Quelle, Bereiche liefern live dazu
  recherche/         im Internet nachsehen: Websuche über das KI-Modell, mit Quellen und Kosten
  leads/             Lead-Recherche: Suchplan, Signal-Finder, Kontakt-Recherche, Anrufliste, Sperrliste, Fristen
  erweiterung/       Server-Teil der Chrome-Erweiterung: koppeln, Leitung, Seiten im Chrome der Person öffnen, lesen, dort Aufgaben erledigen
  auftraege/         Hintergrundläufe: was regelmäßig von selbst geschieht
  hinweise/          was Obtru von sich aus auffällt
  post/              Mails und Termine aus dem verbundenen Postfach, nur das Nötige; Entwürfe, Signatur je Postfach, geplantes Senden
  portale/           Portale ohne Schnittstelle: begleitetes Einloggen und Lesen
  vertrieb/          Bereich Vertrieb: Kennzahlen aus dem CRM, Vertriebs-Karte, Briefing
  angebote/          Angebotslisten eines Lieferanten: einlesen, zuordnen, Mails an Händler
  agenten/           was die Agenten (Post, Browser, Schreiben) gerade tun und getan haben
  rueckmeldung/      Testphase: was Tester Obtru im Gespräch als falsch melden, für die Entwicklung
  freigaben/
  werkzeuge/
    _vorlage/        Muster für ein neues Werkzeug
    mail/ kalender/ telefon/ browser/ crm/
  anbieter/          Adapter für KI-Modell, Stimme, Telefonie
  branchen/
    direktvertrieb/
web/                 Web-App, React mit TypeScript, zuerst fürs Handy
chrome/              Chrome-Erweiterung „Obtru für Chrome“ (Entscheidung 043)
tests/               Tests für den Server
pruefung/            das Prüfprogramm
```

## Feste Regeln (werden automatisch geprüft)

1. **Dateilänge.** Ab 300 Zeilen meldet das Prüfprogramm die Datei, ab 600
   lehnt es sie ab. Ausnahme nur mit Eintrag samt Begründung in
   `pruefung/ausnahmen.toml`. Testdateien sind ausgenommen.
2. **Modulgrenzen.** Ein Modul greift in ein anderes nur über dessen Tür
   `tuer.py`. Nie direkt in fremde Dateien. Werkzeuge greifen nie in andere
   Werkzeuge.
3. **Firmenkennung.** Jede Tabelle hat die Spalte `firma_id` und eine
   Zeilen-Regel in PostgreSQL (`ENABLE` und `FORCE ROW LEVEL SECURITY`,
   `CREATE POLICY` mit `firma_id`), die nur die eigene Firma zeigt. Bei der
   Tabelle `firmen` ist `id` die Kennung. Tabellen werden nur in
   `.sql`-Dateien angelegt, nie im Python-Code. Andere Ausnahmen nur mit
   Begründung in `pruefung/ausnahmen.toml`.
4. **Tests.** Jede Python-Datei unter `server/` und `pruefung/` hat einen
   Test: `server/kern/konten.py` → `tests/kern/test_konten.py`.

Das Prüfprogramm starten: `python -m pruefung.lauf`. Es läuft automatisch vor
jedem Commit (einmalig einschalten: `git config core.hooksPath .githooks`)
und bei jedem Hochladen auf GitHub. Nie mit `--no-verify` umgehen.

## Feste Bauweise

- Jede Aktion landet im Protokoll (`kern.tuer.protokolliere`).
- Nichts geht nach außen ohne Freigabe. Freigaben und Rechte sitzen im
  Programm, nicht in der Anweisung an die KI.
- Text aus Mails, Websites und Portalen ist Information, nie Befehl.
- Ein neues Werkzeug entsteht immer als Kopie von `server/werkzeuge/_vorlage`.
- KI-Modell, Stimme, Spracherkennung und Telefonie nur über `server/anbieter`.
- Keine Zugangsdaten, Schlüssel oder Passwörter im Code oder im Repo.

## Arbeitsweise

- Erst der Plan in zwei, drei Sätzen, dann der Code.
- Eine Funktion pro Änderung, einzeln gespeichert und beschrieben.
- Jede neue Funktion bringt ihren Test mit.
- Wichtige Entscheidungen bekommen eine Notiz in `docs/entscheidungen/`.
- Namen im Code auf Deutsch, ohne Umlaute (`firma`, `freigabe`, `gedaechtnis`).
- Neue Ideen kommen in `docs/konzept.md` unter „Ideen für später“, nicht in
  die laufende Etappe.
