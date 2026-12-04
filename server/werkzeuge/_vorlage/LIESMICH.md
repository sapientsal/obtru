# Vorlage für ein neues Werkzeug

So entsteht ein neues Werkzeug:

1. Diesen Ordner kopieren, z. B. nach `server/werkzeuge/mail/`.
2. Den Testordner `tests/werkzeuge/_vorlage/` genauso kopieren.
3. In `werkzeug.py` anpassen:
   - `name`: eindeutig, Kleinbuchstaben, z. B. `mail_senden`
   - `beschreibung`: ein Satz, was es kann
   - `art`: `lesen`, `entwerfen` oder `ausfuehren`
   - `braucht_freigabe`: bei `ausfuehren` immer `True`
   - `ausfuehren`: die eigentliche Arbeit
   - `titel`: ein Satz für den Menschen, der freigibt
4. `tuer.py` bleibt, wie sie ist (nur den Ordnernamen im Import anpassen).

Regeln: Ein Werkzeug benutzt nur `server.werkzeuge.tuer` und die Türen von
Kern und Anbietern. Es greift nie in ein anderes Werkzeug. Es wird nie
direkt aufgerufen, sondern immer über `server.werkzeuge.tuer.rufe_auf`.
Protokoll und Freigabe passieren dort von selbst.
