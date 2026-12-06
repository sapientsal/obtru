-- Händler, an die Angebotslisten gehen können: aus einer Ansicht im CRM gelesen (etwa „Buynow - Omar“ in HubSpot).
-- schluessel ist der Link zum Deal (oder der Name), damit ein Händler beim nächsten Lesen derselbe bleibt.
-- marken, max_km und max_jahre sagen, was er kauft. felder hält alle Spalten der Ansicht, wie sie dort stehen.
CREATE TABLE angebot_haendler (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    schluessel text NOT NULL,
    name text NOT NULL CHECK (char_length(name) BETWEEN 1 AND 300),
    marken text[] NOT NULL DEFAULT '{}',
    max_km integer,
    max_jahre integer,
    emails text[] NOT NULL DEFAULT '{}',
    felder jsonb NOT NULL DEFAULT '{}',
    gelesen_am timestamptz NOT NULL DEFAULT now(),
    UNIQUE (konto_id, schluessel)
);
CREATE INDEX angebot_haendler_person ON angebot_haendler (firma_id, konto_id, name);
ALTER TABLE angebot_haendler ENABLE ROW LEVEL SECURITY;
ALTER TABLE angebot_haendler FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON angebot_haendler
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON angebot_haendler TO obtru_app;

-- Wo die Händler stehen: die Seite im Portal und der Reiter (die gespeicherte Ansicht) darauf.
-- crm_bcc: die Blindkopie-Adresse des CRM (etwa 7986410@bcc.hubspot.com), je Person, damit gesendete Mails beim Deal stehen.
ALTER TABLE angebot_einstellungen
    ADD COLUMN haendler_adresse text NOT NULL DEFAULT '',
    ADD COLUMN haendler_ansicht text NOT NULL DEFAULT '',
    ADD COLUMN haendler_gelesen_am timestamptz,
    ADD COLUMN crm_bcc text NOT NULL DEFAULT '';
