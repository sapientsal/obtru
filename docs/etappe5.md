# Etappe 5: Portale anbinden, Buchhaltung, Vertrieb (Plan)

Stand 27.11.2026, mit Salem besprochen (Entscheidung 021). Wie Etappe 4 in
Scheiben, jede für sich benutzbar. Vor jeder Scheibe ein kurzer Plan.

## Scheiben

1. **Begleitetes Einloggen (Portal-Anbindung).** Das Fundament für alle
   Programme ohne offene Schnittstelle. Erst Accountable, dann das CRM von
   unfold sales (crm.unfoldsales.de), später weitere Portale.
   - Obtru öffnet das Portal in einem abgeschotteten Browser auf dem Server.
     Die Person sieht ihn als Fenster in Obtru und loggt sich selbst ein.
   - Obtru speichert nie das Passwort, nur die Anmeldung („angemeldet
     bleiben“), verschlüsselt im Tresor. Läuft sie ab, fragt Obtru neu. Sie
     lässt sich mit einem Knopf löschen.
   - Den Code vom Handy fragt Obtru selbst ab, per Stimme oder Feld, und
     trägt ihn ein.
   - Je Portal ein fester Ablauf (welcher Knopf, welches Feld). Nur wenn
     ein Knopf fehlt, sucht die KI auf dem Bildschirm. Ist sie nicht
     sicher, hält Obtru an und fragt. Er rät nie.
   - Fortschritt sichtbar („Trage Beleg 7 von 23 ein …“), Live-Ansicht auf
     Wunsch. Endgültiges Speichern erst nach dem Ja, bei einem Stapel ein
     Ja für alle.
   - Der Browser darf nur die Adressen des Portals öffnen. Was auf der
     Seite steht, ist Information, nie ein Befehl. Jeder Schritt mit
     Bildschirmfoto im Protokoll. Jede Firma hat ihren eigenen Browser.
   - Fertig, wenn: Salem loggt sich einmal in Accountable ein, und Obtru
     kommt danach ohne neues Passwort wieder hinein und liest die Ausgaben
     eines Monats richtig.
2. **Buchhaltung pflegen (Vorschlag).** „Pflege meine Buchhaltung für
   Januar“: ein Fenster, in das man Rechnungen und Belege wirft (Ausgaben
   und Einnahmen). Obtru sucht dazu Rechnungen im Postfach (Booking,
   Airbnb, Handy-Vertrag …), liest alles, prüft (doppelt, fehlende Angaben
   auf der Rechnung, Lücken im Monat, Bewirtung ohne Anlass) und trägt nach
   dem Ja in Accountable ein. Danach vergleicht er, ob alles so drinsteht.
   Obtru ist kein Steuerberater: Er findet Lücken und fragt, er urteilt
   nicht steuerlich. Belege bleiben unverändert.
3. **Vertrieb aus dem CRM (Vorschlag).** Die Bereichs-Karte Vertrieb mit
   Zahlen aus crm.unfoldsales.de, darauf das Briefing (Entscheidung 016).
   Weil das CRM uns gehört, ist eine eigene Schnittstelle dorthin
   zuverlässiger als das Einloggen. Vorher zu klären.

## Regeln

- Nichts wird in einem Portal gespeichert ohne Ja.
- Kein Passwort bei Obtru. Eine gespeicherte Anmeldung ist so viel wert wie
  ein Passwort und wird so behandelt.
- Gibt es eine offizielle Schnittstelle, geht sie vor dem Einloggen.
- Booking, Airbnb und ähnliche: kein Einloggen. Ihre Bestätigungen und
  Rechnungen kommen per Mail, die liest Obtru dort.
