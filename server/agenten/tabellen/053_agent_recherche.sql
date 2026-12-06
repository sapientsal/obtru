-- Der Recherche-Agent (Entscheidung 041): sucht im Internet nach Leads, mit Stopp-Knopf wie die anderen.
ALTER TABLE agent_laeufe DROP CONSTRAINT agent_laeufe_agent_check;
ALTER TABLE agent_laeufe ADD CONSTRAINT agent_laeufe_agent_check CHECK (agent IN ('post', 'browser', 'schreib', 'recherche'));
