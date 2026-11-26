-- Was Obtru von sich aus auffällt. Je Person, einmal am Tag neu.
-- status 'neu': wird auf der Seite Heute gezeigt. 'weg': die Person hat ihn weggeräumt.
CREATE TABLE hinweise (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    stichtag date NOT NULL,
    art text NOT NULL CHECK (art IN ('wartet', 'vorhaben', 'fokus', 'widerspruch', 'sonstiges')),
    titel text NOT NULL CHECK (char_length(titel) BETWEEN 1 AND 120),
    text text NOT NULL CHECK (char_length(text) BETWEEN 1 AND 600),
    status text NOT NULL DEFAULT 'neu' CHECK (status IN ('neu', 'weg')),
    erstellt_am timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX hinweise_person ON hinweise (firma_id, konto_id, status);
ALTER TABLE hinweise ENABLE ROW LEVEL SECURITY;
ALTER TABLE hinweise FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON hinweise
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON hinweise TO obtru_app;
