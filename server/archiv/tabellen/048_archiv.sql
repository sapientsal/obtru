-- Das Gesprächsarchiv (Entscheidung 037, Baustein 3): Gespräche, Kennenlernen und Meetings im Wortlaut, durchsuchbar.
-- Nach 12 Monaten wird der Wortlaut gelöscht; was dauerhaft wichtig war, steht dann längst im Gedächtnis.
-- eintraege: [{wer, text}]. volltext: dasselbe als Text, für die Suche. bezug_id: das Meeting, aus dem es stammt.
CREATE TABLE archiv_gespraeche (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    art text NOT NULL CHECK (art IN ('gespraech', 'kennenlernen', 'meeting')),
    titel text NOT NULL DEFAULT '' CHECK (char_length(titel) <= 200),
    zusammenfassung text NOT NULL DEFAULT '' CHECK (char_length(zusammenfassung) <= 1000),
    eintraege jsonb NOT NULL DEFAULT '[]',
    volltext text NOT NULL DEFAULT '',
    bezug_id uuid,
    beginn timestamptz NOT NULL DEFAULT now(),
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    suchtext tsvector GENERATED ALWAYS AS (
        to_tsvector('german'::regconfig, titel || ' ' || zusammenfassung || ' ' || volltext)) STORED
);
CREATE INDEX archiv_person ON archiv_gespraeche (firma_id, konto_id, beginn DESC);
CREATE INDEX archiv_suche ON archiv_gespraeche USING gin (suchtext);
ALTER TABLE archiv_gespraeche ENABLE ROW LEVEL SECURITY;
ALTER TABLE archiv_gespraeche FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON archiv_gespraeche
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON archiv_gespraeche TO obtru_app;
