-- Was Obtru auf einer Website schon gelernt hat (Entscheidung 046): welche Unterseiten es gibt und auf welchem Weg er früher
-- ans Ziel kam. Gespeichert werden Seitentitel, Adressen ohne Anhängsel (keine Sitzungskennungen) und die Namen der
-- angeklickten Stellen. Keine Seiteninhalte, keine eingetippten Werte.
CREATE TABLE erweiterung_seiten (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    bereich text NOT NULL CHECK (char_length(bereich) BETWEEN 3 AND 253),
    adresse text NOT NULL CHECK (char_length(adresse) BETWEEN 10 AND 500),
    titel text NOT NULL DEFAULT '',
    zuletzt timestamptz NOT NULL DEFAULT now(),
    UNIQUE (konto_id, adresse)
);
CREATE INDEX erweiterung_seiten_person ON erweiterung_seiten (firma_id, konto_id, bereich, zuletzt DESC);
ALTER TABLE erweiterung_seiten ENABLE ROW LEVEL SECURITY;
ALTER TABLE erweiterung_seiten FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON erweiterung_seiten
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON erweiterung_seiten TO obtru_app;

CREATE TABLE erweiterung_wege (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    bereich text NOT NULL CHECK (char_length(bereich) BETWEEN 3 AND 253),
    aufgabe text NOT NULL CHECK (char_length(aufgabe) BETWEEN 1 AND 300),
    weg jsonb NOT NULL DEFAULT '[]',
    erstellt_am timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX erweiterung_wege_person ON erweiterung_wege (firma_id, konto_id, bereich, erstellt_am DESC);
ALTER TABLE erweiterung_wege ENABLE ROW LEVEL SECURITY;
ALTER TABLE erweiterung_wege FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON erweiterung_wege
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON erweiterung_wege TO obtru_app;
