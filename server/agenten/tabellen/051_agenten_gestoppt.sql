-- Ein Lauf kann von der Person gestoppt werden. Das ist kein Fehler und meldet sich nicht aufs Handy.
ALTER TABLE agent_laeufe DROP CONSTRAINT agent_laeufe_status_check;
ALTER TABLE agent_laeufe ADD CONSTRAINT agent_laeufe_status_check CHECK (status IN ('laeuft', 'fertig', 'fehler', 'gestoppt'));
