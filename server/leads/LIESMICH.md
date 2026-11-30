# Leads

Lead-Recherche und Anrufliste (Entscheidung 041). Gebaut wird in Schritten.

**Schritt 1: Recherche-Auftrag und Suchplan.** Die Person sagt, was sie sucht.
Der Arbeitskopf schlägt Auftrag und Suchplan vor (`auftrag.py`), das Programm
setzt die festen Grenzen durch (`quellen.py`: erlaubte Quellenarten, gesperrte
Seiten, Stufen, nur Deutschland). Der Plan wartet als Entwurf auf das Ja der
Person (`gespraech.py`, `wege.py`). Das Produktprofil der Firma
(`lead_profile`) füllt sich dabei und gilt für alle weiteren Aufträge.

**Schritt 2: Signal-Finder.** Mit dem Ja startet der Recherche-Agent
(`lauf.py`): Die Stellen des Plans werden gleichzeitig durchsucht, in der
Stufe „gründlich“ folgen Lückenrunden. Ein Sucher (`finder.py`) lässt die KI
suchen und Funde melden; das Programm verwirft gesperrte Quellen und zu alte
Signale und prüft jedes Zitat, indem es die Seite selbst nachliest
(`anbieter/seiten.py`, ehrlicher Name, robots.txt). Funde (`funde.py`) werden
zusammengeführt; die Stufe rechnet das Programm: belegt (zwei geprüfte
Seiten), einfach, vermutet. Nach 30 Tagen werden Funde gelöscht. Es läuft
immer nur eine Recherche je Person; sie lässt sich stoppen (040).

**Schritt 3: Kontakt-Recherche je Firma** (`kontakt.py`, Lauf in `lauf.py`).
Zentrale, bis zu drei zuständige Personen und ein Gesprächseinstieg, nur aus
dem, was die Firma selbst veröffentlicht. Das Programm prüft Name, Nummer und
E-Mail gegen die gelesene Seite. Ein Name, der dort fehlt, wird verworfen.
Eine abgeleitete E-Mail ist „vermutet“ und wird nie automatisch benutzt.

**Schritt 4: Anrufliste** (`anrufe.py`, `anrufgespraech.py`). Die Person ruft
selbst an (Antippen). Ergebnis per Tipp oder Sprache („Ich trage das
Anrufergebnis ein.“), daraus die Wiedervorlage. Höchstens 6 Versuche in 14
Tagen. „Nicht mehr anrufen“ setzt die Firma auf die Sperrliste, die für alle
Personen dieser Firma gilt (`lead_sperren`), auch für künftige Recherchen.
Löschen: ohne Anruf nach 30 Tagen, nach „kein Interesse“ oder Sperre 90 Tage
nach dem letzten Anruf. Kontaktdaten älter als 90 Tage werden zum Prüfen
markiert. Die Karten unter Gedächtnis → Menschen zeigen live, was die
Anrufliste weiß.

**Schritt 5: Briefing und Fristen** (`briefing.py`). Der Finder liest Fristen
mit (etwa Ende der Vorvermarktung). Im Briefing: wer heute dran ist, Fristen
der nächsten 14 Tage, neue Funde. Aufs Handy: 7 Tage und 1 Tag vor einer Frist.
