-- Mails an Händler mit passenden Angebotslisten. Eine Mail je Händler, mit allen passenden Listen der Woche als Anhang.
-- status: entwurf (geschrieben, wartet auf das Ja), freigegeben (Ja gegeben, wird gesendet), gesendet, verworfen, fehler.
-- Gesendet wird nur, was ein Mensch freigegeben hat (freigegeben_von). Der Text der Mail landet nie im Protokoll.
CREATE TABLE angebot_mails (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    haendler_id uuid REFERENCES angebot_haendler (id) ON DELETE SET NULL,
    haendler_name text NOT NULL,
    an text NOT NULL,
    betreff text NOT NULL CHECK (char_length(betreff) BETWEEN 1 AND 300),
    text text NOT NULL CHECK (char_length(text) BETWEEN 1 AND 20000),
    listen uuid[] NOT NULL DEFAULT '{}',
    stueck integer NOT NULL DEFAULT 0,
    status text NOT NULL DEFAULT 'entwurf' CHECK (status IN ('entwurf', 'freigegeben', 'gesendet', 'verworfen', 'fehler')),
    fehler text NOT NULL DEFAULT '',
    message_id text NOT NULL DEFAULT '',
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    freigegeben_am timestamptz,
    freigegeben_von uuid REFERENCES konten (id) ON DELETE SET NULL,
    gesendet_am timestamptz
);
CREATE INDEX angebot_mails_person ON angebot_mails (firma_id, konto_id, status, erstellt_am DESC);
ALTER TABLE angebot_mails ENABLE ROW LEVEL SECURITY;
ALTER TABLE angebot_mails FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON angebot_mails
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON angebot_mails TO obtru_app;

-- Aus welcher Zuordnung eine Mail wurde. So bekommt kein Händler dieselbe Liste zweimal.
ALTER TABLE angebot_zuordnungen ADD COLUMN mail_id uuid REFERENCES angebot_mails (id) ON DELETE SET NULL;
