# Stand und offene Punkte (Übergabe)

**Stand:** 01.12.2026, Version 0.82.1 live (Branch `claude/serene-volta-snw9q8`,
Coolify baut bei jedem Hochladen).

Diese Datei sagt einer neuen Sitzung, wo wir stehen. Sie wird bei jedem
größeren Schritt aktualisiert.

## Reihenfolge jetzt

Wir sind in **Etappe 5c** (erste vermarktbare Version, `docs/konzept.md` → Etappen).
Danach folgt Etappe 6: drei Test-Agenturen.

1. **Lead-Recherche und Anrufliste** (Entscheidung 041, endgültig, mit Salems
   Antworten). Code in `server/leads`, App-Seite „Leads“.
   - **Schritt 1 fertig (0.64.0):** Recherche-Auftrag und Suchplan. Im
     Gespräch („Ich lege dir den Suchplan hin.“) oder auf der Seite Leads.
     Der Plan wartet auf das Ja (schnell oder gründlich). Erlaubte Quellen
     und Sperrliste stehen im Programm (`server/leads/quellen.py`).
   - **Schritt 2 fertig (0.65.0):** Signal-Finder. Mit dem Ja startet der
     Recherche-Agent (Agenten-Tab, Stopp-Knopf). Funde mit „Warum jetzt“,
     Quelle, Datum und Zitat stehen auf der Seite Leads; am Ende kommt eine
     Mitteilung. Das Programm prüft Zitate selbst nach, verwirft Altes und
     Gesperrtes, führt gleiche Funde zusammen. Löschen nach 30 Tagen läuft
     nachts.
   - **Schritt 3 fertig (0.66.0):** Kontakt-Recherche je Firma (Zentrale,
     zuständige Personen, Gesprächseinstieg), vom Programm gegen die Seite
     geprüft; E-Mail aus Muster nur „vermutet“.
   - **Schritt 4 fertig (0.66.0):** Anrufliste (Reiter auf der Seite Leads):
     Anrufen per Antippen, „Wie lief's?“ per Tipp oder Sprache,
     Wiedervorlage, höchstens 6 Versuche in 14 Tagen, Sperrliste je Firma,
     Löschfristen, Herkunftshinweis beim ersten Gespräch.
   - **Schritt 5 fertig (0.66.0):** Leads im Briefing; Fristen an Funden mit
     Erinnerung aufs Handy 7 Tage und 1 Tag vorher.
   - **Schritt 6 fertig (0.67.0), ungeprüft am echten Konto:** Anrufen über
     CloudTalk. Jede Person verbindet ihre Nebenstelle unter Leads → Suche →
     Telefonanlage (Access Key ID, Secret, Agenten-ID). Braucht bei CloudTalk
     den Tarif „Essential“ oder höher. Salem muss einmal mit einem echten
     Konto testen.
   - **Schritt 7 gebaut, aber AUS (0.67.0):** Handynummern über FullEnrich.
     Einschalten nur in Coolify: `OBTRU_HANDYNUMMERN=ja` und
     `FULLENRICH_API_KEY`. Erst nach Anwalt und dem Test mit 200–500
     Kontakten (041). Die Form der Antwort des Anbieters stand nicht ganz in
     dessen Beschreibung; beim ersten echten Test prüfen.
   - **Am echten Modell geprüft (30.11., Testfirma Süd, aufgeräumt):** Lauf
     mit 6 Funden für 1,12 Dollar (Frist wurde erkannt); Kontakt-Recherche
     für eine Firma: Zentrale und Geschäftsführer aus dem Impressum, beide
     vom Programm bestätigt, guter Gesprächseinstieg. Anrufliste und
     Ergebnis eintragen über die Adressen durchgespielt. Sprache („Ich trage
     das Anrufergebnis ein.“) und Briefing nur mit Tests geprüft.
   - **Die Lead-Recherche (041) ist damit durch.**
   - **Gemessen am echten Modell (30.11., Testfirma Süd, schnell, danach
     aufgeräumt):** zwei Läufe, je etwa 0,65 Dollar, zusammen 3 Funde
     (1&1 Berlin, Stadtwerke Schweinfurt als Firma und Ort). Alle Zitate
     vom Programm geprüft, alle wenige Tage alt. Genau, aber wenig Menge:
     etwa 0,40 Dollar je Fund. Menge verbessern ist die nächste Stellschraube
     (je Stelle steht jetzt im Protokoll, wie viel sie meldete); dafür braucht
     es den Prüfsatz.
   - Offen aus Schritt 2: Prüfsatz mit echten Testfragen (Salem liefert 5–10);
     Kosten je Stufe am echten Lauf messen; Beobachtungsliste für
     wiederkehrende Aufträge (Idee, noch nicht gebaut).
   - Am echten KI-Modell geprüft (30.11., Testfirma Süd, danach aufgeräumt):
     Der Suchplan kam sauber, „LinkedIn“ wurde abgelehnt. Auf **Testfirma
     Nord** waren die KI-Aufrufe des Monats aufgebraucht (500); ab 1.12. oder
     nach Anheben der Grenze auf der Admin-Seite dort ausprobieren. Das Profil
     „unfold sales“ ist auf Testfirma Nord schon eingetragen.
2. **Gedächtnis Baustein 5: nächtliches Aufräumen** (Entscheidung 037, genau
   beschrieben). Pausiert, kommt direkt nach der Lead-Recherche.
3. **Gedächtnis Baustein 6: Prüfsatz** (037).
4. **Schritt 7 aus 031: Absicherung**, dann die Test-Agenturen.

## Eingeschoben am 30.11.2026: immer aktuell im Gespräch (042)

