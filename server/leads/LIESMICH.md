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

Noch nicht gebaut: Kontakt-Recherche je Firma, Anrufliste, Briefing und
Fristen, Sperrliste, Prüfsatz.
