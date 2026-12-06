# 051: Die Signatur kommt aus dem Postfach

**Stand:** 06.12.2026

## Worum es geht

Mails, die Obtru für jemanden sendet, endeten nur mit dem Vornamen. Wer in Outlook oder Gmail eine Signatur mit Logo und
Farben eingerichtet hat, will, dass sie auch an diesen Mails hängt, ohne sie in Obtru noch einmal zu bauen.

## Entscheidung

- Outlook (Microsoft Graph) und Gmail (App-Passwort) geben die eingerichtete Signatur nicht heraus. Obtru liest sie darum
  aus den letzten zwölf selbst gesendeten Mails des Postfachs ab: zuerst an der Kennzeichnung, die Outlook im Netz und Gmail
  selbst setzen, sonst am Schluss, der in mindestens drei Mails gleich ist. Eingebettete Bilder (Logo) kommen mit.
- Jedes Postfach hat seine eigene Signatur. Sie wird beim ersten Abruf einmal gesucht und ist dann ein Vorschlag. Angehängt
  wird sie erst, wenn die Person sie unter Anbindungen einmal bestätigt hat. Ändert sich die Signatur, wartet die neue wieder
  auf das Ja. Die Person kann sie ausschalten oder neu ablesen lassen.
- Aus der Signatur bleibt nur Gestaltung übrig (bekannte Bausteine, Farben, Schrift, Bilder, Links mit http, mailto, tel).
  Skripte, Formulare und alles Ausführbare fallen weg. Die Vorschau in der App läuft in einem abgeschotteten Rahmen.
- Mit bestätigter Signatur geht die Mail gestaltet hinaus (HTML, Bilder eingebettet), dazu als reiner Text. Der Entwurf
  selbst bleibt reiner Text und wird nie als HTML gedeutet. Gruß und Name am Ende des Entwurfs fallen weg, wenn die Signatur
  damit schon anfängt. Ohne bestätigte Signatur bleibt alles wie bisher.
- Bilder: höchstens sechs, je höchstens 300 KB, nur PNG, JPEG, GIF.

## Grenzen

- Wer im Mail-Programm keine Signatur eingerichtet oder noch keine Mail damit gesendet hat, bei dem gibt es nichts abzulesen.
- Das klassische Outlook am Rechner kennzeichnet die Signatur nicht; dort greift der Vergleich über drei Mails.
- Bei einer Outlook-Antwort hängt die Signatur am Antworttext; ob jedes Mail-Programm das Logo dort zeigt, ist mit einem
  echten Postfach noch zu prüfen.
