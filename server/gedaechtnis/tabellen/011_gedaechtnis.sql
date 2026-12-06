-- Das Gedächtnis: was Obtru über eine Person und über die Firma weiß.
--
-- bereich 'ich':   gehört einer Person (konto_id). Nur sie sieht und ändert es.
-- bereich 'firma': gilt für die ganze Firma (konto_id leer). Ein Vorschlag
--                  wird erst mit Freigabe durch die Leitung zur Regel.
CREATE TABLE gedaechtnis (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid REFERENCES konten (id) ON DELETE CASCADE,
    von_konto_id uuid REFERENCES konten (id) ON DELETE SET NULL,
    bereich text NOT NULL CHECK (bereich IN ('ich', 'firma')),
    art text NOT NULL,
    text text NOT NULL CHECK (char_length(text) BETWEEN 1 AND 600),
    begruendung text NOT NULL DEFAULT '' CHECK (char_length(begruendung) <= 400),
    herkunft text NOT NULL CHECK (herkunft IN ('kennenlernen', 'nebenbei', 'gesagt', 'uebernommen', 'getippt')),
    status text NOT NULL DEFAULT 'gilt' CHECK (status IN ('gilt', 'vorschlag')),
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    geaendert_am timestamptz NOT NULL DEFAULT now(),
    CHECK ((bereich = 'ich') = (konto_id IS NOT NULL))
);
CREATE INDEX gedaechtnis_person ON gedaechtnis (firma_id, konto_id);
ALTER TABLE gedaechtnis ENABLE ROW LEVEL SECURITY;
ALTER TABLE gedaechtnis FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON gedaechtnis
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON gedaechtnis TO obtru_app;
