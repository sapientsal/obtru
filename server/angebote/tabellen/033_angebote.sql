-- Angebotslisten (etwa Wagenlisten eines Lieferanten): aus Gmail-Anhängen oder hochgeladen.
-- daten ist die Originaldatei: Sie geht später unverändert als Anhang an die Händler.
-- fahrzeuge sind die gelesenen Zeilen in einheitlicher Form, zusammenfassung der Überblick.
CREATE TABLE angebot_listen (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    name text NOT NULL CHECK (char_length(name) BETWEEN 1 AND 200),
    typ text NOT NULL,
    daten bytea NOT NULL,
    quelle text NOT NULL CHECK (quelle IN ('gmail', 'hochgeladen')),
    mail_kennung text NOT NULL DEFAULT '',
    mail_betreff text NOT NULL DEFAULT '',
    eingegangen_am timestamptz NOT NULL DEFAULT now(),
    fahrzeuge jsonb NOT NULL DEFAULT '[]',
    zusammenfassung jsonb NOT NULL DEFAULT '{}',
    fehler text NOT NULL DEFAULT '',
    UNIQUE (konto_id, mail_kennung, name)
);
CREATE INDEX angebot_listen_person ON angebot_listen (firma_id, konto_id, eingegangen_am DESC);
ALTER TABLE angebot_listen ENABLE ROW LEVEL SECURITY;
ALTER TABLE angebot_listen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON angebot_listen
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON angebot_listen TO obtru_app;

-- Von wem die Listen per Mail kommen (Adresse oder Domain), je Person.
CREATE TABLE angebot_einstellungen (
    konto_id uuid PRIMARY KEY REFERENCES konten (id) ON DELETE CASCADE,
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    listen_von text NOT NULL DEFAULT '',
    zuletzt_abgerufen_am timestamptz
);
ALTER TABLE angebot_einstellungen ENABLE ROW LEVEL SECURITY;
ALTER TABLE angebot_einstellungen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON angebot_einstellungen
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON angebot_einstellungen TO obtru_app;
