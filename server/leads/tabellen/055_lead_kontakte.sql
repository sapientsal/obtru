-- Lead-Recherche (Entscheidung 041), Schritt 3: Kontakt-Recherche je Firma.

-- Am Fund: die Zentrale, der Gesprächseinstieg und wie weit die Kontakt-Recherche ist.
-- kontakt_stand: '' (noch nicht gesucht), laeuft, gefunden, nichts, fehler. kontakt_geprueft_am: für die Prüfung alle 90 Tage.
ALTER TABLE lead_funde ADD COLUMN zentrale text NOT NULL DEFAULT '' CHECK (char_length(zentrale) <= 60);
ALTER TABLE lead_funde ADD COLUMN zentrale_geprueft boolean NOT NULL DEFAULT false;
ALTER TABLE lead_funde ADD COLUMN gespraechseinstieg text NOT NULL DEFAULT '' CHECK (char_length(gespraechseinstieg) <= 600);
ALTER TABLE lead_funde ADD COLUMN kontakt_stand text NOT NULL DEFAULT '' CHECK (kontakt_stand IN ('', 'laeuft', 'gefunden', 'nichts', 'fehler'));
ALTER TABLE lead_funde ADD COLUMN kontakt_geprueft_am timestamptz;

-- Zuständige Personen einer Firma, nur aus öffentlichen, geschäftlichen Angaben (Website der Firma, Pressemitteilungen).
-- name_geprueft, telefon_geprueft: Das Programm hat die Angabe auf der Quellseite gefunden.
-- email_stufe: belegt (steht auf der Seite), vermutet (aus einem Muster abgeleitet, wird nie automatisch benutzt) oder leer.
CREATE TABLE lead_kontakte (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    fund_id uuid NOT NULL REFERENCES lead_funde (id) ON DELETE CASCADE,
    name text NOT NULL CHECK (char_length(name) BETWEEN 1 AND 120),
    rolle text NOT NULL DEFAULT '' CHECK (char_length(rolle) <= 160),
    abteilung text NOT NULL DEFAULT '' CHECK (char_length(abteilung) <= 120),
    telefon text NOT NULL DEFAULT '' CHECK (char_length(telefon) <= 60),
    telefon_geprueft boolean NOT NULL DEFAULT false,
    email text NOT NULL DEFAULT '' CHECK (char_length(email) <= 200),
    email_stufe text NOT NULL DEFAULT '' CHECK (email_stufe IN ('', 'belegt', 'vermutet')),
    name_geprueft boolean NOT NULL DEFAULT false,
    quelle_url text NOT NULL DEFAULT '' CHECK (char_length(quelle_url) <= 500),
    zitat text NOT NULL DEFAULT '' CHECK (char_length(zitat) <= 400),
    erstellt_am timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX lead_kontakte_fund ON lead_kontakte (firma_id, fund_id);
ALTER TABLE lead_kontakte ENABLE ROW LEVEL SECURITY;
ALTER TABLE lead_kontakte FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON lead_kontakte
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON lead_kontakte TO obtru_app;
