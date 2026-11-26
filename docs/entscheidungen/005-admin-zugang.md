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
