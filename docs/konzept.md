# Obtru – Konzept in Kurzform

Stand 26.11.2026. Langfassung: „Jarvis – Konzept und Bauplan“ (dort steht
noch „Jarvis“, gemeint ist immer Obtru). Entwurf der Oberfläche:
„Assistent – Entwurf der Oberfläche“.

## Was Obtru ist

Ein KI-Assistent für Unternehmen, bedient per Sprache in der Web-App. Für
jeden in der Firma: Inhaber, Führungskräfte, Mitarbeiter, jeder mit eigenem
Zugang, eigenem Gedächtnis und eigenen Rechten. Er kennt die Firma und ihre
Zahlen, meldet sich von selbst und erledigt Aufgaben nach Freigabe.

Positionierung: für die Geschäftsführung die rechte Hand, für Mitarbeiter
der Assistent, der die eigene Arbeit kennt. Unterschied zu ChatGPT und Co.:
Obtru kennt Firma, Zahlen und offene Vorgänge und handelt von selbst.

Zwei Pakete von Anfang an: allgemein, und Direktvertrieb/Außendienst
(Glasfaser, Energie, PV). Erster Test bei unfold sales. Läuft als Abo, der
Kunde richtet nichts selbst ein.

## Stufen

| Stufe | Funktionen | Ergebnis |
|---|---|---|
| 1 | Gedächtnis, Sprache in der Web-App, Mails und Kalender mit Freigabe, offene Zusagen | Salem nutzt Obtru täglich |
| 2 | Morgen-Briefing, Zahlen aus CRM und Portalen, Warnungen aufs Handy | Verkaufbar an andere Agenturen |
| 3 | Telefon, Leads, Website-Analyse, Meetings | Ausbau, weitere Branchen |

Bewusst nicht: Deko ohne Nutzen (Weltkugel, Kameras, Börsenkurse),
Mitarbeiterüberwachung per Kamera. Ein eigenes CRM wird in den nächsten
Etappen nicht gebaut, ist aber langfristig gewollt (siehe
`docs/entscheidungen/010`).

## Fundament: Kern mit Steckplätzen

Kanäle (Web-App, später Telefon) sprechen mit einem Kern. Jede Fähigkeit ist
ein Werkzeug. Anbieter (KI-Modell, Stimme, Telefonie) sind austauschbar.

Sechs feste Bausteine:

1. **Konten und Firmen.** Abgetrennter Bereich pro Firma. Status Demo, Test,
   aktiv, gesperrt, mit Ablaufdatum und Verbrauchsgrenzen. Rollen wie
   Inhaber, Vertriebsleiter, Innendienst. Kleine Admin-Seite mit allen
   Firmen, Verbrauch, Kosten, Modulen, Sperren.
2. **Gedächtnis.** Eins für die Firma, eins pro Person.
3. **Werkzeuge.** Alle in derselben Form: Name, was es kann, liest oder
   schreibt, welche Freigabe es braucht.
4. **Aufträge im Hintergrund.**
5. **Freigaben.** Nichts geht nach außen ohne Ja.
6. **Protokoll.** Jede Aktion. Daraus Kosten, Fehlersuche, Übersicht.

## Oberfläche

