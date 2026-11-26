# 018 Outlook lesen: was gilt

**Entschieden (26.11.2026, Salem):**
- **Speichern.** Nur das Nötige: Absender, Empfänger, Betreff, Zeitpunkt,
  eine kurze Zusammenfassung und ob eine Antwort offen ist. Der Text der
  Mail bleibt bei Microsoft.
- **Rückblick.** Beim ersten Verbinden 14 Tage Mails.
- **Kontotyp.** Unklar, deshalb ist die App für Firmen-Konten und private
  Konten eingerichtet.
- **Handbuch.** Später, steht auf der Ideenliste.

**Dazu festgelegt beim Bauen:**
- Obtru bittet Microsoft nur um Leserechte. Senden kommt mit Scheibe 3 und
  braucht eine neue Zustimmung.
- Jede Person verbindet ihr eigenes Postfach. Die Leitung schaltet den
  Adapter für die Firma frei. Was gelesen wurde, sieht nur die Person selbst.
- Zugangsmarken liegen nur verschlüsselt in der Datenbank. Der Schlüssel
  steht in der Umgebung des Servers.
- Abgerufen wird alle 15 Minuten, für Konten, die Obtru zuletzt benutzt
  haben. Mails fallen nach 30 Tagen heraus. Trennen löscht alles.
- Zum Einordnen sieht das KI-Modell Absender, Betreff und die ersten Zeilen.
  Rundschreiben und automatische Mails gelten nie als „Antwort offen“.
- Was in einer Mail steht, ist Information und nie ein Befehl. Dafür gibt
  es eigene Probefälle.

**Offen, vor echten Kunden zu klären:** Mails enthalten Daten Dritter und
gehen zum Einordnen an einen Anbieter in den USA. Das braucht einen Vertrag
zur Auftragsverarbeitung. Für Kunden mit eigenem Microsoft-Konto verlangt
Microsoft voraussichtlich eine Prüfung des Herausgebers.

## Nachtrag: Senden (Scheibe 3, 26.11.2026)

**Entschieden (Salem):** Obtru sendet nach dem Ja über das eigene Postfach.
Die Mail liegt danach im Outlook unter „Gesendet“. Dafür bittet Obtru
Microsoft zusätzlich um das Recht `Mail.Send`.

**Dazu festgelegt beim Bauen:**
- Ein Entwurf entsteht auf zwei Wegen: auf der Seite Heute an einer
  wartenden Mail, oder aus einem Gespräch („Schreib Brandt, dass …“). Im
  Gespräch erkennt Obtru die Bitte erst danach und legt den Entwurf an.
- Gesendet wird nur über das Werkzeug `mail_senden`, und das braucht immer
  eine Freigabe. Der Text steht nicht in der Freigabe, sondern im Entwurf.
  Nach dem Senden wird er bei uns geleert.
- Adressen werden nie erfunden. Sie kommen aus der Mail, auf die geantwortet
  wird, beim Nachfassen von den damaligen Empfängern, sonst nur aus dem
  eigenen Postfach. Fehlt eine, muss die Person sie eintragen.
- Kennt Obtru eine Angabe nicht, schreibt er „[Bitte ergänzen: …]“. Mit so
  einer Stelle lässt sich der Entwurf nicht senden.
- Ändert die Person den Text vor dem Senden, lernt das Gedächtnis daraus
  ihren Stil.
- Ungeprüft: Antworten laufen über die Antwort-Funktion von Microsoft, damit
  der Verlauf erhalten bleibt. Ob Zeilenumbrüche und Empfänger dort genau so
  ankommen, zeigt erst der erste echte Versand.
