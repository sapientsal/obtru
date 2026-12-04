# 001 PostgreSQL als Datenbank

**Entschieden:** Obtru nutzt PostgreSQL.

**Warum:** PostgreSQL kann die Trennung der Firmen selbst erzwingen
(Zeilen-Regeln, „Row Level Security“). Selbst wenn im Programm ein Fehler
steckt, liefert die Datenbank nur die Zeilen der eigenen Firma. Das
Gedächtnis passt später mit hinein.

**Was seitdem gilt:** Jede Tabelle hat `firma_id` und eine Zeilen-Regel.
Das Prüfprogramm kontrolliert das.
