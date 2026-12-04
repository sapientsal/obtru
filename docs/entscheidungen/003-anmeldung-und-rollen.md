# 003 Anmeldung und Rollen

**Entschieden:**
- Anmeldung mit E-Mail und Passwort. Passwörter werden nur als
  Prüfsumme gespeichert, nie im Klartext.
- Solange gebaut wird, gibt es Demo- und Testkonten, mit denen man sich
  auf der Anmeldeseite direkt per Knopfdruck anmeldet. Das ist nur in der
  Test-Umgebung eingeschaltet (Schalter `DEMO_ANMELDUNG`), nie in der echten.
- Feste Rollen: Inhaber, Führungskraft, Mitarbeiter. Der Inhaber darf alles
  in seiner Firma, die Führungskraft sieht ihr Team, der Mitarbeiter sich
  selbst. Branchen-Bezeichnungen wie „Vertriebsleiter“ kommen später als
  Anzeigename dazu.

**Warum:** E-Mail und Passwort funktionieren sofort ohne Mail-Versand.
Eine feste Rollenliste passt zu jeder Branche und hält Etappe 1 klein.
