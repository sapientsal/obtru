-- Die Websites, auf denen Obtru für eine Person schon gearbeitet hat (Entscheidung 046). Damit kennt er „das CRM“ beim Namen,
-- und die Spracherkennung hört die Namen dieser Seiten besser. Gespeichert werden nur Rechner und Seitentitel, kein Inhalt.
CREATE TABLE erweiterung_orte (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    bereich text NOT NULL CHECK (char_length(bereich) BETWEEN 3 AND 253),
    titel text NOT NULL DEFAULT '',
    anzahl integer NOT NULL DEFAULT 1,
    zuletzt timestamptz NOT NULL DEFAULT now(),
    UNIQUE (konto_id, bereich)
);
CREATE INDEX erweiterung_orte_person ON erweiterung_orte (firma_id, konto_id, zuletzt DESC);
ALTER TABLE erweiterung_orte ENABLE ROW LEVEL SECURITY;
ALTER TABLE erweiterung_orte FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON erweiterung_orte
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON erweiterung_orte TO obtru_app;
