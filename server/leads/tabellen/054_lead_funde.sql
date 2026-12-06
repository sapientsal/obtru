-- Lead-Recherche (Entscheidung 041), Schritt 2: was der Signal-Finder gefunden hat.

-- Was aus einem Auftrag wurde: ein Satz zum Ergebnis, die Kosten und wann er fertig war.
ALTER TABLE lead_auftraege ADD COLUMN ergebnis text NOT NULL DEFAULT '';
ALTER TABLE lead_auftraege ADD COLUMN kosten_mikro bigint NOT NULL DEFAULT 0;
ALTER TABLE lead_auftraege ADD COLUMN fertig_am timestamptz;

-- Ein Fund: eine Firma oder ein Ort mit „Warum jetzt“. schluessel: woran derselbe Fund wiedererkannt wird (Domain oder Name).
-- quellen: Liste aus {url, titel, zitat, datum, geprueft}. geprueft heißt: Das Programm hat das Zitat auf der Seite gefunden.
-- stufe: belegt (zwei geprüfte Quellen), einfach (eine), vermutet (keine geprüfte). status: neu oder verworfen.
-- Funde ohne Kontakt löscht Obtru nach 30 Tagen (Entscheidung 041).
CREATE TABLE lead_funde (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    auftrag_id uuid NOT NULL REFERENCES lead_auftraege (id) ON DELETE CASCADE,
    art text NOT NULL CHECK (art IN ('firma', 'ort')),
    schluessel text NOT NULL CHECK (char_length(schluessel) BETWEEN 1 AND 200),
    name text NOT NULL CHECK (char_length(name) BETWEEN 1 AND 200),
    ort text NOT NULL DEFAULT '' CHECK (char_length(ort) <= 120),
    website text NOT NULL DEFAULT '' CHECK (char_length(website) <= 200),
    signal text NOT NULL DEFAULT '' CHECK (char_length(signal) <= 200),
    warum_jetzt text NOT NULL CHECK (char_length(warum_jetzt) BETWEEN 1 AND 500),
    datum date,
    quellen jsonb NOT NULL DEFAULT '[]',
    stufe text NOT NULL DEFAULT 'vermutet' CHECK (stufe IN ('belegt', 'einfach', 'vermutet')),
    status text NOT NULL DEFAULT 'neu' CHECK (status IN ('neu', 'verworfen')),
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    UNIQUE (auftrag_id, art, schluessel)
);
CREATE INDEX lead_funde_person ON lead_funde (firma_id, konto_id, erstellt_am DESC);
ALTER TABLE lead_funde ENABLE ROW LEVEL SECURITY;
ALTER TABLE lead_funde FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON lead_funde
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON lead_funde TO obtru_app;
