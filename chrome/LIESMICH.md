# Obtru für Chrome

Die Chrome-Erweiterung von Obtru (Entscheidung 043). Sie arbeitet im echten
Browser der Person, in einer eigenen Tab-Gruppe „Obtru“. Der Server-Teil
liegt in `server/erweiterung`.

**Scheibe 1 (fertig):** koppeln ohne Abtippen und Seiten öffnen.

**Scheibe 2 (fertig):** Seiten lesen. Nur der Tab, den Obtru selbst geöffnet
hat, nur der sichtbare Text, und nur auf Websites, die die Person erlaubt
hat. Chrome fragt einmal je Website; am Symbol der Erweiterung lässt sich
jede Erlaubnis zurücknehmen. Bei der Installation verlangt die Erweiterung
kein Leserecht.

**Scheibe 3 (fertig):** nachsehen über mehrere Seiten: Links folgen,
aufklappen, blättern, zurück. Nur was nichts verändert; die Regeln stehen in
`seite.js`. Auf der Seite zeigt ein Schild mit Stopp-Knopf, dass Obtru dort
arbeitet.

**Scheibe 4 (fertig):** Aufgaben erledigen: Felder ausfüllen, abschicken
nach dem Ja der Person, Rückfragen, Übergabe bei Anmeldung. Dazu die
Seitenleiste (`leiste.html`, `leiste.js`) mit Plan, Schritten und Rückfragen.

## Dateien

- `manifest.json`: Rechte (Tabs, Tab-Gruppen, Speicher, Wecker, Skript im
  Obtru-Tab), die zwei Adressen, mit denen die Erweiterung spricht, und das
  Leserecht je Website, das erst auf Nachfrage vergeben wird.
- `einstellung.js`: Adresse des Servers und der App.
- `hintergrund.js`: hält die Verbindung zu Obtru, öffnet Seiten.
- `lesen.js`: liest den Obtru-Tab, fragt vorher um Erlaubnis, führt Schritte aus.
- `seite.js`: was in der Seite läuft: Text lesen, erlaubte Stellen aufzählen,
  eine anklicken, das Schild zeigen.
- `erlaubnis.html`, `erlaubnis.js`: das kleine Fenster mit der Frage.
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

## Seit 0.5.0: das Recht „debugger“ (Entscheidung 046)

Obtru sieht den Obtru-Tab als Bildschirmfoto, klickt und tippt mit echter
Maus und Tastatur und sichert Seiten als PDF. Dafür hängt sich die
Erweiterung an den Obtru-Tab, und nur an ihn. Chrome zeigt dabei oben einen
Balken; „Abbrechen“ dort hält Obtru an. Nach der Aufgabe lässt Obtru los.
Die Erlaubnis je Website und das Ja vor jedem Abschicken bleiben.