Obtru frischt sein Wissen nach jeder Antwort auf, holt beim Start des
Gesprächs und auf Zuruf („refresh“, „schau nach neuen Mails“) alle Bereiche
sofort neu und sagt, was sich geändert hat. Neueste Mails stehen im Wissen.
Postfach im Hintergrund alle 5 Minuten. Nur mit Tests geprüft; Salem probiert
es im echten Gespräch aus.

**Gmail als ganzes Postfach (0.69.0, Nachtrag in 042):** lesen, im Gespräch
kennen, antworten. Nur, wenn die Person unter Anbindungen → Gmail den Haken
„Obtru darf mein Gmail-Postfach lesen“ setzt (Omar wird nicht ungefragt
mitgelesen). Nicht mit einem echten Gmail-Konto geprüft; Salem testet.

## Kleinere Punkte vom 30.11.2026 (0.70.0)

- **Admin-Seite:** Grenzen je Firma ändern (Sprechminuten, KI-Aufrufe, Kosten;
  leer = keine Grenze).
- **Übersicht:** Startet ein Mail-Entwurf nicht (etwa KI-Aufrufe aufgebraucht),
  zeigt die App jetzt den Grund. Neue Liste „Neu im Postfach“ (24 Stunden).
- **Kosten:** Portale und Vertriebszahlen im Hintergrund alle 4 Stunden statt
  stündlich, beim Gesprächsstart höchstens einmal je Stunde, auf Zuruf immer.
- **Noch offen bei den Kosten:** Nachtläufe zum halben Preis (Batch) zusammen
  mit Baustein 5; Zwischenspeichern beim Arbeitskopf erst, wenn wir die
  Trefferquote messen können (ein Zwischenspeicher, der nicht wieder gelesen
  wird, kostet mehr statt weniger); kleines Modell für einfache Aufgaben erst
  nach dem Prüfsatz (Baustein 6); Stimme nur nach Hörtest.
- **Salem:** Die eigene Arbeitsfirma über die Admin-Seite an sich selbst
  übergeben (Entscheidung 039), bevor weiter mit echten Daten gearbeitet
  wird. Danach als Nächstes die Absicherung der Admin-Seite (Schritt 7).

## Gespräch: verstehen und weiterdenken (Plan vom 02.12.2026)

Salem: Mit Obtru zu sprechen ist anstrengend; er versteht nicht richtig und
denkt nicht weiter. Auswertung der acht Gespräche im Archiv (Testkonto):
halbe Bitten, falsch ausgelöste feste Sätze, kein Blick auf laufende
Aufträge, kein Selbstbild, Antworten auf halbe Sätze.

Der Plan, in dieser Reihenfolge, nach jedem Schritt der Prüfsatz:
1. **Messen (fertig, 0.81.0):** Prüfsatz fürs Gespräch
   (`sprache/pruefsatz.py`, 23 Fälle aus echten Sätzen in
   `sprache/prueffaelle.toml`). Starten: Gedächtnis → Ich → „Prüfsatz
   Gespräch“ (nur Leitung).
   **Ausgangswert am echten Modell (02.12., Testfirma Süd, etwa 0,04 Dollar
   je Lauf): zweimal 16 von 23.** Die Läufe schwanken darin, welche Fälle
   fallen. Fest falsch: „nichts von Omar“ als Tatsache, ohne Postfach
   „ich schaue nach“ statt zu sagen, dass keines verbunden ist, Entwurf nur
   als vage Zusage, Verhörtes wird gedeutet statt nachgefragt, die Übersicht
   ist zu lang und ohne nächsten Schritt.
2. **Hören (fertig, 0.81.0):** „Stopp“ macht still; nach einem halben Satz
   wartet Obtru 1,6 Sekunden (`sprache/hoeren.py`).
3. **Der schnelle Kopf (gebaut, 0.82.0):** kurze Anweisung mit zwei Arten zu
   antworten (`sprache/anweisung.py`): selbst antworten oder mit einem Satz
   „Moment, …“ übergeben. Dazu ein Selbstbild aus dem, was wirklich
   verbunden ist (`sprache/selbstbild.py`). Die festen Sätze für Websites,
   Internet, Leads und so weiter gelten vorerst weiter.
4. **Der starke Kopf mit Werkzeugen (gebaut, 0.82.0), erste Scheibe:**
   Postfach durchsuchen (30 Tage), Mail lesen, alles neu abrufen, Termine,
   laufende Aufträge, Entwurf sofort anlegen (`anbieter/werkzeugkopf.py`,
   `sprache/werkzeuge.py`, `sprache/uebergabe.py`, `sprache/quelle.py`).
   Senden gibt es als Werkzeug nicht. Seine Antwort wird direkt gesprochen.
   - **Gemessen (02.12., 0.82.0): 14 von 26** (der Prüfsatz hat drei Fälle
     mehr). Inhaltlich richtig: Omars Mail von vor drei Tagen gefunden,
     Entwürfe wirklich angelegt, zwei Bitten in einem Satz erledigt, fertigen
     Agenten erkannt. Falsch gewertet vor allem, weil der starke Kopf zu lang
     antwortete und der schnelle Kopf auch bei Überblick und Fähigkeiten
     übergab.
   - **0.82.1:** beide Anweisungen geschärft (höchstens drei Sätze, nur das
     Gefragte; Übergabe mit einem einzigen Satz). **Noch nicht gemessen:**
     Das Guthaben beim KI-Anbieter war am 02.12. aufgebraucht.
   - **Nicht geprüft:** ein echtes gesprochenes Gespräch mit Übergabe.
   - **Offen:** weitere Werkzeuge (Websites, Internet, Leads, Termine
     anlegen) statt der festen Sätze; Zwischenstand bei langem Nachsehen.
5. Rückmeldung bei allem, was dauert.
6. Weiterdenken: nächster Schritt, Zusammenhänge.
7. Kundentauglich: Du oder Sie, richtiger Name, Ausfälle.

