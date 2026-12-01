-- Nächtliches Aufräumen des Gedächtnisses (Entscheidung 037, Baustein 5).
-- Das Aufräumen ändert nichts selbst: Es legt Vorschläge an, über die die Person entscheidet.
-- art: veraltet (lange nicht bestätigt), abgelaufen (ein Zeitraum im Eintrag ist vorbei), doppelt (zwei Einträge sagen
-- dasselbe; vorschlag ist der gemeinsame Text), widerspruch (zwei können nicht beide stimmen; der erste der eintrag_ids
-- ist der, der nach Meinung des Aufräumens bleibt).
-- konto_id: wem der Vorschlag gehört; leer bei Firmenwissen (dann entscheidet die Leitung).
-- schluessel: verhindert, dass derselbe Vorschlag noch einmal entsteht, auch nachdem er abgelehnt wurde.
-- gefragt_am: an welchem Morgen Obtru im Briefing danach gefragt hat.
CREATE TABLE gedaechtnis_aufraeumen (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid REFERENCES konten (id) ON DELETE CASCADE,
    bereich text NOT NULL CHECK (bereich IN ('ich', 'firma')),
    art text NOT NULL CHECK (art IN ('veraltet', 'abgelaufen', 'doppelt', 'widerspruch')),
    eintrag_ids uuid[] NOT NULL CHECK (cardinality(eintrag_ids) BETWEEN 1 AND 4),
    vorschlag text NOT NULL DEFAULT '' CHECK (char_length(vorschlag) <= 600),
    grund text NOT NULL DEFAULT '' CHECK (char_length(grund) <= 300),
    schluessel text NOT NULL CHECK (char_length(schluessel) BETWEEN 1 AND 300),
    status text NOT NULL DEFAULT 'offen' CHECK (status IN ('offen', 'angenommen', 'abgelehnt', 'erledigt')),
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    entschieden_am timestamptz,
    gefragt_am date,
    CHECK ((bereich = 'ich') = (konto_id IS NOT NULL)),
    UNIQUE (firma_id, schluessel)
);
CREATE INDEX gedaechtnis_aufraeumen_offen ON gedaechtnis_aufraeumen (firma_id, konto_id) WHERE status = 'offen';
ALTER TABLE gedaechtnis_aufraeumen ENABLE ROW LEVEL SECURITY;
ALTER TABLE gedaechtnis_aufraeumen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON gedaechtnis_aufraeumen
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON gedaechtnis_aufraeumen TO obtru_app;
