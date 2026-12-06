# mitteilungen

Obtru meldet sich von selbst auf Handy und Rechner (Web-Push, Entscheidung 035).

- `melden.py`: `melde(konto, art, titel, text, ziel, kennung)`. Arten: briefing,
  braucht_dich, antworten, fehler. Ausgeschaltete Arten und die Ruhezeit bleiben
  still, mehr als 6 in einer Stunde wird gedrosselt, dieselbe `kennung` kommt nie
  zweimal. Wirft nie.
- `schluessel.py`: das VAPID-Schlüsselpaar des Servers, entsteht beim ersten
  Gebrauch, privat nur verschlossen (Tresor).
- `ablage.py`: Geräte (Abos), Einstellungen, gemeldete Mitteilungen (30 Tage).
- `wege.py`: `GET /mitteilungen`, `POST /mitteilungen/abo`, `POST /mitteilungen/abo/weg`,
  `PUT /mitteilungen/einstellungen`, `POST /mitteilungen/probe`.

Der Versand selbst steht in `server/anbieter/webpush.py`.
