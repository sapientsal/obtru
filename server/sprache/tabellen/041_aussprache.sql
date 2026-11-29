-- Wie die Stimme Wörter sagen soll, die sie sonst falsch ausspricht (BYD, 2trde, Händlernamen …). Je Firma, für alle.
-- gesagt: die Schreibweise, mit der die Stimme das Wort richtig sagt (gleich wort: braucht nichts).
-- quelle: ki (vorgeschlagen und durch Zurückhören geprüft), person (im Gespräch korrigiert; gilt immer vor ki).
-- gehoert: was ein neutraler Zuhörer bei der Prüfung verstanden hat, zum Nachvollziehen.
CREATE TABLE sprache_aussprache (
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    wort text NOT NULL CHECK (char_length(wort) BETWEEN 1 AND 60),
    gesagt text NOT NULL CHECK (char_length(gesagt) BETWEEN 1 AND 120),
    quelle text NOT NULL CHECK (quelle IN ('ki', 'person')),
    gehoert text NOT NULL DEFAULT '',
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (firma_id, wort)
);
ALTER TABLE sprache_aussprache ENABLE ROW LEVEL SECURITY;
ALTER TABLE sprache_aussprache FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON sprache_aussprache
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON sprache_aussprache TO obtru_app;
