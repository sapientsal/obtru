# portale

Portale ohne offene Schnittstelle, zum Beispiel Accountable und das eigene
CRM: begleitetes Einloggen und Lesen über einen Browser auf dem Server
(Etappe 5, Scheibe 1, Entscheidung 022).

- `browser.py`: der abgeschottete Browser, der nur das Portal öffnen darf.
- `anmelden.py`: Einloggen. Das Passwort wird nie gespeichert.
- `lesen.py`: eine Frage beantworten, indem Obtru Verweisen folgt und liest.
- `ablage.py`: Fragen und die gelernten Seiten (die Karte).
- `ablauf.py`: Verbinden, Fragen im Hintergrund, Abmelden.

Lesen heißt: nur Verweisen und Reitern folgen. Kein Knopf, kein Formular,
nichts wird gespeichert. Schreiben kommt mit Scheibe 2, immer nach dem Ja.
