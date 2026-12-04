-- Marktpreis-Vergleich einer Angebotsliste: je Modellgruppe der Listenpreis neben den Preisen vergleichbarer Inserate
-- aus dem Internet (Websuche). ergebnis: {gruppen: [...], hinweis}. Eine Schätzung, kein Gutachten.
CREATE TABLE angebot_marktvergleiche (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    liste_id uuid NOT NULL REFERENCES angebot_listen (id) ON DELETE CASCADE,
    status text NOT NULL DEFAULT 'laeuft' CHECK (status IN ('laeuft', 'fertig', 'fehler')),
    ergebnis jsonb NOT NULL DEFAULT '{}',
    fehler text NOT NULL DEFAULT '',
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    fertig_am timestamptz
);
CREATE INDEX angebot_marktvergleiche_liste ON angebot_marktvergleiche (firma_id, liste_id, erstellt_am DESC);
ALTER TABLE angebot_marktvergleiche ENABLE ROW LEVEL SECURITY;
ALTER TABLE angebot_marktvergleiche FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON angebot_marktvergleiche
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON angebot_marktvergleiche TO obtru_app;
