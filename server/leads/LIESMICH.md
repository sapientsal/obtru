# Leads

Lead-Recherche und Anrufliste (Entscheidung 041). Gebaut wird in Schritten.

**Schritt 1 (fertig): Recherche-Auftrag und Suchplan.** Die Person sagt, was
sie sucht. Der Arbeitskopf schlägt Auftrag und Suchplan vor (`auftrag.py`),
das Programm setzt die festen Grenzen durch (`quellen.py`: erlaubte
Quellenarten, gesperrte Seiten, Stufen, nur Deutschland). Der Plan wartet als
Entwurf auf das Ja der Person (`gespraech.py`, `wege.py`). Das Produktprofil
der Firma (`lead_profile`) füllt sich dabei und gilt für alle weiteren Aufträge.

Noch nicht gebaut: Signal-Finder, Kontakt-Recherche, Anrufliste.
