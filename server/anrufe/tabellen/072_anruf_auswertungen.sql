-- Die Auswertung eines aufgenommenen Anrufs (Entscheidung 049): Coaching für die Person, die telefoniert hat.
--
-- Sie gehört der Person (konto_id) und nur sie sieht sie. Der Anruf selbst (Mitschrift, Punkte) liegt bei den
-- Meetings; wird er gelöscht, verschwindet die Auswertung mit. Der Ton wird nie gespeichert.
-- status: laeuft -> fertig (oder fehler, oder zu_kurz, wenn es nichts auszuwerten gab)
CREATE TABLE anruf_auswertungen (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    meeting_id uuid NOT NULL UNIQUE REFERENCES meetings (id) ON DELETE CASCADE,
    status text NOT NULL CHECK (status IN ('laeuft', 'fertig', 'fehler', 'zu_kurz')),
    auswertung jsonb NOT NULL DEFAULT '{}',
    kennzahlen jsonb NOT NULL DEFAULT '{}',
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    geaendert_am timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX anruf_auswertungen_person ON anruf_auswertungen (firma_id, konto_id, erstellt_am DESC);
ALTER TABLE anruf_auswertungen ENABLE ROW LEVEL SECURITY;
ALTER TABLE anruf_auswertungen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON anruf_auswertungen
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON anruf_auswertungen TO obtru_app;
