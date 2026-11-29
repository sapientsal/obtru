# 035 Mitteilungen aufs Handy und das Briefing zum Antippen

**Stand:** 29.11.2026 · Schritt 4 aus Entscheidung 031 · 0.54.0

## Mitteilungen

- Obtru meldet sich von selbst über **Web-Push**, also ohne App im App Store.
  Das geht auf Android und am Rechner im Browser. Am iPhone geht es nur, wenn
  Obtru auf dem Home-Bildschirm liegt (Apple-Vorgabe seit iOS 16.4). Die
  Einstellungen erklären das.
- Der Versand steht in `server/anbieter/webpush.py` (RFC 8291 und 8292, mit
  `cryptography`, ohne neue Bibliothek). Der Push-Dienst sieht nur
  verschlüsselte Bytes.
- Das Schlüsselpaar des Servers (VAPID) entsteht beim ersten Gebrauch von
  selbst. Der private Teil liegt nur verschlossen mit dem Tresor in der
  Datenbank (Tabelle `push_schluessel`, Ausnahme ohne Firmenkennung). In der
  Umgebung muss dafür nichts eingetragen werden.
- **Branchenübergreifend:** Das Modul `server/mitteilungen` kennt nur vier
  Arten: `briefing`, `braucht_dich`, `antworten`, `fehler`. Jeder Bereich
  meldet seine Ereignisse über `mitteilungen.melde(...)`. Heute melden:
  - das Briefing am Morgen,
  - ein fertiges Meeting-Ergebnis,
  - bereitliegende Mails an Händler,
  - Interesse oder Fragen von Händlern,
  - gescheiterte Läufe der Agenten.
- **Regeln im Programm, nicht in der KI:**
  - Ausgeschaltete Arten bleiben still.
  - Ruhezeit 21 bis 7 Uhr.
  - Höchstens 6 Mitteilungen in einer Stunde.
  - Dasselbe Ereignis kommt nie zweimal.
  - Eine Mitteilung ist nur ein kurzer Hinweis ohne Mail-Inhalte.
  - Alles wird festgehalten und steht unter „Zuletzt gemeldet“.
- Ein Tipp auf die Mitteilung öffnet Obtru an der passenden Stelle (`ziel`).

## Briefing zum Antippen

Ein langer Textblock lässt sich am Handy schlecht überfliegen. Das Briefing
hat jetzt:
- eine **Kopfzeile** mit höchstens zehn Wörtern (von der KI, ohne KI aus der
  Zahl der Punkte),
- **Vorlesen** mit der ungefähren Dauer,
- die **Punkte als Zeilen**: erst was zu tun ist, dann was gut zu wissen ist.
  Jede Zeile führt per Tippen in ihren Bereich, denn jede Quelle meldet ihr
  Ziel mit.

Der vollständige Text bleibt zum Vorlesen und unter „Als Text lesen“.
Die Kopfzeile ist auch der Inhalt der Mitteilung am Morgen.

## Noch nicht

- Glocke in der Seitenleiste mit den letzten Mitteilungen.
- Eigene Ruhezeit wählen: Der Server kann es schon, die Oberfläche noch nicht.
