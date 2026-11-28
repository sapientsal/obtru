-- Was die Agenten tun: jeder Lauf mit Aufgabe, jetzigem Schritt, Fortschritt und Ergebnis.
-- Die Einträge schreibt das Programm an den echten Arbeitsschritten, nicht die KI. So zeigt der Agenten-Tab ehrlich,
-- was geschieht. agent: post, browser oder schreib. Ältere Läufe räumt Obtru nach 30 Tagen weg.
CREATE TABLE agent_laeufe (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    agent text NOT NULL CHECK (agent IN ('post', 'browser', 'schreib')),
    aufgabe text NOT NULL CHECK (char_length(aufgabe) BETWEEN 1 AND 200),
    status text NOT NULL DEFAULT 'laeuft' CHECK (status IN ('laeuft', 'fertig', 'fehler')),
    schritt text NOT NULL DEFAULT '',
    fortschritt integer,
    gesamt integer,
    ergebnis text NOT NULL DEFAULT '',
    fehler text NOT NULL DEFAULT '',
    plan_id uuid,
    begonnen_am timestamptz NOT NULL DEFAULT now(),
    geaendert_am timestamptz NOT NULL DEFAULT now(),
    beendet_am timestamptz
);
CREATE INDEX agent_laeufe_person ON agent_laeufe (firma_id, konto_id, begonnen_am DESC);
ALTER TABLE agent_laeufe ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_laeufe FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON agent_laeufe
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON agent_laeufe TO obtru_app;