Gespräche von Kunden lesen wir nur mit deren Zustimmung (Entscheidung 025);
dafür kommt ein Knopf „Das war falsch“.

## Rückmeldungen aus der Testphase (Entscheidung 047, 0.88.0)

Tester sagen Obtru im Gespräch, was falsch war. Das Programm hält den Satz
mit Ausschnitt fest (`server/rueckmeldung/`, Tabelle 068). Die Person sieht
ihre Liste unter Einstellungen. Die Entwicklung holt sie zu Beginn einer
Sitzung über `GET /admin/rueckmeldungen`, stellt jeden Fall nach, setzt den
Stand (`POST /admin/rueckmeldungen/{id}`) und nimmt ihn in einen Prüfsatz
auf. Wer in der Testphase ist, setzt `POST /admin/testphase`.

Aus Salems Bildschirmfoto vom 02.12. behoben (0.89.0, Erweiterung 0.6.1):

1. **Hängende Aufgabe.** Was die Person sagt, gilt als Antwort auf die
   offene Rückfrage des Browser-Agenten (`erweiterung/gespraech.py::
   beantworte_aus_worten`): „Leg los“, „mach“, „bin angemeldet“ sind ein
   Ja; eine Gegenfrage ist keins. Zum Plan fragt Obtru nicht mehr. Etwas
   Neues ersetzt die wartende Aufgabe (`aufgaben.starte`, `gleiche`). Die
   Frage liegt oben am Arbeitsplatz. Obtru bleibt in einem Tab.
2. **Verhörte Namen.** Beide Köpfe und der Browser-Agent gleichen ein Wort,
   das es nicht gibt, mit bekannten Namen ab („Anvollzelts“ ist Unfold
   Sales). Die Spracherkennung bekommt die Namen der Websites der Person.
3. **Eigene Websites.** `erweiterung/orte.py` (Tabelle 069) merkt sich, wo
   Obtru für die Person war. „Das CRM“ reicht dann als Adresse.

Gemessen am 03.12.2026 mit 0.89.0: Browser-Prüfsatz **17 von 17**.
Gesprächs-Prüfsatz **19 und 20 von 26** in zwei Läufen (vorher einmal 23).
Ob das an der neuen Regel für verhörte Namen liegt, ist nicht belegt: Die
Läufe schwanken, der Schiedsrichter urteilt bei gleichen Antworten
verschieden, ein Fall rechnet mit „in fünf Tagen“ und wertet das richtige
Datum als erfunden, und das Testkonto trägt Reste früherer Probegespräche.
Nächster Schritt dort: den Prüfsatz verlässlich machen (jeden Fall dreimal,
festes Datum, feste Prüfung statt Schiedsrichter, wo es geht, kein Wissen
aus dem Konto), erst dann wieder an den Anweisungen drehen.

## Tempo (Analyse vom 03.12.2026, 0.90.0 bis 0.92.0)

**Gespräch.** Gemessen an 23 echten Antworten: Nachdenken rund 0,55 s,
Stimme 0,2 s, dazu bis zu 0,5 s für das Satzende und dreimal 1,1 bis 2,2 s
durch die Geduldsregel. Geändert:
- Vorbereitet wird auch ein Satz, der unfertig klingt; gesprochen erst, wenn
  die Person fertig ist (`sprache/gespraech.py`). Vorher begann das
  Nachdenken erst nach dem Warten.
- Geduld 1,0 statt 1,6 s; „Mach das“, „Lies mal“ gelten als fertig.
- Die Anweisung geht in zwei Teilen an den Anbieter: erst der feste Teil
  (Regeln, Umgang mit den Bereichen), dann das Wissen (`wissen.fuer`,
  `anweisung.baue`, `anbieter/claude.py::bloecke`). Ändert sich das Wissen,
  bleibt der feste Teil zwischengespeichert.
- Die Oberfläche fragt den Server seltener ab (Agenten alle 2 s nur im
  Gespräch, Postfach am Arbeitsplatz gar nicht mehr im Takt, Stapel alle 25 s
  und sofort, wenn sich bei den Agenten etwas bewegt).

**Browser-Agent.** Mehrere Felder in einer Entscheidung (`fuelle`), Foto nur
bei Neuem, kürzere Pausen, erste Entscheidung gründlich, die Schritte danach
zügig; rund 2 s je Entscheidung. Er merkt sich je Website Unterseiten und
Wege (`erweiterung/erfahrung.py`, Tabelle 070), springt direkt auf bekannte
Unterseiten und kennt die Angaben der Person für Formulare. Die Aufgabe wird
am Anfang einmal geklärt, verhörte Namen stehen danach richtig. Prüfsatz:
19 von 19.

Nicht gemessen: das Tempo mit echtem Mikrofon nach der Änderung (das kann
nur ein Mensch am Gerät) und der Browser-Agent auf fremden Seiten.

## Neue Oberfläche (Entscheidung 045, 0.85.0)

Stand nach dem Umbau vom 02.12.2026, zuerst für den Mac:

- **Hell und warm**, Tannengrün und Koralle; Schalter für dunkel
  (`thema.ts`, Farbwerte in `stil.css`, Glas in `glas.css`).
- **Figuren:** Obtru und vier Agenten (`Figur.tsx`, `figur.css`).
- **Arbeitsplatz am Mac:** Obtru mit Gespräch in der Mitte, Ja-Stapel
  rechts, Agenten unten (`Arbeitsplatz.tsx`, `Stapel.tsx`, `Zentrale.tsx`,
  `GespraechAgenten.tsx`, `platz.css`). Das Gespräch ist auf „Heute“ immer
  da; auf anderen Seiten bleibt es als Fenster rechts.
- **Post und Meetings** sind eigene Seiten (`Postseite.tsx`).
- **Server:** Werkzeuge beim Nachsehen und das Schreiben eines Entwurfs
  sind Läufe der Agenten (`sprache/uebergabe.py::mit_agenten`,
  `post/schreiben.py`). Vom Inhalt einer Mail steht nichts im Lauf.

