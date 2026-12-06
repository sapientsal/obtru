-- Verbrauch pro Firma und Monat. Wird mit den Grenzen der Firma verglichen.
CREATE TABLE verbrauch (
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    monat date NOT NULL CHECK (extract(day FROM monat) = 1),
    sprachminuten numeric(12, 2) NOT NULL DEFAULT 0,
    ki_aufrufe integer NOT NULL DEFAULT 0,
    kosten_cent integer NOT NULL DEFAULT 0,
    PRIMARY KEY (firma_id, monat)
);
ALTER TABLE verbrauch ENABLE ROW LEVEL SECURITY;
ALTER TABLE verbrauch FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON verbrauch
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE ON verbrauch TO obtru_app;
