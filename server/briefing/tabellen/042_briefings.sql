-- Das tägliche Briefing: je Person und Tag ein kurzer Text, gesprochen und auf der Übersicht.
-- punkte: [{bereich, text}] für die Anzeige; quelle: 'ki' oder 'vorlage' (ohne KI aus festen Bausteinen).
CREATE TABLE briefings (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    stichtag date NOT NULL,
    text text NOT NULL CHECK (char_length(text) BETWEEN 1 AND 2000),
    punkte jsonb NOT NULL DEFAULT '[]',
    quelle text NOT NULL DEFAULT 'vorlage' CHECK (quelle IN ('ki', 'vorlage')),
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    gehoert_am timestamptz,
    UNIQUE (konto_id, stichtag)
);
CREATE INDEX briefings_person ON briefings (firma_id, konto_id, stichtag DESC);
ALTER TABLE briefings ENABLE ROW LEVEL SECURITY;
ALTER TABLE briefings FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON briefings
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON briefings TO obtru_app;
