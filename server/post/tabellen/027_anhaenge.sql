-- Anhänge eingegangener Mails: nur Name, Art und Größe. Der Inhalt bleibt bei Microsoft
-- und wird nur geholt, wenn Obtru ihn zum Antworten braucht.
ALTER TABLE post_mails ADD COLUMN anhaenge jsonb NOT NULL DEFAULT '[]';

-- Dateien, die mit einem Entwurf hinausgehen sollen: von Obtru ausgefüllte Formulare, von der Person
-- hochgeladene Dateien oder Anhänge der ursprünglichen Mail. Sie werden nach dem Senden gelöscht.
-- Bei Formularen: original ist das leere Formular, formular die gefundenen Felder und die eingetragenen
-- Werte. So lässt sich ein Wert ändern und das Formular neu füllen. Eine Unterschrift wird nie einzeln
-- gespeichert, nur im unterschriebenen Formular, bis es gesendet ist.
CREATE TABLE post_entwurf_anhaenge (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    entwurf_id uuid NOT NULL REFERENCES post_entwuerfe (id) ON DELETE CASCADE,
    name text NOT NULL CHECK (char_length(name) BETWEEN 1 AND 200),
    typ text NOT NULL,
    daten bytea NOT NULL,
    original bytea,
    formular jsonb,
    herkunft text NOT NULL CHECK (herkunft IN ('ausgefuellt', 'hochgeladen', 'aus_der_mail')),
    unterschrift_noetig boolean NOT NULL DEFAULT false,
    unterschrieben boolean NOT NULL DEFAULT false,
    unterschrift_feld jsonb,
    hinweis text NOT NULL DEFAULT '',
    erstellt_am timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX post_entwurf_anhaenge_entwurf ON post_entwurf_anhaenge (firma_id, entwurf_id);
ALTER TABLE post_entwurf_anhaenge ENABLE ROW LEVEL SECURITY;
ALTER TABLE post_entwurf_anhaenge FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON post_entwurf_anhaenge
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON post_entwurf_anhaenge TO obtru_app;
