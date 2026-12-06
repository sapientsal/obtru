-- Antworten der Händler auf die Mails mit Angebotslisten, eingeordnet: interessiert, frage, abmelden, abwesend, sonstiges.
-- Gespeichert wird nur ein Auszug (höchstens 1000 Zeichen) und eine Zusammenfassung, nicht die ganze Mail.
CREATE TABLE angebot_antworten (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    mail_id uuid REFERENCES angebot_mails (id) ON DELETE SET NULL,
    haendler_id uuid REFERENCES angebot_haendler (id) ON DELETE SET NULL,
    haendler_name text NOT NULL,
    von text NOT NULL,
    betreff text NOT NULL DEFAULT '',
    auszug text NOT NULL DEFAULT '',
    art text NOT NULL CHECK (art IN ('interessiert', 'frage', 'abmelden', 'abwesend', 'sonstiges')),
    zusammenfassung text NOT NULL DEFAULT '',
    message_id text NOT NULL,
    erhalten_am timestamptz NOT NULL,
    erledigt boolean NOT NULL DEFAULT false,
    UNIQUE (konto_id, message_id)
);
CREATE INDEX angebot_antworten_person ON angebot_antworten (firma_id, konto_id, erhalten_am DESC);
ALTER TABLE angebot_antworten ENABLE ROW LEVEL SECURITY;
ALTER TABLE angebot_antworten FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON angebot_antworten
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON angebot_antworten TO obtru_app;

-- Wer keine Listen mehr will. Bleibt, auch wenn die Händler neu gelesen werden.
CREATE TABLE angebot_abmeldungen (
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    email text NOT NULL,
    seit timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (konto_id, email)
);
ALTER TABLE angebot_abmeldungen ENABLE ROW LEVEL SECURITY;
ALTER TABLE angebot_abmeldungen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON angebot_abmeldungen
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON angebot_abmeldungen TO obtru_app;
