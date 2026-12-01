-- Chrome-Erweiterung, Scheibe 4 (Entscheidung 043): auf welchen Websites Obtru für eine Person allein arbeiten darf.
-- modus: fragen (vor jedem Abschicken ein Ja) oder allein (nur Heikles braucht ein Ja). Ohne Zeile gilt fragen.
CREATE TABLE erweiterung_websites (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    bereich text NOT NULL CHECK (char_length(bereich) BETWEEN 3 AND 253),
    modus text NOT NULL DEFAULT 'fragen' CHECK (modus IN ('fragen', 'allein')),
    geaendert_am timestamptz NOT NULL DEFAULT now(),
    UNIQUE (konto_id, bereich)
);
CREATE INDEX erweiterung_websites_person ON erweiterung_websites (firma_id, konto_id);
ALTER TABLE erweiterung_websites ENABLE ROW LEVEL SECURITY;
ALTER TABLE erweiterung_websites FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON erweiterung_websites
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON erweiterung_websites TO obtru_app;
