# Outlook einrichten

Damit Obtru Mails und Termine lesen kann, braucht der Server eine
„App-Registrierung“ bei Microsoft. Das ist einmalig für den ganzen Server,
nicht je Person. Danach verbindet jede Person ihr eigenes Postfach in der
App unter Mehr → Anbindungen.

Obtru bittet um das Recht, Mails und Termine zu **lesen**, Mails zu
**senden** und Termine **einzutragen, zu ändern und abzusagen**. Gesendet und
eingetragen wird nur, was du in Obtru ausdrücklich freigibst. Mails ändern oder
löschen kann Obtru nicht.

## 1. App bei Microsoft registrieren

1. Öffne https://entra.microsoft.com und melde dich an. Mit einem
   Firmen-Konto brauchst du dafür Admin-Rechte. Mit einem privaten Konto
   geht es über https://portal.azure.com (kostenlos, ohne Abo).
2. Gehe zu **Identität → Anwendungen → App-Registrierungen → Neue
   Registrierung**. Die Namen der Menüpunkte ändert Microsoft gelegentlich.
3. Name: `Obtru`.
4. Unterstützte Kontotypen: **Konten in einem beliebigen
   Organisationsverzeichnis und persönliche Microsoft-Konten**. So gehen
   Firmen-Konten und private Konten.
5. Umleitungs-URI: Plattform **Web**, Adresse
   `https://obtru-api.unfovia.com/anbindungen/outlook/rueckweg`
6. Registrieren. Auf der Übersichtsseite steht die **Anwendungs-ID
   (Client)**. Die brauchst du gleich.
7. Links **Zertifikate & Geheimnisse → Neuer geheimer Clientschlüssel**.
   Laufzeit zum Beispiel 24 Monate. Kopiere sofort den **Wert** (nicht die
   ID). Er wird nur einmal angezeigt.
8. Links **API-Berechtigungen → Berechtigung hinzufügen → Microsoft Graph →
   Delegierte Berechtigungen**. Wähle: `offline_access`, `User.Read`,
   `Mail.Read`, `Mail.Send`, `Calendars.ReadWrite`.

   Wer Obtru schon vor Version 0.55 eingerichtet hat: `Calendars.ReadWrite`
   hier ergänzen. Danach verbindet jede Person Outlook unter Anbindungen
   einmal neu. Bis dahin liest Obtru weiter, nur das Eintragen geht nicht.

## 2. Werte in Coolify hinterlegen

Beim Server (nicht bei der Web-App) drei Umgebungsvariablen anlegen:

| Name | Wert |
|---|---|
| `MICROSOFT_CLIENT_ID` | die Anwendungs-ID aus Schritt 6 |
| `MICROSOFT_CLIENT_SECRET` | der Wert aus Schritt 7 |
| `OBTRU_TRESOR_SCHLUESSEL` | ein neuer Schlüssel, siehe unten |

Den Tresor-Schlüssel erzeugst du einmal, zum Beispiel im Terminal:

```bash
python3 -c "import base64, os; print(base64.urlsafe_b64encode(os.urandom(32)).decode())"
```

Mit diesem Schlüssel verschlüsselt Obtru die Zugangsmarken in der Datenbank.
**Bewahre ihn sicher auf und ändere ihn nicht.** Geht er verloren, müssen
alle ihr Postfach neu verbinden. Keiner der drei Werte gehört in den Chat,
ins Repo oder auf einen Screenshot.

Danach den Server neu starten.

## 3. Postfach verbinden

In der App: **Mehr → Anbindungen → Outlook → Verbinden**. Du wirst zu
Microsoft geleitet, meldest dich an und stimmst zu. Danach holt Obtru die
Mails der letzten 14 Tage und die Termine der nächsten 14 Tage. Das dauert
beim ersten Mal ein, zwei Minuten.

## Was gespeichert wird

Von jeder Mail: Absender, Empfänger, Betreff, Zeitpunkt, eine kurze
Zusammenfassung und ob eine Antwort offen ist. Der Text der Mail wird nicht
gespeichert. Mails fallen nach 30 Tagen heraus. „Trennen“ löscht die
Zugangsmarken und alles, was gelesen wurde.

Zum Zusammenfassen gehen Absender, Betreff und die ersten Zeilen jeder neuen
Mail an das KI-Modell (Anthropic, USA).

## Wenn etwas nicht klappt

- **„Outlook ist auf diesem Server noch nicht eingerichtet“:** Eine der drei
  Variablen fehlt, oder der Server wurde nicht neu gestartet.
- **Microsoft zeigt „Genehmigung durch Administrator erforderlich“:** Das
  Firmen-Konto erlaubt Nutzern nicht, Apps selbst zuzustimmen. Ein Admin
  muss in Entra einmal für die Firma zustimmen.
- **Fehler mit „redirect_uri“:** Die Umleitungs-URI aus Schritt 5 stimmt
  nicht genau überein.
