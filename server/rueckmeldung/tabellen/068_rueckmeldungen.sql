-- Rückmeldungen aus der Testphase (Entscheidung 047): Wer in der Testphase ist, kann Obtru im Gespräch sagen, was falsch war.
-- Gespeichert wird der Satz der Person und ein Ausschnitt drumherum, damit die Entwicklung den Fall nachstellen kann.
CREATE TABLE rueckmeldung_testphase (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL UNIQUE REFERENCES konten (id) ON DELETE CASCADE,
    seit timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE rueckmeldung_testphase ENABLE ROW LEVEL SECURITY;
ALTER TABLE rueckmeldung_testphase FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON rueckmeldung_testphase
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON rueckmeldung_testphase TO obtru_app;

CREATE TABLE rueckmeldungen (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    text text NOT NULL CHECK (char_length(text) BETWEEN 1 AND 1000),
    ausschnitt jsonb NOT NULL DEFAULT '{}',
    status text NOT NULL DEFAULT 'neu' CHECK (status IN ('neu', 'gesehen', 'erledigt')),
    notiz text NOT NULL DEFAULT '',
    erstellt_am timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX rueckmeldungen_person ON rueckmeldungen (firma_id, konto_id, erstellt_am DESC);
ALTER TABLE rueckmeldungen ENABLE ROW LEVEL SECURITY;
ALTER TABLE rueckmeldungen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON rueckmeldungen
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON rueckmeldungen TO obtru_app;
