-- Welche Liste zu welchem Händler passt, und warum. Eine Zeile je Liste und Händler.
-- zeilen sind die Nummern der passenden Fahrzeuge in der Liste, stueck ihre Summe, grund der Satz für Omar.
-- status: offen (nur zugeordnet), entwurf (Mail geschrieben), gesendet, verworfen. Gesendetes geht nie zweimal raus.
CREATE TABLE angebot_zuordnungen (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    liste_id uuid NOT NULL REFERENCES angebot_listen (id) ON DELETE CASCADE,
    haendler_id uuid NOT NULL REFERENCES angebot_haendler (id) ON DELETE CASCADE,
    zeilen integer[] NOT NULL DEFAULT '{}',
    stueck integer NOT NULL DEFAULT 0,
    grund text NOT NULL DEFAULT '',
    status text NOT NULL DEFAULT 'offen' CHECK (status IN ('offen', 'entwurf', 'gesendet', 'verworfen')),
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    UNIQUE (liste_id, haendler_id)
);
CREATE INDEX angebot_zuordnungen_person ON angebot_zuordnungen (firma_id, konto_id, liste_id);
ALTER TABLE angebot_zuordnungen ENABLE ROW LEVEL SECURITY;
ALTER TABLE angebot_zuordnungen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON angebot_zuordnungen
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON angebot_zuordnungen TO obtru_app;
