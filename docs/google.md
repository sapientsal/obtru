# Google Kalender einrichten

Damit Obtru Termine im Google Kalender lesen und nach deinem Ja eintragen kann,
braucht der Server eine „OAuth-App“ bei Google. Das ist einmalig für den ganzen
Server. Danach verbindet jede Person ihren eigenen Kalender in der App unter
Mehr → Anbindungen → Google Kalender.

Das Gmail-App-Passwort reicht dafür nicht. Google erlaubt den Kalender nur mit
dieser Anmeldung.

Obtru bittet nur um das Recht auf **Termine** (`calendar.events`) und um die
E-Mail-Adresse, damit es zeigen kann, welcher Kalender verbunden ist. Auf
Mails, Kontakte oder Drive greift es damit nicht zu. Eingetragen wird nur, was
du in Obtru freigibst.

## 1. Projekt bei Google anlegen

Die Namen der Menüpunkte ändert Google gelegentlich.

1. Öffne https://console.cloud.google.com und melde dich an.
2. Oben **Projekt auswählen → Neues Projekt**, Name `Obtru`.
3. **APIs & Dienste → Bibliothek**: „Google Calendar API“ suchen und
   **Aktivieren**.
4. **Google Auth Platform** (früher „OAuth-Zustimmungsbildschirm“):
   - App-Name `Obtru`, deine Support-Adresse, Kontakt-Adresse.
   - **Zielgruppe** wählen (siehe Abschnitt 3 unten): „Intern“ oder „Extern“.
   - **Datenzugriff**: die Bereiche `openid`, `.../auth/userinfo.email` und
     `.../auth/calendar.events` hinzufügen.
5. **Clients → Client erstellen**:
   - Anwendungstyp **Webanwendung**, Name `Obtru Server`.
   - **Autorisierte Weiterleitungs-URI**:
     `https://obtru-api.unfovia.com/anbindungen/google_kalender/rueckweg`
   - Erstellen. Kopiere die **Client-ID** und den **Clientschlüssel**.

## 2. Werte in Coolify hinterlegen

Beim Server (nicht bei der Web-App) zwei Umgebungsvariablen anlegen:

| Name | Wert |
|---|---|
| `GOOGLE_CLIENT_ID` | die Client-ID aus Schritt 5 |
| `GOOGLE_CLIENT_SECRET` | der Clientschlüssel aus Schritt 5 |

Der Tresor-Schlüssel (`OBTRU_TRESOR_SCHLUESSEL`) muss schon gesetzt sein (siehe
`docs/outlook.md`). Keiner der Werte gehört in den Chat, ins Repo oder auf
einen Screenshot. Danach den Server neu starten.

## 3. Wer darf sich verbinden? (Zielgruppe)

- **Intern:** Geht nur, wenn das Projekt zu einer Google-Workspace-Firma gehört.
  Dann können sich alle aus dieser Firma verbinden, ohne Prüfung durch Google
  und ohne Ablauf. Liegt Omars Kalender bei 2trde (Workspace), müsste das
  Projekt dafür im Workspace von 2trde angelegt werden.
- **Extern, Status „Test“:** Nur die eingetragenen Testnutzer (höchstens 100)
  können sich verbinden. **Die Anmeldung läuft nach 7 Tagen ab**, danach muss
  man neu verbinden. Gut zum Ausprobieren.
- **Extern, Status „In Produktion“, ungeprüft:** Bis zu 100 Personen können
  sich verbinden. Google zeigt dabei einmal den Hinweis „Diese App wurde nicht
  von Google überprüft“ (über „Erweitert“ weiter). Die Anmeldung läuft nicht
  ab. Das passt für die Pilot-Agenturen.
- **Extern, geprüft:** Für mehr Kunden prüft Google die App, weil
  `calendar.events` ein „sensibler“ Bereich ist. Dafür braucht es:
  - eine Datenschutzerklärung und eine Startseite auf der eigenen Domain,
  - die bestätigte Domain,
  - ein kurzes Video, wie Obtru den Kalender nutzt.

  Das dauert erfahrungsgemäß einige Tage bis wenige Wochen.

## 4. Kalender verbinden

In der App: **Mehr → Anbindungen → Google Kalender → Mit Google verbinden**. Du
wirst zu Google geleitet, wählst dein Konto und stimmst zu. Danach holt Obtru
die Termine der nächsten zwei Wochen und dann alle 15 Minuten neu.

Ist auch Outlook verbunden, bringt Outlook die Termine mit. Neue Termine gehen
dann in den Outlook-Kalender.
