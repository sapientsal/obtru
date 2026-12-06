# 004 So funktioniert die Firmentrennung

**Entschieden:**
- Jede Tabelle hat `firma_id` und eine Zeilen-Regel in PostgreSQL. Die
  Datenbank selbst liefert nur Zeilen der Firma, für die gerade gearbeitet
  wird. Ein Programmfehler kann die Trennung deshalb nicht aufheben.
- Der normale Weg ist `firmen_verbindung(firma_id)`. Sie arbeitet als
  eingeschränkte Rolle `obtru_app`. Eine Firma kann ihren eigenen Status
  und ihre Grenzen nur lesen.
- `system_verbindung()` arbeitet ohne Trennung. Sie ist nur im Kern
  erlaubt: für das Einspielen der Tabellen, die Anmeldung und die
  Admin-Seite.
- Tabellen stehen in `server/<modul>/tabellen/NNN_name.sql` und werden beim
  Start des Servers einmalig eingespielt.

**Nachweis:** `tests/kern/test_datenbank.py`.

**Noch offen, vor echten Kundendaten:** Der Server meldet sich an der
Datenbank mit einem Verwaltungs-Benutzer an und wechselt pro Anfrage in die
eingeschränkte Rolle. Sicherer ist ein eigener, eingeschränkter
Datenbank-Benutzer für den normalen Betrieb. Das wird beim Umzug auf den
eigenen Server umgestellt.