Am 02.12.2026 live mit dem echten Modell geprüft (0.85.2): „Schreib eine
Mail an …“ führt zu „Moment, …“, der Schreib-Agent springt sichtbar an und
meldet zurück. Dabei gefunden und behoben: Die erste getippte oder
angetippte Frage (auch „Briefing vorlesen“) ging nie an den Server.
Gesprächs-Prüfsatz danach: **23 von 26** (vorher 14 von 26). Zwei der drei
Fehler kamen von einem eigenen Testgespräch im selben Konto, das ins Wissen
gerutscht war; der Prüfsatz sollte künftig ohne das frühere Gespräch laufen.

Das Handy hat dieselben Bausteine untereinander (Figur, Satz zur Lage,
Ja-Stapel). Noch offen:
Aufgaben, Agenten, Gedächtnis, Anbindungen, Einstellungen, Admin im neuen
Aufbau; Klassen `.gold` umbenennen; `Kern.tsx` und `kernwirkung.ts` werden
nicht mehr benutzt und können weg; ein gezeichneter Ort als Hintergrund.

## Anbieter im Admin-Bereich (0.83.0)

Oben im Admin-Bereich steht je Anbieter, ob er arbeitet und was noch da ist:
Anthropic (KI-Modell), ElevenLabs (Stimme), Deepgram (Zuhören).
`server/anbieter/guthaben.py`, `GET /admin/anbieter`, `web/src/Anbieter.tsx`.

- ElevenLabs: übrige Zeichen im Monat. Deepgram: übriges Guthaben in Dollar.
- Anthropic bietet keine Abfrage des Restguthabens. Obtru erkennt nur „leer“
  oder „arbeitet“ über eine winzige Probe-Anfrage. Der genaue Betrag steht nur
  in der Anthropic-Konsole.
- Am 02.12.2026 live geprüft: alle drei Abfragen liefern echte Werte.

## Mehrere Postfächer (Entscheidung 044)

- **Fertig (0.80.0):** je Person mehrere Outlook- und Gmail-Postfächer, jedes
  mit Namen und Kennzeichen „privat“. Verbinden, benennen und trennen unter
  Anbindungen. Abruf über alle Postfächer; an Mails, Terminen und Entwürfen
  steht, woher sie kommen. Antworten gehen aus dem Postfach der Mail; bei
  einer neuen Mail wählt man es am Entwurf („Senden aus“).
- **Behoben:** Der Abruf der Termine löschte alle fünf Minuten alle
  Mail-Entwürfe der Person (seit dem ersten Bau).
- **Geprüft:** mit Tests und an den Seiten (Anbindungen, Heute) mit
  nachgestellten Postfächern. **Nicht geprüft:** ein echtes zweites Outlook
  oder Gmail anmelden; das muss Salem einmal tun.
- **Offen:** Postfach im Gespräch nennen; neue Termine in einen anderen
  Kalender als den des Hauptpostfachs.

## Gedächtnis (Entscheidung 037)

- **Baustein 5 fertig (0.76.0), mit Salems Antworten vom 01.12.:** höchstens
  zwei Rückfragen am Morgen; „lange nicht bestätigt“ heißt drei Monate;
  Obtru räumt **nichts ohne Rückfrage** auf, auch nicht im persönlichen
  Gedächtnis („bis wir es sehr gut können“).
  - Nachtlauf um 3 Uhr je Person (`gedaechtnis/pruefen.py`): Veraltetes
    findet das Programm; Doppeltes, Widersprüche und Abgelaufenes findet der
    Arbeitskopf, nur wenn sich am Vortag etwas geändert hat und sonntags.
  - Daraus entstehen nur Vorschläge (`gedaechtnis/aufraeumen.py`). Die Person
    entscheidet auf der Gedächtnis-Seite per Knopf; Firmenwissen entscheidet
    die Leitung. Abgelehntes kommt nicht wieder.
  - Morgens stehen bis zu zwei Fragen im Briefing. Im Gespräch stellt Obtru
    höchstens eine; die Antwort übernimmt das Lernen nach dem Gespräch.
  - Was sich ändert, bleibt unter „Früher“ und lässt sich mit „Wieder
    gültig“ zurückholen.
  - Chronik je Monat (`gedaechtnis/chronik.py`): am Monatsanfang aus den
    Kurzfassungen der Gespräche und den Änderungen im Gedächtnis; sichtbar
    und löschbar auf der Gedächtnis-Seite.
  - **Geprüft:** nur mit Tests und nachgestelltem KI-Modell, dazu ein Blick
    auf die Seite. Wie gut der Arbeitskopf Doppeltes und Widersprüche wirklich
    erkennt, ist nicht gemessen; das gehört in den Prüfsatz (Baustein 6).
  - **Bewusst noch nicht gebaut:** Einträge gegen den Wortlaut im Archiv
    prüfen und Dauerhaftes vor dem Löschen nach 12 Monaten übernehmen. Das
    Archiv gibt es seit November 2026, gelöscht wird frühestens im November
    2027. Zusammenführen und Widersprüche per Stimme gehen nur über die
    Knöpfe; per Stimme gehen „stimmt noch“ und „gilt nicht mehr“.
