-- Fragen an ein Portal (zum Beispiel „Wie viele Verträge gestern?“) und was Obtru dort gefunden hat.
-- status: laeuft -> fertig | fehler
CREATE TABLE portal_anfragen (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    portal text NOT NULL,
    frage text NOT NULL CHECK (char_length(frage) BETWEEN 1 AND 600),
    status text NOT NULL DEFAULT 'laeuft' CHECK (status IN ('laeuft', 'fertig', 'fehler')),
    schritt text NOT NULL DEFAULT '',
    antwort text NOT NULL DEFAULT '',
    quelle text NOT NULL DEFAULT '',
    fehler text NOT NULL DEFAULT '',
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    fertig_am timestamptz
);
CREATE INDEX portal_anfragen_person ON portal_anfragen (firma_id, konto_id, erstellt_am DESC);
ALTER TABLE portal_anfragen ENABLE ROW LEVEL SECURITY;
ALTER TABLE portal_anfragen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON portal_anfragen
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON portal_anfragen TO obtru_app;

-- Was Obtru über die Seiten eines Portals gelernt hat: wo was steht. Damit findet er beim nächsten Mal
-- direkt hin. fingerabdruck sind die Überschriften und Menüpunkte: ändern sie sich, hat sich das Portal verändert.
CREATE TABLE portal_seiten (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    portal text NOT NULL,
    adresse text NOT NULL,
    titel text NOT NULL DEFAULT '',
    inhalt text NOT NULL DEFAULT '',
    fingerabdruck text NOT NULL DEFAULT '',
    gesehen_am timestamptz NOT NULL DEFAULT now(),
    veraendert_am timestamptz,
    UNIQUE (konto_id, portal, adresse)
);
ALTER TABLE portal_seiten ENABLE ROW LEVEL SECURITY;
ALTER TABLE portal_seiten FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON portal_seiten
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON portal_seiten TO obtru_app;
