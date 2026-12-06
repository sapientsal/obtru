-- Mehrere Postfächer je Person (Entscheidung 044): Jede Mail, jeder Termin und jeder Entwurf weiß, zu welchem Postfach er gehört.
-- Wird ein Postfach getrennt, verschwinden seine Mails und Termine mit ihm. Ein Entwurf bleibt, verliert aber sein Postfach.
-- Was schon da ist, gehört zum bisherigen (Haupt-)Postfach.
ALTER TABLE post_mails ADD COLUMN verbindung_id uuid REFERENCES verbindungen (id) ON DELETE CASCADE;
UPDATE post_mails m SET verbindung_id = v.id FROM verbindungen v
    WHERE v.konto_id = m.konto_id AND v.fach = '' AND v.adapter = CASE WHEN m.fremd_id LIKE 'gmail:%' THEN 'gmail' ELSE 'outlook' END;
CREATE INDEX post_mails_postfach ON post_mails (verbindung_id);

ALTER TABLE post_termine ADD COLUMN verbindung_id uuid REFERENCES verbindungen (id) ON DELETE CASCADE;
UPDATE post_termine t SET verbindung_id = (
    SELECT v.id FROM verbindungen v WHERE v.konto_id = t.konto_id AND v.fach = '' AND v.adapter IN ('outlook', 'google_kalender')
    ORDER BY v.adapter DESC LIMIT 1);

ALTER TABLE post_entwuerfe ADD COLUMN verbindung_id uuid REFERENCES verbindungen (id) ON DELETE SET NULL;
