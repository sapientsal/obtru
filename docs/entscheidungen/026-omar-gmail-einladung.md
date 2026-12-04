# 026 Händler-Angebote: eigenes Konto per Einladung, Gmail mit App-Passwort

**Entschieden (28.11.2026, Salem):** Die Händler-Angebote sind für Salems
Partner, der als Vertriebspartner von 2trde arbeitet. Er bekommt die
Wagenlisten von 2trde, die Händler stehen im HubSpot von 2trde, gesendet wird
aus seinem Firmen-Gmail bei 2trde.

- **Eigenes Konto per Einladung:** Das Postfach gehört einer fremden Firma.
  Darum kein Demo-Konto (über die offene Demo-Anmeldung könnte sonst jeder
  darin lesen und senden), sondern eine eigene Testfirma mit echtem Konto. Der
  Admin erstellt auf der Admin-Seite eine Einladung; der Link gilt drei Tage
  und einmal; die Person legt ihr Passwort selbst fest, niemand sonst kennt es.
  Solche Konten stehen nicht in der Liste der Testkonten.
- **Gmail mit App-Passwort:** lesen über IMAP, senden über den Gmail-
  Postausgang. Die Person legt das App-Passwort in ihrem Google-Konto an
  (dafür musste die Bestätigung in zwei Schritten eingeschaltet werden) und
  kann es dort jederzeit löschen. Obtru speichert es verschlüsselt, zeigt es
  nie wieder an und schreibt es nie ins Protokoll. Gelesen wird ohne Mails
  als gelesen zu markieren. Gesendet wird nur nach Freigabe; zum Prüfen gibt
  es eine Probe-Mail an die eigene Adresse.
- **„Mit Google verbinden“** (OAuth) kommt später für alle Kunden; Lesen
  braucht dafür eine Prüfung durch Google mit jährlicher Sicherheitsbewertung.
- **2trde sollte zustimmen**, dass ihr Postfach, ihr HubSpot und ihre Listen
  über Obtru verarbeitet werden.

**Nachtrag (28.11.2026):** Auf Salems Wunsch zuerst ohne Passwort: eine
Testfirma „Testfirma Autohandel“ mit Testzugängen wie die anderen, direkt
anklickbar. Hinweis an Salem: Solange die Demo-Anmeldung offen ist, kann
damit jeder, der die Adresse kennt, in ein dort verbundenes Gmail schauen und
senden. Vor echten Händler-Mails auf ein Konto mit Passwort umstellen (die
Einladung ist dafür schon gebaut).

**Nachtrag (28.11.2026): Angebotslisten (Schritt 3).** Eigenes Modul
`angebote`. Die Listen kommen meist als Excel-Anhang von 2trde, manchmal nur
als Google-Tabelle; dann lädt man sie als Excel hoch. Obtru holt stündlich
(und mit „Jetzt in Gmail abrufen“) Anhänge (.xlsx, .csv) nur vom eingestellten
Absender, liest die Liste mit beliebigem Aufbau (Kopfzeile wird gesucht,
Spalten auf Deutsch und Englisch erkannt, einzelne Fahrzeuge oder Posten mit
Stückzahl) und fasst sie zusammen. Die Originaldatei bleibt gespeichert, weil
sie später als Anhang an die Händler geht. Die echten Listen kommen nicht ins
Repository; die Tests nutzen gleich aufgebaute Listen mit erfundenen Werten.

**Nachtrag (28.11.2026): HubSpot als Portal (Schritt 4a).** Anmeldung mit
E-Mail und Passwort über das begleitete Einloggen, die Login-Seite ist schon
eingetragen. Fragt ein Portal nach einem Bestätigungscode, gibt die Person ihn
in der Live-Ansicht ein (bisher brach Obtru dort ab). Die Liste der Knöpfe,
die Obtru beim Lesen nie anklickt, hat englische Wörter dazubekommen (Create,
Send, Merge, Assign, Archive, Edit, Export, Import …), weil HubSpot oft
englisch ist. Später soll ein API-Schlüssel von 2trde den Browser ersetzen.

**Nachtrag (0.31.1).** Der Server-Anbieter sperrt offenbar den Gmail-Anschluss
465. Obtru nimmt dann den zweiten offiziellen Anschluss 587 und verschlüsselt
dort per STARTTLS, bevor das App-Passwort übertragen wird. Beim HubSpot-Login
lehnt Obtru einen Cookie-Hinweis ab (die datensparsame Wahl) und wählt nach der
E-Mail „Mit Passwort anmelden“; „Passwort vergessen“ und Ähnliches fasst es
nie an. Findet Obtru keinen Passwort-Weg, öffnet sich die Live-Ansicht, statt
abzubrechen.

**Nachtrag (0.31.2).** HubSpot hält den Server für ein neues Gerät und schickt
einen einmaligen Anmeldelink per Mail. Der muss im Browser von Obtru geöffnet
werden, nicht auf dem Handy. Die Person kopiert ihn in das Eintipp-Feld der
Live-Ansicht. Obtru öffnet ihn nur, wenn er zur Domain des Portals gehört,
und hält ihn nicht fest. Später soll Obtru den Link selbst aus dem verbundenen
Postfach holen dürfen.

**Nachtrag (0.31.3).** Nach dem Login über einen Einmal-Link taugt die Seite
direkt danach nicht als Startpunkt. Bei HubSpot beginnt Obtru deshalb immer
auf app.hubspot.com. Das Kennenlernen hat jetzt eine feste Zeitgrenze, und
bleibt es hängen, zeigt Obtru ein Bild davon, wo.

**Nachtrag (0.32.0).** Hat jemand mehrere HubSpot-Konten, landet Obtru auf
der Kontoauswahl und klickt dort bewusst nichts an. Stattdessen kann man in
der Portal-Karte eine eigene Startseite eintragen, etwa die Deal-Ansicht
„buyown Omar“. Sie muss zur Domain des Portals gehören, gilt immer als
wichtig und wird damit stündlich gelesen.

**Nachtrag (0.33.0).** Das 2trde-Konto in HubSpot verlangt zusätzlich eine
Anmeldung beim Identitätsanbieter von 2trde (vermutlich Google). Ist eine
Startseite eingetragen, öffnet Obtru sie direkt nach dem HubSpot-Login; wird
es dabei weitergeleitet, macht die Person diese Anmeldung in der Live-Ansicht
selbst. Obtru tarnt sich dabei nicht. Gespeichert wird danach nur, was zum
Portal gehört: Die Anmeldung bei Google behält Obtru nicht, sonst läge in
Obtru ein Schlüssel zu Omars ganzem Google-Konto. Lässt Google den Browser
nicht zu, bleibt als Ausweg der Export der Ansicht aus HubSpot oder ein
API-Schlüssel von 2trde.

**Nachtrag (0.34.0).** Die linke Leiste von HubSpot hat nur Symbole, darum
fand Obtru beim Kennenlernen nur Berichte. Ein Portal kann jetzt Seiten
mitbringen, die Obtru immer liest; bei HubSpot die Deals- und die
Kontaktliste. Die Kontonummer (etwa 7986410) liest Obtru aus den Adressen ab.
Von dort findet es die gespeicherten Ansichten wie „Buynow – Omar“ als Reiter.
