-- Chrome-Erweiterung, Scheibe 5 (Entscheidung 046): Belege, die Obtru auf Wunsch der Person von einer Seite sichert
-- (die Seite als PDF oder Bild). Gehören nur der Person, werden nach 30 Tagen gelöscht.
CREATE TABLE erweiterung_dateien (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    name text NOT NULL CHECK (char_length(name) BETWEEN 1 AND 160),
    typ text NOT NULL CHECK (typ IN ('application/pdf', 'image/jpeg', 'image/png')),
    inhalt bytea NOT NULL,
    groesse integer NOT NULL CHECK (groesse > 0),
    adresse text NOT NULL DEFAULT '',
    titel text NOT NULL DEFAULT '',
    erstellt_am timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX erweiterung_dateien_person ON erweiterung_dateien (firma_id, konto_id, erstellt_am DESC);
ALTER TABLE erweiterung_dateien ENABLE ROW LEVEL SECURITY;
ALTER TABLE erweiterung_dateien FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON erweiterung_dateien
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON erweiterung_dateien TO obtru_app;