- **Baustein 6 fertig (0.77.0):** der Prüfsatz (`gedaechtnis/pruefsatz.py`,
  Fälle in `gedaechtnis/prueffaelle.toml`). Zwölf feste Fälle in fünf
  Gruppen: Abruf, Verknüpfen, Änderungen, Zeit, ehrliches „weiß ich nicht“.
  Jeder Fall lässt den Arbeitskopf aus Beispielgesprächen lernen (derselbe
  Auftrag wie im Betrieb), fragt den Gesprächskopf mit der echten Anweisung
  und lässt einen Schiedsrichter die Antwort prüfen. Das echte Gedächtnis
  bleibt unberührt; die Kosten zählen auf die Firma und stehen im Protokoll.
  Starten: Gedächtnis → Ich → „Prüfsatz“ (nur Leitung).
  - **Offen:** Salems 5 bis 10 eigene Fragen als weitere Fälle. Der
    Prüfsatz misst das Lernen und Antworten, nicht das nächtliche Aufräumen.
  - **Gemessen am echten Modell (01.12., Testfirma Süd, je Lauf etwa
    0,14 Dollar, 31 KI-Aufrufe):**
    - 0.77.0: 7 von 12. Drei Fälle hatte der Schiedsrichter zu Unrecht als
      falsch gewertet, zwei zeigten echte Fehler.
    - 0.78.0: 10 von 12. Behoben: Beim Ändern kann die Art wechseln (aus
      einer Idee wird ein Vorhaben); die Leitung kann Firmenwissen im
      Gespräch ändern statt nur ergänzen; der Schiedsrichter kennt das Gesagte.
    - 0.79.0: 12 von 12. Der Gesprächskopf bekommt jetzt bis zu acht
      Einträge „Früher, gilt nicht mehr“ und kann sagen, was vorher galt.
    - Jede Zahl ist ein einzelner Lauf. Die Modelle antworten nicht jedes
      Mal gleich; zwölf Fälle sind wenig. Mehr und härtere Fälle folgen.
  - **Regel ab jetzt:** vor und nach jedem Umbau am Gedächtnis oder an der
    Anweisung des Gesprächs den Prüfsatz laufen lassen und das Ergebnis hier
    eintragen.

## Chrome-Erweiterung (Entscheidung 043)

- **Scheibe 1 fertig (0.72.0):** Erweiterung im Ordner `chrome/`, Server-Teil
  `server/erweiterung`. Koppeln per Knopf unter Anbindungen, „Öffne Porsche“
  im Gespräch öffnet die Seite in der Tab-Gruppe „Obtru“. Ohne Erweiterung
  liegt ein Link im Gespräch. Ist Chrome zu, wartet der Auftrag bis 24 Stunden.
  In einem Test-Chrome von Ende zu Ende geprüft; in Salems echtem Chrome noch
  nicht.
- **Scheibe 2 fertig (0.73.0, Erweiterung 0.2.0):** Seite lesen. „Was steht
  da?“ im Gespräch liest den Obtru-Tab; Chrome fragt einmal je Website um
  Erlaubnis, am Symbol der Erweiterung lässt sie sich zurücknehmen. Der
  Arbeitskopf beantwortet die Frage aus dem Seitentext; der Text selbst kommt
  nicht ins Gespräch und wird nicht gespeichert. Auf der Karte unter
  Anbindungen gibt es „Lesen“ zur Probe. Im Test-Chrome geprüft: Frage,
  Ablehnen, Lesen. Nicht geprüft: Chromes eigene Rückfrage beim Erlauben und
  die Auswertung mit echtem KI-Modell; das braucht Salems Chrome.
- **Scheibe 3 fertig (0.74.0, Erweiterung 0.3.0):** nachsehen über mehrere
  Seiten. Steht die Antwort nicht auf der offenen Seite, folgt Obtru Links,
  klappt auf, blättert oder geht zurück, höchstens sechs Schritte, im Tempo
  eines Menschen. Erlaubt ist nur, was nichts verändert; das entscheidet die
  Erweiterung (`chrome/seite.js`), nicht die KI: Abmelden, Kaufen, Senden,
  Löschen, Anmelden und alles in Formularen ist gesperrt. Cookie-Fenster
  lehnt Obtru ab, zustimmen kann er nicht. Auf der Seite steht ein Schild
  „Obtru liest diese Seite“ mit Stopp-Knopf; jeder Lauf steht unter Agenten
  (Browser-Agent) und im Protokoll. Geprüft: die Regeln an einer Probe-Seite,
  alle Schritte in einem Test-Chrome, die Schleife mit nachgestelltem
  KI-Modell. Nicht geprüft: mit echtem KI-Modell auf echten Websites.
- **Scheibe 4 fertig (0.75.0, Erweiterung 0.4.0):** Aufgaben erledigen.
- **Scheibe 5 (0.86.0, Erweiterung 0.5.0, Entscheidung 046):** Debugger-Recht.
  Obtru sieht die Seite als Bildschirmfoto mit den Nummern der Stellen
  (`chrome/haende.js`, `lesen.py::hole(sehen=True)`), klickt und tippt echt,
  und sichert Seiten als PDF (`schritte.py::_sichere`, Tabelle 067,
  `dateien.py`, `GET /erweiterung/dateien`). Belege erscheinen unter „Heute“
  (`web/src/Belege.tsx`). Im Test-Chrome geprüft; auf Booking und HubSpot
  noch nicht. Muss neu geladen und im Store neu eingereicht werden.
- **Nachtrag (0.87.0, Erweiterung 0.6.0):** eingebettete Fenster, freie
  Textfelder, Auswahllisten mit Vorschlägen, Merkzettel und Wechsel zu einer
  genannten zweiten Website, offenen Tab übernehmen, Start über das Werkzeug
  `im_chrome_erledigen`, eigener Prüfsatz (`erweiterung/pruefsatz.py`,
  `POST /erweiterung/pruefsatz`, im Gedächtnis-Reiter neben den anderen).
  Live gemessen am 02.12.2026: **16 von 16**. Echter Durchlauf mit der
  Erweiterung 0.6.0 gegen den Live-Server (Feld ausfüllen, merken, Beleg
  sichern) lief durch. Auf fremden Seiten (Booking, HubSpot, LinkedIn) noch
  nicht ausprobiert: Das ist der nächste Test, und er liegt bei Salem.