Zuerst fürs Handy. Drei Reiter: Heute, Freigaben, Gedächtnis. In der Mitte
ein lebender Kern (hört zu, denkt nach, spricht), auf jedem Bildschirm klein
sichtbar. Dunkler Grund, Akzent Gold (#F2B544), Schriften Inter, Space
Grotesk, JetBrains Mono. Am großen Bildschirm drei Bereiche: links Aufträge
und Freigaben, Mitte Gespräch, rechts Ergebnis.

## Sprache

Ziel: Antwort unter einer Sekunde. Mithören statt warten, Satzende erkennen,
schnelles Modell fürs Gespräch, großes im Hintergrund, Unterbrechen möglich,
ein einziger Dienst vom Mikrofon bis zur Stimme.

## Technik

Server Python (FastAPI), Web-App React mit TypeScript, PostgreSQL. Sprache
als eigener Echtzeit-Dienst. Hosting in der EU. Test-Adressen
obtru.unfovia.com (Web-App) und obtru-api.unfovia.com (Server) auf dem
Coolify-Server. Test- und echte Umgebung von Anfang an. Vor echten
Kundendaten eigener Server und eigene Domain.

## Sicherheit, Datenschutz, Kosten

- Rechte und Freigaben im Programm, nicht in der KI-Anweisung.
- Fremder Text ist Information, nie Befehl.
- Werkzeugrechte: lesen, entwerfen, ausführen.
- Zugangsdaten verschlüsselt, getrennt pro Kunde.
- EU-Server, Auftragsverarbeitungsvertrag, Kunde kann alles einsehen und löschen.
- Kosten pro Kunde mitzählen, Monatslimit mit Warnung.

## Etappen

| Etappe | Was | Fertig, wenn |
|---|---|---|
| 0 | Entscheidungen, Entwurf | Entwurf abgenommen, Anteile geregelt |
| 1 | Gerüst: Struktur, Regeln, Prüfprogramm, Konten, Firmentrennung, Status, Protokoll, Werkzeug-Vorlage, Freigaben, Admin-Seite | Zwei Testfirmen sehen nachweislich keine Daten der anderen, Prüfprogramm lehnt Verstöße ab |
| 2 | Sprach-Test, beide Bauweisen | Unter 1 s bei 20 Testfragen |
| 3 | Gedächtnis und Gespräch | Obtru kennt nach dem ersten Gespräch Stil und Regeln |
| 4 | Mitdenken, Mails und Kalender, in Scheiben (siehe `docs/etappe4.md`) | Obtru meldet von selbst, was auffällt, und Salem gibt eine Woche echte Mails frei |
| 5 | Portale anbinden (begleitetes Einloggen), Bereich Vertrieb aus dem CRM, darauf das Briefing, in Scheiben (siehe `docs/etappe5.md`, Entscheidung 021) | Obtru beantwortet Fragen zu Zahlen aus dem CRM richtig, die Vertriebs-Karte stimmt mit dem CRM überein |
| 5b | Aufträge und Agenten: ein Plan aus dem Gespräch wird auf Agenten verteilt (Post, Vertrieb, Meetings, Aufgaben), jeder mit eigenem Tab, in dem man ihm auch beim Arbeiten im Browser zuschauen kann (statt eines eigenen „Zuschauen“-Knopfs, Salem 28.11.); vorher die Absicherung | Salem gibt einen Plan per Sprache und sieht ihn in den Tabs bis zum Ende laufen |
| 5c | Erste vermarktbare Version nach Entscheidung 031. **Erledigt:** Aussprache und Hören, Design und Aufbau neu, Briefing, Mitteilungen aufs Handy, Termine, Gedächtnis Bausteine 1–4, Websuche (038), Agenten anhalten (040). Lead-Recherche und Anrufliste (041), Chrome-Erweiterung Scheiben 1–4 (043), Gedächtnis Baustein 5 (nächtliches Aufräumen), Gedächtnis Baustein 6 (Prüfsatz). **Jetzt:** Absicherung. Händler-Angebote eingefroren, nur Pflege. Aktueller Stand: `docs/stand.md` | Salem und Omar nutzen Obtru täglich ohne Ärger über Sprache oder Aufbau |
| 6 | Erste Kunden | Drei Agenturen testen |
| 7 | Ausbau: Telefonie im Browser, weitere Branchen, Handynummern über einen Datenanbieter (erst nach Test und Rechtsprüfung, Entscheidung 041). „Signale und Leads“ ist nach 5c vorgezogen | Je Funktion eigene Abnahme |

Zahlen wie 300/600 Zeilen oder 1 Sekunde sind Faustregeln.

## Wo der Vorsprung liegt

Stand 26.11.2026, nach einem Blick auf andere Assistenten (unter anderem
Google Gemini Spark). Allgemeine Funktionen wie Aufgabenliste, Planung,
Meeting-Mitschrift und sichtbare Arbeitsschritte bauen die Großen selbst.
Damit gewinnt Obtru nicht. Der Vorsprung kommt aus dem, was sie nicht
haben:
- die **Firmendaten**, zuerst das eigene CRM von unfold sales,
- das **Team mit seinen Rollen**: wer was sieht, wer was freigibt,
- das **Firmengedächtnis** mit Regeln und Entscheidungen,
- die **Bereiche** einer Firma (Vertrieb, Buchhaltung, Recruiting) mit
  ihrem Branchenwissen.

Der Maßstab (26.11.2026): **Je länger jemand Obtru nutzt, desto wertvoller
wird Obtru für ihn**, weil er die Person und die Firma immer besser versteht.
Fünf Eigenschaften sollen ihn ausmachen. Stand beim Aufschreiben:
- *Gedächtnis:* gebaut, in einfacher Form.
- *Wahrnehmung* (er merkt, was um einen herum passiert): fehlt, es gibt noch
  keine Quelle außer dem Gespräch.
- *Initiative* (er meldet sich von selbst): fehlt.
- *Erledigen* (er führt aus, statt nur zu antworten): fehlt, es gibt noch
  kein Werkzeug.
- *Urteil* (er kennt Prioritäten und widerspricht): kaum.
Etappe 4 schließt diese Lücken der Reihe nach.

Was das für den Bau heißt: Allgemeines wird schlicht gehalten und nicht
weiter poliert. Nach Mails und Kalender kommt der Bereich Vertrieb, nicht
ein allgemeines Zahlen-Paket. Es gibt genau eine Stelle für alles, was ein
Ja braucht: „Braucht dein Ja“ auf der Seite Heute. Angezeigt wird nur, was
wirklich geschieht. Erfundene Arbeitsschritte gibt es nicht.

## Grundsatz zu Kundendaten (28.11.2026)

Kundendaten gehören dem Kunden. Obtru lernt je Firma. Firmenübergreifend nur
freiwillig, anonym und als Zahlen (Branchenvergleich, gemittelt über
mindestens fünf Firmen). Kein Training von KI-Modellen mit Kundendaten.
Support-Zugang nur auf Zeit, mit Zustimmung und im Protokoll. Siehe
Entscheidung 025.

## Ideen für später

- **Anbindungen über MCP und Skills je Agent** (mit Salem besprochen am
  01.12.2026, nicht entschieden und nicht gebaut):
  - Viele Dienste bieten einen MCP-Server an (etwa Buffer und Metricool für
    soziale Netzwerke). Die KI-Schnittstelle kann solche Server direkt
    ansprechen. Ein allgemeiner Adapter in `server/anbieter` würde viele
    Dienste auf einmal öffnen, statt jede Anbindung einzeln zu bauen.
  - Bedingungen: Lesen frei, alles Schreibende nur über unsere Freigabe; was
    ein Dienst zurückgibt, ist Information, nie Befehl; nur bei den Agenten im
    Hintergrund, nicht im gesprochenen Gespräch.
  - Zuerst mit genau einem Dienst, den ein Pilot wirklich nutzt (CRM,
    Buchhaltung, Team-Chat). Soziale Netzwerke erst auf Nachfrage.
  - Skills je Agent (eigene Anleitung und Werkzeuge) erst nach dem Prüfsatz,
    damit sich messen lässt, ob ein Agent dadurch besser wird.
- **Anbindungen: Schnittstelle zuerst, Erweiterung für den Rest**
  (mit Salem besprochen am 30.11.2026, noch nicht entschieden und nicht gebaut):
  - Reihenfolge der Wege: 1. offizielle Schnittstelle, 2. Obtrus Browser auf
    dem Server, 3. Erweiterung im Chrome der Person („Obtru im eigenen
    Chrome“, eigener markierter Tab, nutzt die bestehende Anmeldung, läuft
    nur bei offenem Chrome, Aufträge warten sonst). Obtru wählt den Weg, der
    Kunde nicht. Keine Tarnung (022, 023, 038); der Branch `stealth-browser`
    bleibt ungemergt.
  - Vorgeschlagene Reihenfolge: Google per Klick (Sheets, Drive-Dateien nach
    Auswahl), HubSpot über die Schnittstelle statt Browser, Microsoft um Excel
    und OneDrive erweitern, lexoffice oder sevDesk, dann die Erweiterung für
    euer CRM, Accountable und Auftraggeber-Portale.
  - Google: Betrieb als „Extern, in Produktion, ungeprüft“ (bis 100 Personen
    insgesamt, einmal ein Warnhinweis, Anmeldung läuft nicht ab), nicht im
    Status „Test“ (läuft nach 7 Tagen ab). Kalender und Tabellen brauchen
    später die kostenlose Prüfung (eigene Domain, Datenschutzerklärung,
    Video). Gmail per Klick bräuchte die teure jährliche Sicherheitsprüfung,
    deshalb bleibt Gmail vorerst beim App-Passwort. Zahlen vor dem Bau bei
    Google nachprüfen.
  - Benutzerfreundlich: ein Klick statt Formular, eine Anmeldung für alles
    mit einzelnen Haken, Verbinden direkt aus dem Gespräch, ehrliche
    Statuszeile, Mitteilung bei abgelaufener Anmeldung.
  - Offen: Welche Programme nutzen Salem und die Test-Agenturen täglich
    (Google oder Microsoft, CRM, Buchhaltung)? Gibt es das Google-Projekt
    schon?
- **Mails im Augenblick des Eintreffens** (30.11.2026): Der Mail-Anbieter
  meldet neue Mails von sich aus (Push bei Outlook und Gmail), statt dass
  Obtru abholt. Siehe 042.
- **App-Seiten aktualisieren sich von selbst** (30.11.2026), während man sie
  ansieht.
- **Hörfehler bei Namen** (28.11.2026): bekannte Namen (Team, Auftraggeber,
  Kontakte, Gedächtnis) als Begriffe an die Spracherkennung geben (Deepgram
  „keyterms“, bis 100). Klein, bald.
- **Jev von TypeSafe AI** (28.11.2026): ein Modell, das entscheidet statt
  schreibt, mit Wahrscheinlichkeit. Mit unseren Proben gegen das jetzige
  Modell vergleichen (Hörfehler korrigieren, Bitten erkennen, Mails
  einordnen, im Portal den nächsten Schritt wählen). Warteliste; Anbieter in
  den USA, Auftragsverarbeitung nötig.
- **Browser Use** (28.11.2026, MIT-Lizenz) als Motor fürs Eintragen in
  Portale (Scheibe 2): nur in einem abgeschotteten Container, weil die KI
  dort Code schreibt, der ausgeführt wird. Nicht deren Cloud (Tarnung,
  Captcha-Lösen, Daten beim Anbieter).
- **Obtru im eigenen Chrome** (28.11.2026) für Portale mit Bot-Schutz wie
  Accountable, sichtbar und ohne Tarnung, nach Prüfung der Bedingungen.
- **Gedächtnis wie Obsidian** (28.11.2026): verlinkte Seiten je Person und
  Firma mit allem, was dazu gehört; eine Tagesnotiz, die Obtru selbst
  schreibt; Export als Obsidian-Ordner. Obsidian selbst ist nicht offen,
  nur die Ideen.
- **„Wie gut kenne ich dich“** (28.11.2026): eine Anzeige mit Hinweisen, was
  Obtru noch fehlt.
- **Recruiting und Außenwirkung aus Firmendaten** (28.11.2026): Beiträge aus
  echten Zahlen und Erfolgen, im Stil der Firma, erst Texte, später Bilder und
  Veröffentlichen nach Freigabe.
- **WhatsApp als zweiter Eingang** (28.11.2026) über die offizielle Business-
  Schnittstelle, gleiches Gehirn, gleiche Freigaben.
- **Branchenvergleich** (28.11.2026) für das Paket Direktvertrieb, siehe
  Grundsatz zu Kundendaten.

- **Buchhaltung mit Accountable** (27.11.2026, aus Etappe 5 genommen): Belege
  in ein Fenster werfen, Obtru prüft und trägt ein. Accountable lässt
  automatische Browser nicht zu (Cloudflare). Vorher bei Accountable nach
  einem offiziellen Zugang fragen. Bis dahin denkbar: Belege per Mail an
  ihre Import-Adresse, Zahlen über einen Export.
- Anhänge: Ankreuzfelder in Formularen, Word und Excel lesen und ausfüllen,
  eingescannte Formulare ausfüllen, Anhänge über 3 MB (Microsoft erlaubt
  das nur in Teilen hochgeladen).
- Reisen und Unterkünfte aus Buchungsbestätigungen.
- **Technik-Überblick für Leute mit eigenen Programmen** (Idee vom
  26.11.2026). Obtru verbindet sich mit Server, Domains und Sicherungen und
  beantwortet per Sprache: Läuft alles, wann war die letzte Sicherung, läuft
  eine Domain oder ein Zertifikat ab, wie voll ist der Server. Er meldet sich
  von selbst, wenn etwas ausfällt oder eine Sicherung fehlt. Erste
  Anbindungen wären Coolify und Hetzner, weil beide eine Schnittstelle haben.
  Nur lesen, nichts neu starten oder ändern ohne Freigabe. Eigenes
  Branchenpaket, nicht Teil des allgemeinen Pakets. Vorab zu klären: Wie
  groß ist die Zielgruppe, und zahlt sie dafür neben den Überwachungsdiensten,
  die es schon gibt?
- **Gedächtnis ganz über das Gespräch** (Idee vom 26.11.2026). Ein eigener
  Modus, in dem Obtru einen kennenlernt: wie man arbeitet, was einem wichtig
  ist, Ideen, die man loswerden will. Alles, was er dabei lernt, landet
  sichtbar im Gedächtnis. Kandidat für den Kern von Etappe 3.
- **Anbindungen, gewünschte Reihenfolge** (26.11.2026): Google (Konto,
  Mail, Kalender), Outlook-Mail, Google Drive und Sheets, LinkedIn. Der
  Browser-Agent soll nicht nur lesen, sondern auch zuverlässig schreiben.
  HubSpot und weitere CRM später. Vorab zu prüfen: LinkedIn erlaubt
  automatische Zugriffe in der Regel nicht.
- **Gebiete und Haustür-Vertrieb** (26.11.2026), für PV und Direktvertrieb:
  Gebiete an Vertriebler vergeben, Karte mit Einfamilienhäusern,
  Statusmeldungen je Haus. Soll direkt in Obtru leben (siehe Entscheidung
  010), als Teil des Branchenpakets Direktvertrieb. Hausdaten aus
  öffentlichen Quellen, nach Lage sortiert. Datenschutz vorab klären.
- **Eigenes CRM in Obtru** (26.11.2026): langfristig sollen Nutzer fremder
  CRM wie HubSpot direkt mit Obtru arbeiten können.
- **Outlook zuerst** (26.11.2026): Salem nutzt für unfold sales vor allem
  Outlook. Etappe 4 beginnt deshalb mit Microsoft 365, Google folgt.
- **Kennenlernen auf zwei Wegen** (26.11.2026): Obtru führt beim ersten Mal
  durch ein Gespräch mit eigenen Fragen und merkt sich danach bei jedem
  Gespräch nebenbei, was wichtig ist.
- **Mehrere Anbindungen je Firma** (26.11.2026): Jede Firma schaltet die
  Anbindungen frei, die sie nutzt, mehrere gleichzeitig (Outlook, Google
  Mail und Kalender, Drive, Sheets und weitere). Manche gelten für die ganze
  Firma, manche je Person. Zugangsdaten liegen verschlüsselt und nach Firmen
  getrennt. Ein Werkzeug steht nur zur Verfügung, wenn seine Anbindung
  eingerichtet ist.
- **Eigenes Aufnahmegerät für Meetings** (26.11.2026): ein kleines Gerät
  für den Besprechungsraum, das Meetings aufnimmt und an Obtru übergibt.
  Erst sinnvoll, wenn das Mithören per Handy im Alltag überzeugt. Hardware
  bedeutet Lager, Garantie und Zulassung; als Zwischenschritt reicht ein
  handelsübliches Konferenzmikrofon.
- **Bereichs-Karten** (26.11.2026). Jeder Bereich einer Firma bekommt eine
  Karte: ein paar Kennzahlen, Läufe heute (erledigt und geplant), ein kurzes
  Protokoll. Das Branchenmodul steckt in so einer Karte. Die erste ist der
  Vertrieb in Etappe 5.
- **Sichtbare Arbeitsschritte im Gespräch** (26.11.2026). Ab dem ersten
  echten Werkzeug in Etappe 4 meldet jedes Werkzeug, was es gerade tut
  („Durchsucht Postfach …“). Von Anfang an so bauen, nicht nachrüsten.
- **Aktualität des Gedächtnisses** (26.11.2026). Anzeigen, woher es
  gefüttert wird und wann zuletzt („Mails alle 30 Minuten, zuletzt vor
  5 Minuten“). Sinnvoll ab Etappe 4, wenn es Quellen gibt.
- **Benannte Unter-Assistenten** (26.11.2026) mit festen Rollen und eigenem
  Status (Mail-Assistent, Lead-Prüfer). Lohnt sich erst mit wiederkehrenden
  Hintergrundläufen im Modul `auftraege`.
- **Tagesbriefing nach Zeitblöcken** (26.11.2026) statt nur nach Themen.
  Braucht den Kalender.
- **Heller Modus** (26.11.2026) für draußen. Vorher müssen die fest
  eingetragenen Farben in der Web-App aufgeräumt werden.
- **Handy als Fernbedienung für den Rechner** (26.11.2026). Bräuchte ein
  Programm auf dem eigenen Rechner und passt damit nicht zu „alles läuft auf
  dem Server“. Niedrige Priorität.
- **Bewusst nicht:** Handgesten, Weltkarten, Satellitenbilder und andere
  Schau-Effekte.
- **Obtru anrufen, und Obtru ruft an** (26.11.2026). Bei wirklich Wichtigem
  meldet er sich mit Erlaubnis per Anruf. Nach der Telefonie.
- **Vorsicht bei Auswertungen über einzelne Personen** (26.11.2026).
  Abschlüsse, Stornoquote und Schulungen eines Vertriebspartners
  zusammenzuführen ist Leistungsüberwachung. Vor Etappe 5 rechtlich prüfen
  lassen (Datenschutz, je nach Vertragsverhältnis Arbeitsrecht). Wenn, dann
  nur als Hinweis an die Teamleitung, nie als Urteil. Über Stärken,
  Schwächen und Persönlichkeit hält Obtru nur fest, was jemand selbst sagt.
- **Handbuch** (26.11.2026). Unter `docs/handbuch/` eine kurze Seite je
  Bereich, die beschreibt, wie Obtru jetzt funktioniert: was es tut, wer was
  darf, wo es im Code liegt. Die Entscheidungsnotizen sagen nur, warum etwas
  so wurde, und veralten. Das Prüfprogramm könnte je Server-Modul eine Seite
  verlangen. Salem: später, nicht jetzt.
