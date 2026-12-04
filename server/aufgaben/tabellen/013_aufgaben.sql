-- Aufgaben und Zusagen: wer erledigt was bis wann.
--
-- fuer_konto_id: wer die Aufgabe erledigt.
-- von_konto_id:  wer sie angelegt hat oder in wessen Gespräch Obtru sie herausgehört hat.
-- status 'vorschlag': Obtru hat sie nur herausgehört. Sie gilt erst, wenn
--                     die Person aus dem Gespräch sie übernimmt.
-- art 'zusage':  etwas, das jemand einem anderen versprochen hat („Ich melde mich“).
CREATE TABLE aufgaben (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    fuer_konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    von_konto_id uuid REFERENCES konten (id) ON DELETE SET NULL,
    titel text NOT NULL CHECK (char_length(titel) BETWEEN 1 AND 300),
    art text NOT NULL DEFAULT 'aufgabe' CHECK (art IN ('aufgabe', 'zusage')),
    status text NOT NULL DEFAULT 'offen' CHECK (status IN ('offen', 'erledigt', 'vorschlag')),
    herkunft text NOT NULL CHECK (herkunft IN ('getippt', 'gesagt', 'nebenbei')),
    faellig_am date,
    erledigt_am timestamptz,
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    geaendert_am timestamptz NOT NULL DEFAULT now(),
    CHECK ((status = 'erledigt') = (erledigt_am IS NOT NULL))
);
CREATE INDEX aufgaben_person ON aufgaben (firma_id, fuer_konto_id, status);
ALTER TABLE aufgaben ENABLE ROW LEVEL SECURITY;
ALTER TABLE aufgaben FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON aufgaben
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON aufgaben TO obtru_app;
