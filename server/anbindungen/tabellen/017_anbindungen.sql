-- Anbindungen: welche Adapter eine Firma ein- oder ausgeschaltet hat.
--
-- Welche Adapter es überhaupt gibt, steht im Programm (verzeichnis.py).
-- Hier steht nur die Wahl der Firma. Fehlt eine Zeile, gilt der
-- Standard des Adapters.
CREATE TABLE anbindungen (
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    adapter text NOT NULL CHECK (char_length(adapter) BETWEEN 1 AND 60),
    eingeschaltet boolean NOT NULL,
    einstellungen jsonb NOT NULL DEFAULT '{}',
    geaendert_von uuid REFERENCES konten (id) ON DELETE SET NULL,
    geaendert_am timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (firma_id, adapter)
);
ALTER TABLE anbindungen ENABLE ROW LEVEL SECURITY;
ALTER TABLE anbindungen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON anbindungen
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON anbindungen TO obtru_app;
