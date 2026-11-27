# 023 Portale im Hintergrund abholen

**Entschieden (27.11.2026, Salem):** Obtru holt die Daten der verbundenen
Portale regelmäßig im Hintergrund ab, statt erst bei einer Frage ins Portal
zu gehen.

- **Jede Stunde** öffnet Obtru jedes verbundene Portal einer Person (nur bei
  Konten, die in den letzten 7 Tagen aktiv waren), liest die Startseite und
  die Seiten, die er schon kennt (höchstens 8), und speichert ihren Text.
  Dafür braucht er keine KI. Er liest nur, in ruhigem Tempo.
- Dabei bleibt die Anmeldung frisch. Läuft sie trotzdem ab, steht das unter
  Anbindungen.
- **Fragen** beantwortet Obtru zuerst aus dem gespeicherten Stand der
  letzten 3 Stunden, mit Uhrzeit („Stand 07:00 Uhr“). Steht die Antwort dort
  nicht sicher, schaut er live im Portal nach.
- Der gespeicherte Text kann Firmendaten enthalten. Er liegt nach Firma und
  Person getrennt und wird beim Abmelden gelöscht.

**Nicht gebaut:** den Browser als normalen Menschen zu tarnen, damit
Schutzprüfungen wie Cloudflare ihn durchlassen. Salem hat das ausdrücklich
verlangt. Ich habe es abgelehnt: Es hebelt die Schutzmaßnahme eines fremden
Dienstes aus und kann Konten von Kunden sperren lassen.
