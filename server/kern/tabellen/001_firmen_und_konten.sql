-- Grundlage: Firmen, Konten, Sitzungen und die Firmentrennung.

DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'obtru_app') THEN
        CREATE ROLE obtru_app NOLOGIN;
    END IF;
END $$;

-- Die Firma, für die gerade gearbeitet wird. Leer heißt: keine, also nichts sichtbar.
CREATE FUNCTION aktuelle_firma() RETURNS uuid
    LANGUAGE sql STABLE
    AS $$ SELECT nullif(current_setting('obtru.firma_id', true), '')::uuid $$;

CREATE TABLE firmen (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name text NOT NULL,
    status text NOT NULL DEFAULT 'test'
        CHECK (status IN ('demo', 'test', 'aktiv', 'gesperrt')),
    laeuft_ab_am date,
    -- Verbrauchsgrenzen pro Monat. Leer heißt: keine Grenze.
    grenze_sprachminuten integer CHECK (grenze_sprachminuten >= 0),
    grenze_ki_aufrufe integer CHECK (grenze_ki_aufrufe >= 0),
    grenze_kosten_cent integer CHECK (grenze_kosten_cent >= 0),
    erstellt_am timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE firmen ENABLE ROW LEVEL SECURITY;
ALTER TABLE firmen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON firmen
    USING (id = aktuelle_firma()) WITH CHECK (id = aktuelle_firma());
-- Eine Firma darf ihren eigenen Status und ihre Grenzen nur lesen, nie ändern.
GRANT SELECT ON firmen TO obtru_app;

CREATE TABLE konten (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    email text NOT NULL UNIQUE CHECK (email = lower(email)),
    name text NOT NULL,
    rolle text NOT NULL CHECK (rolle IN ('inhaber', 'fuehrungskraft', 'mitarbeiter')),
    vorgesetzter_id uuid REFERENCES konten (id) ON DELETE SET NULL,
    passwort_hash text NOT NULL,
    demo_konto boolean NOT NULL DEFAULT false,
    aktiv boolean NOT NULL DEFAULT true,
    erstellt_am timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX konten_firma ON konten (firma_id);
ALTER TABLE konten ENABLE ROW LEVEL SECURITY;
ALTER TABLE konten FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON konten
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON konten TO obtru_app;

CREATE TABLE sitzungen (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    schluessel_hash text NOT NULL UNIQUE,
    laeuft_ab_am timestamptz NOT NULL,
    erstellt_am timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE sitzungen ENABLE ROW LEVEL SECURITY;
ALTER TABLE sitzungen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON sitzungen
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, DELETE ON sitzungen TO obtru_app;
