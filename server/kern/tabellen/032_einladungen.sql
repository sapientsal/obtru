-- Einladungen: Ein neues Konto bekommt einen einmaligen Link und legt damit selbst sein Passwort fest.
-- Gespeichert wird nur die Prüfsumme des Links. Er gilt einige Tage und nur einmal.
CREATE TABLE einladungen (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    schluessel_hash text NOT NULL UNIQUE,
    gueltig_bis timestamptz NOT NULL,
    eingeloest_am timestamptz,
    erstellt_am timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE einladungen ENABLE ROW LEVEL SECURITY;
ALTER TABLE einladungen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON einladungen
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON einladungen TO obtru_app;
