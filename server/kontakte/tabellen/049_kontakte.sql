-- Karten für Menschen und Firmen (Entscheidung 037, Baustein 4). Je Person ihre eigenen Karten.
-- art: person oder firma. rolle: frei, etwa Händler, Kunde, Lieferant, Kollege. kurz: eine Zeile, wer das ist.
CREATE TABLE kontakt_karten (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    art text NOT NULL CHECK (art IN ('person', 'firma')),
    name text NOT NULL CHECK (char_length(name) BETWEEN 1 AND 160),
    gehoert_zu text NOT NULL DEFAULT '' CHECK (char_length(gehoert_zu) <= 160),
    rolle text NOT NULL DEFAULT '' CHECK (char_length(rolle) <= 60),
    kurz text NOT NULL DEFAULT '' CHECK (char_length(kurz) <= 300),
    emails text[] NOT NULL DEFAULT '{}',
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    zuletzt_am timestamptz NOT NULL DEFAULT now(),
    UNIQUE (konto_id, name)
);
CREATE INDEX kontakt_karten_person ON kontakt_karten (firma_id, konto_id, zuletzt_am DESC);
ALTER TABLE kontakt_karten ENABLE ROW LEVEL SECURITY;
ALTER TABLE kontakt_karten FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON kontakt_karten
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON kontakt_karten TO obtru_app;

-- Was auf einer Karte steht. art: vorliebe, vereinbart, offen, info. status: gilt oder vorschlag (aus einer Mail: braucht das Ja).
-- Zeit wie im Gedächtnis: gilt_seit, galt_bis, abgeloest_durch.
CREATE TABLE kontakt_fakten (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    karte_id uuid NOT NULL REFERENCES kontakt_karten (id) ON DELETE CASCADE,
    art text NOT NULL CHECK (art IN ('vorliebe', 'vereinbart', 'offen', 'info')),
    text text NOT NULL CHECK (char_length(text) BETWEEN 1 AND 400),
    quelle text NOT NULL DEFAULT '' CHECK (char_length(quelle) <= 120),
    status text NOT NULL DEFAULT 'gilt' CHECK (status IN ('gilt', 'vorschlag')),
    gilt_seit timestamptz NOT NULL DEFAULT now(),
    galt_bis timestamptz,
    abgeloest_durch uuid REFERENCES kontakt_fakten (id) ON DELETE SET NULL,
    erstellt_am timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX kontakt_fakten_karte ON kontakt_fakten (firma_id, karte_id) WHERE galt_bis IS NULL;
ALTER TABLE kontakt_fakten ENABLE ROW LEVEL SECURITY;
ALTER TABLE kontakt_fakten FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON kontakt_fakten
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON kontakt_fakten TO obtru_app;
