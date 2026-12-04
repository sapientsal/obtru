-- Termine, die Obtru aus dem Gespräch vorschlägt (Entscheidung 036). Eingetragen wird erst nach dem Ja.
-- aktion: anlegen, aendern, absagen. bezug_fremd_id: der bestehende Termin beim Ändern oder Absagen.
-- kalender: wo er hingehört (outlook, google) oder datei (ohne verbundenen Kalender: .ics zum Übernehmen).
-- Zeiten in deutscher Zeit ohne Zeitzone, wie in post_termine.
CREATE TABLE termin_vorschlaege (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    aktion text NOT NULL CHECK (aktion IN ('anlegen', 'aendern', 'absagen')),
    titel text NOT NULL CHECK (char_length(titel) BETWEEN 1 AND 200),
    beginn timestamp NOT NULL,
    ende timestamp NOT NULL CHECK (ende > beginn),
    ganztag boolean NOT NULL DEFAULT false,
    ort text NOT NULL DEFAULT '' CHECK (char_length(ort) <= 200),
    teilnehmer text[] NOT NULL DEFAULT '{}',
    notiz text NOT NULL DEFAULT '' CHECK (char_length(notiz) <= 2000),
    bezug_fremd_id text NOT NULL DEFAULT '',
    bezug_titel text NOT NULL DEFAULT '',
    kalender text NOT NULL CHECK (kalender IN ('outlook', 'google', 'datei')),
    ueberschneidungen jsonb NOT NULL DEFAULT '[]',
    status text NOT NULL DEFAULT 'wartet' CHECK (status IN ('wartet', 'eingetragen', 'verworfen', 'fehler')),
    freigabe_id uuid,
    fremd_id text NOT NULL DEFAULT '',
    fehler text NOT NULL DEFAULT '',
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    erledigt_am timestamptz
);
CREATE INDEX termin_vorschlaege_person ON termin_vorschlaege (firma_id, konto_id, status, erstellt_am DESC);
ALTER TABLE termin_vorschlaege ENABLE ROW LEVEL SECURITY;
ALTER TABLE termin_vorschlaege FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON termin_vorschlaege
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON termin_vorschlaege TO obtru_app;