- **Erweiterung 0.4.1 (0.85.3):** Aufgeklappte Menüs und Fenster stehen in der
  Liste der Stellen vorn, Menüeinträge gelten als Ansehen (Abmelden, Löschen,
  Kaufen bleiben gesperrt), 220 statt 150 Stellen. Nachsehen geht 15 statt 6
  Schritte. Anlass: Bei Booking öffnete Obtru das Kontomenü und kam nicht zu
  „Buchungen & Reisen“. Muss im Chrome neu geladen werden. Belege als PDF
  oder Bild kann die Erweiterung weiterhin nicht liefern.
  „Such mir auf Airbnb eine Wohnung in Hamburg“ im Gespräch, in der
  Seitenleiste von Chrome oder über die App. Obtru zeigt seinen Plan und
  holt ein Ja, füllt Felder aus, und holt vor allem, was etwas abschickt
  oder verändert, wieder ein Ja (`server/erweiterung/regeln.py`). Bis zu 40
  Schritte, nach 20 fragt er, ob er weitermachen soll. Fehlt eine Angabe,
  fragt er; Anmelden, Passwörter, Codes und Bezahlen übergibt er der Person.
  Passwort- und Kartenfelder liest und füllt die Erweiterung nie. Je Website
  kann die Person „nicht mehr fragen“ wählen; Heikles (kaufen, bezahlen,
  senden, löschen, anmelden …) braucht trotzdem immer ein Ja.
- **Seitenleiste:** Plan, Schritte, Rückfragen, Ergebnis, Anhalten und ein
  Feld für neue Aufgaben. Ein Ja gibt es nur in der Leiste, im Fenster am
  Symbol, in der App oder im Gespräch, nie in der Website selbst (die könnte
  die Frage verdecken). Im Gespräch zählt ein Ja nur, wenn die Person es
  selbst eben gesagt hat.
- **Sehen:** Statt eines Bildschirmfotos bekommt der Arbeitskopf den Aufbau
  der Seite: jede Stelle mit Art, Beschriftung und wo sie sitzt (Kopf,
  Navigation, Fenster im Vordergrund, unter welcher Überschrift), dazu die
  Bildbeschreibungen. Ein echtes Bildschirmfoto verlangt in Chrome das Recht
  „alle Websites lesen“ oder den Debugger; beides widerspricht der Erlaubnis
  je Website. **Offen, Salem entscheidet:** ob Obtru dieses breite Recht als
  freiwillige Zusatzstufe bekommen soll.
- **Geprüft:** Regeln und Ausfüllen an einer Probe-Seite; eine ganze Aufgabe
  im Test-Chrome mit Seitenleiste (Plan, Ausfüllen, Ja, Nein, Rückfrage,
  Ergebnis) mit nachgestelltem KI-Modell. **Nicht geprüft:** mit echtem
  KI-Modell auf echten Websites, das Öffnen der Seitenleiste in Salems Chrome,
  Sprache von Ende zu Ende.
- **Als Nächstes:** Alltagstest durch Salem; danach eigene Systeme
  kennenlernen (Scheibe 5), mehrere Tabs, gespeicherte Abläufe.
- **Store:** Die eingereichte Fassung ist 0.1.0. Für alles Weitere muss
  0.4.0 neu eingereicht werden (neue Rechte: „scripting“, „sidePanel“ und
  das Lesen einzelner Websites auf Nachfrage).
- **Salem:** im Chrome-Store als Entwickler registrieren; eigene Domain für
  Obtru entscheiden (die Erweiterung ist an die Adresse gebunden);
  Datenschutzerklärung.

## Vermarktung (besprochen am 30.11.2026, nicht entschieden)

Salem testet nur im Direktvertrieb und sieht dort selbst nicht den größten
Nutzen. Drei Richtungen stehen im Raum:
1. Angebote aus Lieferantenlisten an einen Kundenstamm (der Weg der
   Händler-Angebote; der einzige echte Beleg von außen, seit 031 eingefroren).
2. Büro-Assistenz für Inhaber kleiner Firmen, per Sprache (dort ist Obtru am
   weitesten und dorthin zeigen Salems Wünsche; größter Wettbewerb).
3. Direktvertrieb, aber am Geld: Provisions-, Reklamations- und Negativlisten
   gegen das CRM prüfen (Vermutung, nicht bestätigt).
Vorschlag: zwei Wochen testen statt entscheiden (bisherige Nutzer fragen,
eigene Nutzung ehrlich ansehen, je Richtung fünf Gespräche mit Vorführung).
Absicherung, Chrome-Erweiterung und geführte Einrichtung braucht jede Richtung.

## Fertig seit der Fokus-Entscheidung 031

Aussprache, Design, Briefing, Mitteilungen, Termine (Outlook, Google,
ICS-Datei), Gedächtnis Bausteine 1–4 (Zeit und Herkunft, Lernen aus
Korrekturen, Gesprächsarchiv, Karten für Menschen), Websuche und
Marktpreis-Vergleich (038), Testfirma übergeben (039), Agenten anhalten (040).

## Offene Punkte, die nicht vergessen werden dürfen

**Sicherheit (vor weiteren echten Kunden, Schritt 7)**
- Admin-Seite: Anmeldung mit Passwort gebaut (0.71.0, Entscheidung 005,
  Einrichtung in `docs/coolify.md`).
- Die Testkonten-Knöpfe geben Zugang zu Testfirmen. Omars Daten liegen in der
  übergebenen Firma; prüfen, dass die Übergabe gemacht wurde.

**Omar / 2trde**
- Testfirma Autohandel an Omar übergeben (Admin-Seite, Entscheidung 039),
  falls noch nicht geschehen.
