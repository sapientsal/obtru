-- Hintergrundläufe: was für wen an welchem Tag schon gelaufen ist.
-- Die Zeile je Person, Art und Tag sorgt dafür, dass ein täglicher Lauf nur einmal geschieht.
CREATE TABLE auftragslaeufe (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    art text NOT NULL CHECK (char_length(art) BETWEEN 1 AND 60),
    stichtag date NOT NULL,
    status text NOT NULL DEFAULT 'laeuft' CHECK (status IN ('laeuft', 'fertig', 'fehler')),
    fehler text NOT NULL DEFAULT '',
    begonnen_am timestamptz NOT NULL DEFAULT now(),
    beendet_am timestamptz,
    UNIQUE (konto_id, art, stichtag)
);
CREATE INDEX auftragslaeufe_firma ON auftragslaeufe (firma_id, stichtag DESC);
ALTER TABLE auftragslaeufe ENABLE ROW LEVEL SECURITY;
ALTER TABLE auftragslaeufe FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON auftragslaeufe
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON auftragslaeufe TO obtru_app;
