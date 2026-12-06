-- Merkt sich, welche Tabellen-Dateien schon eingespielt sind.
CREATE TABLE IF NOT EXISTS schema_stand (
    datei text PRIMARY KEY,
    eingespielt_am timestamptz NOT NULL DEFAULT now()
);
