-- Mail-Entwürfe, die Obtru vorbereitet hat und die auf das Ja der Person warten.
-- Nach dem Senden wird der Text geleert. Die Mail liegt dann im Postfach unter „Gesendet“.
-- status: wird_geschrieben -> offen -> gesendet | verworfen, bei einem Fehler beim Senden: fehler
CREATE TABLE post_entwuerfe (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    status text NOT NULL DEFAULT 'wird_geschrieben'
        CHECK (status IN ('wird_geschrieben', 'offen', 'gesendet', 'verworfen', 'fehler')),
    anlass text NOT NULL DEFAULT '' CHECK (char_length(anlass) <= 600),
    bezug_mail_id uuid REFERENCES post_mails (id) ON DELETE SET NULL,
    bezug_fremd_id text NOT NULL DEFAULT '',
    an jsonb NOT NULL DEFAULT '[]',
    an_name text NOT NULL DEFAULT '',
    betreff text NOT NULL DEFAULT '',
    text text NOT NULL DEFAULT '',
    entwurf_ki text NOT NULL DEFAULT '',
    offene_punkte jsonb NOT NULL DEFAULT '[]',
    freigabe_id uuid,
    fehler text NOT NULL DEFAULT '',
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    gesendet_am timestamptz
);
CREATE INDEX post_entwuerfe_person ON post_entwuerfe (firma_id, konto_id, status);
ALTER TABLE post_entwuerfe ENABLE ROW LEVEL SECURITY;
ALTER TABLE post_entwuerfe FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON post_entwuerfe
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON post_entwuerfe TO obtru_app;
