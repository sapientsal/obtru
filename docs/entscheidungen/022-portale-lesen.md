# 022 Portale: begleitetes Einloggen und Lesen (Etappe 5, Scheibe 1)

**Gebaut (27.11.2026)** nach dem Plan in `docs/etappe5.md`. Salem hat den
Plan freigegeben. Was ich dabei festgelegt habe:

- **Eigenes Modul `portale`**, nicht das Werkzeug `browser`. Verbinden,
  Anmeldung, gelernte Seiten und Fragen gehören zusammen wie bei `post`.
  Das Werkzeug `browser` bekommt in Scheibe 2 das Schreiben, das eine
  Freigabe braucht.
- **Adresse selbst eintragen:** Die Person trägt die Adresse der
  Login-Seite ein. Die genaue Adresse von Accountable steht nirgends
  öffentlich, und jedes CRM hat eine andere.
- **Einloggen:** Obtru erkennt die üblichen Anmeldeformulare, auch
  zweistufige (erst E-Mail, dann Passwort). Fragt ein Portal nach einem
  Code, sagt Obtru das (kommt später). Wer sich dort mit Google anmeldet,
  kann das so noch nicht.
- **Lesen statt fester Abläufe:** Statt für jedes Portal von Hand
  festzulegen, wo was steht, lernt Obtru das beim ersten Mal (die Karte).
  Beim nächsten Mal geht er direkt hin. Führt eine gelernte Seite nach einem
  Update woandershin oder sind ihre Überschriften anders, vergisst er sie,
  sucht neu und sagt: „hat sich verändert, ich habe mich angepasst“.
- **Nur lesen:** Obtru folgt nur Verweisen und Reitern. Kein Knopf, kein
  Formular. Abmelden-, Lösch- und Sende-Verweise meidet er.
- **Bildschirmfotos** bleiben nur im Speicher des Servers (die letzten 20),
  nicht in der Datenbank. Sie können Buchhaltungs- oder Kundendaten zeigen.
  Ins Protokoll kommen Portal, Seite und Ergebnis, ohne Bild. Das weicht vom
  Plan ab, der Bilder im Protokoll vorsah.
- **Im Gespräch:** Fragt man nach Zahlen aus einem verbundenen Portal, sagt
  Obtru „Schaue ich im CRM nach.“ Daran erkennt das Programm den Auftrag.
  Die Antwort spricht er von selbst, sobald sie da ist, und sie steht unter
  Heute.
- **Server:** höchstens zwei Browser gleichzeitig, jeder nur für einen
  Auftrag. Der Container enthält dafür Chromium (ohne Fenster).

**Nachtrag (27.11.2026): Mensch-Prüfung beim Login.** Accountable zeigt beim
Login eine Cloudflare-Prüfung („Bestätigen Sie, dass Sie ein Mensch sind“).
Salems Vorschlag: Die Person klickt sie selbst an. Dafür gibt es jetzt die
Live-Ansicht: Obtru füllt E-Mail und Passwort aus, zeigt die echte Seite als
Bild, und die Person tippt darin. Der erste Tipp vergrößert (Lupe), der
zweite klickt. Nach 3 Minuten bricht Obtru ab und vergisst das Passwort.
Obtru tarnt sich dabei nicht als normaler Browser. Lässt Cloudflare ihn
trotz des Klicks nicht durch, bleibt es so, und wir fragen bei Accountable
nach einem offiziellen Weg.

**Nachtrag (27.11.2026): Anmeldung mit Name und PIN.** Im CRM von unfold
sales meldet man sich derzeit über Test-Zugänge an: unten auf der
Login-Seite den eigenen Namen antippen, dann die PIN. Obtru kann das jetzt:
Er sucht den Namen, tippt ihn an und gibt die PIN ein (Feld, einzelne
Ziffernfelder oder Ziffernknöpfe). Die PIN wird wie ein Passwort behandelt.
Findet er Name oder PIN-Eingabe nicht, übernimmt die Person in der
Live-Ansicht. Dort kann sie jetzt auch etwas eintippen und mit „Weiter“
sagen, dass sie drin ist. Accountable ist aus Etappe 5 genommen.
