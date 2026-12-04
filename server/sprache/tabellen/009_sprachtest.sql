-- Sprach-Test mit festen Sätzen: eingesprochene Aufnahmen und die Testläufe darüber.
CREATE TABLE sprach_aufnahmen (
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    satz integer NOT NULL,
    ton bytea NOT NULL CHECK (octet_length(ton) <= 1500000),
    aufgenommen_am timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (konto_id, satz)
);
ALTER TABLE sprach_aufnahmen ENABLE ROW LEVEL SECURITY;
ALTER TABLE sprach_aufnahmen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON sprach_aufnahmen
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON sprach_aufnahmen TO obtru_app;

CREATE TABLE sprach_testlaeufe (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    status text NOT NULL DEFAULT 'laeuft' CHECK (status IN ('laeuft', 'fertig', 'abgebrochen')),
    einstellungen jsonb NOT NULL DEFAULT '{}',
    ergebnisse jsonb NOT NULL DEFAULT '[]',
    anzahl integer NOT NULL DEFAULT 0,
    erstellt_am timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX sprach_testlaeufe_konto ON sprach_testlaeufe (firma_id, konto_id, erstellt_am DESC);
ALTER TABLE sprach_testlaeufe ENABLE ROW LEVEL SECURITY;
ALTER TABLE sprach_testlaeufe FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON sprach_testlaeufe
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE ON sprach_testlaeufe TO obtru_app;