- Nach dem Versand-Stopp am 30.11.: In Omars Gmail prüfen, wie viele Mails an
  Händler wirklich rausgingen; der Rest liegt als Entwurf.
- mobile.de Händler-Schnittstelle, sobald 2trde einen Händlerzugang hat (038).

**Lead-Recherche (041)**
- Testfragen mit bekannten Antworten für den Prüfsatz (Obtru schlägt vor,
  Salem prüft), vor Schritt 2 fertig.
- CloudTalk mit echtem Konto testen (Tarif „Essential“ nötig). Anwalt vor
  echten Kunden; danach Handynummern-Test (200–500 Kontakte) und erst dann
  einschalten.
- Kostenschätzung der Stufen am ersten echten Lauf prüfen.

**Anbindungen und Browser (besprochen am 30.11., steht in `docs/konzept.md` unter „Ideen für später“; kommt nach dem Gedächtnis)**
- Branch `stealth-browser` (Browser-Tarnung, Wohnungs-Proxy) ist **nicht**
  gemergt: Er widerspricht den Entscheidungen 022, 023 und 038. Stattdessen
  geplant: „Obtru im eigenen Chrome“ (Erweiterung, eigener Tab, Aufträge
  warten, bis Chrome offen ist). Salem will das modern und einfach.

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

## 0.93.0: Lehren aus den Gesprächen vom 03.12.2026

- Browser-Agent: Ansehen und Öffnen ohne Ja, Ja nur vor Senden/Ändern/Anfordern; nur ein klares Nein zählt als Nein;
  Klick ohne Wirkung wird erkannt; Anleitung der Person geht vor; „alle“ heißt alle; Druckdialog → Seite sichern.
  Drei neue Fälle im Browser-Prüfsatz (22). Erweiterung 0.6.3.
- Gespräch: Kündigt Obtru etwas an, ohne es zu tun, übergibt das Programm selbst an den Agenten.
- Testphase: breitere Erkennung von Rückmeldungen; Gespräche von Testphase-Konten über die Admin-Seite nachlesbar,
  jedes Nachlesen im Protokoll.
- Offen: auf echten Seiten (Booking, HubSpot) noch nicht nachgemessen.

## 0.94.0: Etappe 0 der Vertriebs-Richtung (04.12.2026)

Richtung (Entscheidung von Salem, 04.12.): Obtru bleibt technisch breit, der erste richtig fertige Fall ist „nach dem
Termin oder Anruf sprechen, danach steht alles im CRM“, für kleine B2B-Vertriebsteams mit HubSpot, eher Innendienst.
Etappen: 0 Aufräumen, 1 HubSpot über die Schnittstelle (einmal pro Firma, Freigabe per Stimme genügt, Karte immer),
2 Besuchsbericht mit festen Feldern und Kundenabgleich, 3 Anrufe direkt in Obtru aufnehmen mit Auswertung/Coaching
(statt Sprachnotiz), 4 Team-Auswertung im Briefing. Nicht jetzt: SAP, Salesforce, SSO, weitere CRMs, Leads.

Etappe 0, gebaut: ehrliches Selbstbild beim Postfach, Suche ohne Ja, Zwischenruf ergänzt die laufende Aufgabe,
Post-Agent widerspricht dem Browser-Agenten nicht. Browser-Prüfsatz 23 Fälle. Erweiterung 0.6.4.
Offen aus Etappe 0: Admin-Passwort (Salem setzt es bewusst noch nicht; Pflicht vor dem ersten Testkunden).

## 0.96.0: Browser-Agent als durchgehender Lauf, für die Testphase AN (Entscheidung 048, 04.12.2026)

Neben der alten Schleife (`schritte.erledige_alt`) steht der durchgehende Lauf (`durchlauf.py`, Handgriffe in
`handgriffe.py`, Modell über `anbieter/agentenkopf.py`). `schritte.erledige` ist der Eingang und wählt den Weg:
neu nur, wenn `durchlauf.EINGESCHALTET` und das Konto in der Testphase ist. Alle anderen Konten: alte Schleife.
Zurück für alle: `EINGESCHALTET = False`.

Messen: `POST /erweiterung/ablaufprobe?weg=neu|alt`, Ergebnis unter `GET /erweiterung/ablaufprobe/stand` (Leitung,
ohne verbundenen Chrome; zählt auf das Kontingent der Firma). Nachgestellte Websites: `probeablaeufe.toml`.

Messung am 04.12. (vier Abläufe, Testfirma Süd, live): alt 4 von 4, 0,32 $, 72 s, 31 Aufrufe. Neu im ersten Lauf
3 von 4 (bei einer Buchung nicht in den Eintrag geschaut; Anweisung nachgeschärft), danach dreimal 4 von 4,
0,07 bis 0,09 $, 44 bis 52 s. Also: auf den nachgestellten Seiten gleich gut, aber rund viermal billiger und
schneller. Die nachgestellten Seiten sind einfacher als das echte Booking; ob der neue Weg dort sichtbar besser
ist, zeigt erst Salems Versuch. Ist er es nicht, bleibt der alte (Abmachung). Am echten Chrome ist der neue Weg
noch nicht gelaufen (Bildschirmfotos, sehr lange Seiten, Kostengrenze 1,50 $ je Aufgabe).

## 0.97.0: Etappe 3, Scheibe 1 – Anrufe auswerten, Server (Entscheidung 049, 04.12.2026)

Salem hat Etappe 3 vorgezogen („mach erstmal Etappe 3 vollständig“). Reihenfolge der Scheiben:
1. **Server (fertig):** Art `anruf` in den Meetings, Bereich `server/anrufe` mit Auswertung, Kennzahlen,
   geprüften Zitaten, Adressen `/anrufe`, Probe `POST /anrufe/probe` (nur Test-Umgebung).
