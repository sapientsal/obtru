# Obtru für Chrome

Die Chrome-Erweiterung von Obtru (Entscheidung 043). Sie arbeitet im echten
Browser der Person, in einer eigenen Tab-Gruppe „Obtru“. Der Server-Teil
liegt in `server/erweiterung`.

**Scheibe 1 (fertig):** koppeln ohne Abtippen und Seiten öffnen. Die
Erweiterung liest noch keine Seiten und verlangt dafür auch kein Recht.

## Dateien

- `manifest.json`: Rechte (Tabs, Tab-Gruppen, Speicher, Wecker) und die zwei
  Adressen, mit denen die Erweiterung spricht.
- `einstellung.js`: Adresse des Servers und der App.
- `hintergrund.js`: hält die Verbindung zu Obtru, öffnet Seiten.
- `bruecke.js`: läuft nur auf der Obtru-App und reicht den Koppel-Code weiter.
- `fenster.html`, `fenster.js`: das kleine Fenster am Symbol.

## Von Hand laden (zum Testen)

1. In Chrome `chrome://extensions` öffnen.
2. Oben rechts „Entwicklermodus“ einschalten.
3. „Entpackte Erweiterung laden“ und diesen Ordner wählen.
4. In Obtru unter Anbindungen auf „Chrome verbinden“ tippen.

## Bei einer neuen Adresse von Obtru

`einstellung.js` und die Adressen in `manifest.json` anpassen, die Version
erhöhen und neu laden (im Chrome-Store: neue Version einreichen).
