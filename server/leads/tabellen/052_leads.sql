-- Lead-Recherche (Entscheidung 041), Schritt 1: Produktprofil der Firma und Recherche-Aufträge mit Suchplan.

-- Das Produktprofil: was die Firma anbietet und wen sie sucht. Eins je Firma; jeder neue Auftrag baut darauf auf.
CREATE TABLE lead_profile (
    firma_id uuid NOT NULL PRIMARY KEY REFERENCES firmen (id) ON DELETE CASCADE,
    angebot text NOT NULL DEFAULT '' CHECK (char_length(angebot) <= 600),
    zielkunden text NOT NULL DEFAULT '' CHECK (char_length(zielkunden) <= 600),
    gebiet text NOT NULL DEFAULT '' CHECK (char_length(gebiet) <= 300),
    ausschluesse text NOT NULL DEFAULT '' CHECK (char_length(ausschluesse) <= 600),
    geaendert_von uuid REFERENCES konten (id) ON DELETE SET NULL,
    geaendert_am timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE lead_profile ENABLE ROW LEVEL SECURITY;
ALTER TABLE lead_profile FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON lead_profile
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON lead_profile TO obtru_app;

-- Ein Recherche-Auftrag: was die Person sucht (auftrag) und wie Obtru suchen will (plan). Gesucht wird erst nach ihrem Ja.
-- status: entwurf (wartet auf das Ja), bestaetigt, laeuft, fertig, fehler, gestoppt, verworfen. stufe: schnell oder gruendlich.
-- hinweise: was Obtru aus dem Plan gestrichen hat oder nicht kann, in Sätzen für die Person.
CREATE TABLE lead_auftraege (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    frage text NOT NULL CHECK (char_length(frage) BETWEEN 1 AND 2000),
    auftrag jsonb NOT NULL,
    plan jsonb NOT NULL,
    hinweise jsonb NOT NULL DEFAULT '[]',
    stufe text CHECK (stufe IN ('schnell', 'gruendlich')),
    status text NOT NULL DEFAULT 'entwurf' CHECK (status IN ('entwurf', 'bestaetigt', 'laeuft', 'fertig', 'fehler', 'gestoppt', 'verworfen')),
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    bestaetigt_am timestamptz
);
CREATE INDEX lead_auftraege_person ON lead_auftraege (firma_id, konto_id, erstellt_am DESC);
ALTER TABLE lead_auftraege ENABLE ROW LEVEL SECURITY;
ALTER TABLE lead_auftraege FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON lead_auftraege
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON lead_auftraege TO obtru_app;
