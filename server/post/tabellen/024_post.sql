-- Was Obtru aus dem verbundenen Postfach einer Person gelesen hat.
-- Gespeichert wird nur das Nötige: wer, wann, Betreff, eine kurze Zusammenfassung und ob eine
-- Antwort offen ist. Der Text der Mail liegt nicht hier. Er bleibt bei Microsoft.
CREATE TABLE post_mails (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    fremd_id text NOT NULL,
    ordner text NOT NULL CHECK (ordner IN ('eingang', 'gesendet')),
    faden text NOT NULL DEFAULT '',
    betreff text NOT NULL DEFAULT '',
    von_name text NOT NULL DEFAULT '',
    von_email text NOT NULL DEFAULT '',
    an jsonb NOT NULL DEFAULT '[]',
    zeit timestamptz NOT NULL,
    zusammenfassung text NOT NULL DEFAULT '',
    art text NOT NULL DEFAULT 'unklar' CHECK (art IN ('persoenlich', 'rundschreiben', 'automatisch', 'unklar')),
    antwort_offen boolean NOT NULL DEFAULT false,
    UNIQUE (konto_id, fremd_id)
);
CREATE INDEX post_mails_person ON post_mails (firma_id, konto_id, zeit DESC);
ALTER TABLE post_mails ENABLE ROW LEVEL SECURITY;
ALTER TABLE post_mails FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON post_mails
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON post_mails TO obtru_app;

-- Die Termine der nächsten Tage aus dem Kalender der Person. Zeiten in deutscher Ortszeit.
CREATE TABLE post_termine (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    fremd_id text NOT NULL,
    titel text NOT NULL,
    beginn timestamp NOT NULL,
    ende timestamp NOT NULL,
    ganztag boolean NOT NULL DEFAULT false,
    ort text NOT NULL DEFAULT '',
    online boolean NOT NULL DEFAULT false,
    teilnehmer jsonb NOT NULL DEFAULT '[]'
);
CREATE INDEX post_termine_person ON post_termine (firma_id, konto_id, beginn);
ALTER TABLE post_termine ENABLE ROW LEVEL SECURITY;
ALTER TABLE post_termine FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON post_termine
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON post_termine TO obtru_app;
