-- Verbindungen: das eigene Konto einer Person bei einem fremden Dienst, zum Beispiel ihr Outlook-Postfach.
-- Die Zugangsmarken stehen nur verschlüsselt hier (marken). Der Schlüssel liegt in der Umgebung des Servers.
CREATE TABLE verbindungen (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    adapter text NOT NULL CHECK (char_length(adapter) BETWEEN 1 AND 60),
    name text NOT NULL DEFAULT '',
    email text NOT NULL DEFAULT '',
    marken text NOT NULL,
    status text NOT NULL DEFAULT 'verbunden' CHECK (status IN ('verbunden', 'fehler')),
    fehler text NOT NULL DEFAULT '',
    verbunden_am timestamptz NOT NULL DEFAULT now(),
    zuletzt_abgerufen_am timestamptz,
    UNIQUE (konto_id, adapter)
);
ALTER TABLE verbindungen ENABLE ROW LEVEL SECURITY;
ALTER TABLE verbindungen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON verbindungen
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON verbindungen TO obtru_app;
