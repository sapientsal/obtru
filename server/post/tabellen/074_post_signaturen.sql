-- Die Signatur je Postfach (Entscheidung 051): aus den eigenen gesendeten Mails abgelesen, von der Person einmal bestätigt.
-- status: vorschlag (erkannt, wartet auf das Ja) -> bestaetigt (wird angehängt) | aus (soll nicht angehängt werden) | keine (nichts erkannt)
-- bilder: die eingebetteten Bilder der Signatur (Logo), je cid, name, typ und Inhalt.
CREATE TABLE post_signaturen (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    verbindung_id uuid NOT NULL UNIQUE REFERENCES verbindungen (id) ON DELETE CASCADE,
    status text NOT NULL DEFAULT 'vorschlag' CHECK (status IN ('vorschlag', 'bestaetigt', 'aus', 'keine')),
    html text NOT NULL DEFAULT '' CHECK (char_length(html) <= 20000),
    text text NOT NULL DEFAULT '' CHECK (char_length(text) <= 4000),
    bilder jsonb NOT NULL DEFAULT '[]',
    erkannt_am timestamptz NOT NULL DEFAULT now(),
    bestaetigt_am timestamptz
);
ALTER TABLE post_signaturen ENABLE ROW LEVEL SECURITY;
ALTER TABLE post_signaturen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON post_signaturen
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON post_signaturen TO obtru_app;
