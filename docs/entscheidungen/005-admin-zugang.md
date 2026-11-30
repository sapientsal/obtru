# 005 Zugang zur Admin-Seite

**Entschieden:** Solange gebaut wird, kommt man auf die Admin-Seite über
einen Knopf bei den Testkonten, ohne Passwort. Der Knopf existiert nur, wenn
`DEMO_ANMELDUNG` eingeschaltet ist, also nur in der Test-Umgebung.

**Warum:** In der Test-Umgebung liegen nur Testfirmen. Schnelles Ausprobieren
ist dort wichtiger als ein Schloss.

**Was seitdem gilt:** Ohne `DEMO_ANMELDUNG` ist die Admin-Seite gar nicht
erreichbar. Der Admin ist kein Firmenkonto: Ein Firmenkonto kommt nie auf
die Admin-Seite, und der Admin-Schlüssel öffnet keine Firma.

**Offen, vor echten Kundendaten:** Admin-Zugang mit Passwort oder PIN.

## Nachtrag (30.11.2026): Anmeldung mit Passwort

Der offene Punkt ist gebaut (0.71.0). Die Admin-Seite hat eine Anmeldung mit
einem Passwort, das nur in der Umgebung des Servers steht
(`OBTRU_ADMIN_PASSWORT`, mindestens 12 Zeichen, Einrichtung in
`docs/coolify.md`). Ist es gesetzt, gibt es den Knopf ohne Passwort nicht
mehr, auch nicht in der Test-Umgebung, und die Admin-Seite ist auch ohne
`DEMO_ANMELDUNG` erreichbar. Fehlversuche werden je Herkunft gebremst (fünf
in 15 Minuten). Die Testkonten der Testfirmen bleiben ohne Passwort; in
Testfirmen gehören deshalb keine echten Daten.

