-- Meetings: was besprochen wurde und was Obtru daraus mitgenommen hat.
--
-- Ein Meeting gehört der Person, die es gestartet oder nacherzählt hat
-- (konto_id). Nur sie sieht es. Der Ton wird nie gespeichert, nur die
-- Mitschrift als Liste aus {"wer": ..., "text": ...}.
-- status: laeuft -> wird_sortiert -> bereit -> freigegeben (oder fehler)
CREATE TABLE meetings (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    titel text NOT NULL DEFAULT '' CHECK (char_length(titel) <= 200),
    art text NOT NULL CHECK (art IN ('nacherzaehlt', 'vor_ort')),
    status text NOT NULL CHECK (status IN ('laeuft', 'wird_sortiert', 'bereit', 'freigegeben', 'fehler')),
    mitschrift jsonb NOT NULL DEFAULT '[]',
    dauer_sekunden integer NOT NULL DEFAULT 0,
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    geaendert_am timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX meetings_person ON meetings (firma_id, konto_id, erstellt_am DESC);
ALTER TABLE meetings ENABLE ROW LEVEL SECURITY;
ALTER TABLE meetings FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON meetings
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON meetings TO obtru_app;

-- Die einzelnen Punkte aus einem Meeting. Sie gelten erst nach der Freigabe.
-- fuer_konto_id: die Person aus der Firma, falls erkannt. fuer_name: der
-- genannte Name, falls die Person nicht in der Firma ist.
CREATE TABLE meeting_punkte (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    meeting_id uuid NOT NULL REFERENCES meetings (id) ON DELETE CASCADE,
    art text NOT NULL CHECK (art IN ('entscheidung', 'aufgabe', 'zusage', 'vorschlag')),
    text text NOT NULL CHECK (char_length(text) BETWEEN 1 AND 600),
    fuer_konto_id uuid REFERENCES konten (id) ON DELETE SET NULL,
    fuer_name text NOT NULL DEFAULT '' CHECK (char_length(fuer_name) <= 80),
    faellig_am date,
    reihenfolge integer NOT NULL DEFAULT 0
);
CREATE INDEX meeting_punkte_meeting ON meeting_punkte (firma_id, meeting_id);
ALTER TABLE meeting_punkte ENABLE ROW LEVEL SECURITY;
ALTER TABLE meeting_punkte FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON meeting_punkte
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON meeting_punkte TO obtru_app;
