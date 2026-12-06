-- Die Chronik je Monat (Entscheidung 037, Baustein 5): eine kurze Zusammenfassung, was in dem Monat wichtig war.
-- Sie bleibt, solange jemand Kunde ist, auch wenn der Wortlaut der Gespräche nach 12 Monaten gelöscht wird.
-- monat: der erste Tag des Monats.
CREATE TABLE gedaechtnis_chronik (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    monat date NOT NULL CHECK (extract(day FROM monat) = 1),
    text text NOT NULL CHECK (char_length(text) BETWEEN 1 AND 1500),
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    UNIQUE (konto_id, monat)
);
CREATE INDEX gedaechtnis_chronik_person ON gedaechtnis_chronik (firma_id, konto_id, monat DESC);
ALTER TABLE gedaechtnis_chronik ENABLE ROW LEVEL SECURITY;
ALTER TABLE gedaechtnis_chronik FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON gedaechtnis_chronik
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON gedaechtnis_chronik TO obtru_app;