2. **App (fertig, 0.98.0):** Seite „Anrufe“ (Seitenleiste und Handy), Aufnahme starten erst nach dem Haken zur
   Einwilligung, Seite mit der Auswertung (`Anruf.tsx`), Folgeschritte führen zur Freigabe des Meetings.
   Probe live am 04.12.: 4 von 4 Beispiel-Anrufen. Mit einem echten Telefonat noch nicht geprüft.
3. **Folgeschritte (fertig, 0.99.0, Entscheidung 050):** Termin mit Uhrzeit wird Termin-Vorschlag, zugesagte Mail
   wird Entwurf (`server/anrufe/folgen.py`), beides wartet auf das Ja; nichts doppelt beim erneuten Auswerten.
4. **Zwei getrennte Kanäle (fertig, 0.99.0):** Beim Weg „Telefonanlage im Browser“ Mikrofon links, Tab rechts;
   der Mikrofon-Kanal trägt den Namen der Person, der Verkäufer ist damit sicher.
5. **Übersicht für die Leitung (fertig, 0.99.0, vorgezogen aus Etappe 4):** Seite „Anrufe im Team“,
   `GET /anrufe/team`, Zahlen und errechnete Schwächen je Person ab drei Anrufen, Folgeaufgaben (Herkunft
   `anruf`), kein Wortlaut, kein Coaching-Text, kein Ranking. Hinweis dazu steht bei jedem auf der Seite „Anrufe“.
Offen: rechtliche Prüfung (Aufnahme und Auswertung für die Leitung); echtes Telefonat über Aircall/CloudTalk im
Tab (Omar nutzt beide) noch nicht geprüft, auch nicht der Zwei-Kanal-Weg; direkte Anbindung an Aircall/CloudTalk
(Aufnahmen von dort holen) ist der nächste große Schritt; Anruf im Gespräch ansprechbar („wie war mein letzter
Anruf“) fehlt noch. Als Nächstes laut Salem: Post zeigt wichtige Mails nicht (Testfirma Nord) – Ursache suchen,
dann Vorschlag „alle Mails zeigen, Firma markiert wichtig/unwichtig, Obtru lernt“.

## 0.99.1: Gespräch vom 06.12.2026 (Testfirma Nord, „CRM, Recruiting, Akquise“)

Obtru sagte erst, er könne im CRM nicht klicken, kündigte dann zweimal „Ich schaue im CRM nach“ an und tat nichts, und
schob es am Ende auf die Chrome-Erweiterung. Ursachen und Korrekturen:
- Das Nachsehen im Portal startete nur bei der Wortfolge „Schaue ich im … nach“. Jetzt auch bei „Ich schaue/sehe (gleich)
  im … nach“ (`portale/gespraech.py`).
- Kündigt der gründliche Kopf (Übergabe) das Nachsehen im Portal an, wird es jetzt wirklich gestartet
  (`portale.nach_dem_nachsehen`, eingehängt in `sprache/wege.py`).
- Im Wissen steht jetzt klar: Im verbundenen Portal liest Obtru auch Reiter und Unterseiten, ohne Chrome-Erweiterung;
  ändern kann er dort nichts.
- Bei Sätzen ohne Sinn („Regelstrich capito“) nie „Notiert“, sondern nachfragen.
- Zwei neue Fälle im Prüfsatz fürs Gespräch (CRM-Unterseite, Hörfehler).

## 0.99.2: Gesprächsseite übersichtlicher

- Der Wortwechsel steht jetzt linksbündig und klar getrennt: was die Person gesagt hat, rechts in einer Blase, Obtrus Antwort links
  mit Strich und Kennzeichen. Frühere Wechsel klein, der laufende groß wie bisher (`web/src/Wortwechsel.tsx`).
- Was die Agenten erledigt haben, steht darunter als eigene Liste „Erledigt“ mit Trennlinie, nicht mehr mittig zwischen den Worten.
- Offen aus demselben Bildschirmfoto (noch nicht behoben): englisches Wort im Mailentwurf, Obtru kennt den Text seines eigenen
  Entwurfs im Gespräch nicht, doppelte Entwürfe.

## 0.100.0: Signatur aus dem Postfach, geplantes Senden, Entwürfe im Gespräch

- **Signatur (Entscheidung 051):** Obtru liest die Signatur je Postfach aus den eigenen gesendeten Mails ab (Outlook und Gmail),
  samt Logo, Farben und Links. Unter Anbindungen ansehen, mit „Ja, so anhängen“ bestätigen, ausschalten oder neu ablesen. Mit
  bestätigter Signatur gehen Mails gestaltet hinaus. `server/post/signatur.py`, `signaturen.py`, `wege_signatur.py`,
  Tabelle `post_signaturen`, `web/src/Signaturen.tsx`. Neu in `server/requirements.txt`: beautifulsoup4.
  Noch nicht mit einem echten Postfach geprüft, vor allem das Logo in einer Outlook-Antwort.
- **Geplantes Senden (Entscheidung 052):** „Später senden“ in der Mail-Karte, Ja mit Zeitpunkt, „Doch nicht senden“.
  `server/post/geplant.py`, Spalte `post_entwuerfe.senden_am`, Hintergrundlauf „geplante_mails“. Der Taktgeber schaut jetzt
  jede Minute (vorher alle fünf). Im Gespräch lässt sich noch nicht planen.
- **Entwürfe im Gespräch:** Obtru kennt den Text seiner offenen Entwürfe (`ueberblick.entwuerfe_text`). Ein neuer Entwurf an
  denselben Empfänger ersetzt den bisherigen. Neues Werkzeug `mail_entwurf_verwerfen`. Der Schreib-Auftrag verlangt durchgehend
  eine Sprache (ein englisches Wort stand mitten in einem deutschen Entwurf).
- Offen: die neuen Sätze im Prüfsatz gegen das echte Modell laufen lassen; Signatur und geplantes Senden mit echtem Postfach testen.
