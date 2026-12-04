-- Protokoll: Jede Aktion wird festgehalten. Einträge lassen sich nicht ändern oder löschen.
CREATE TABLE protokoll (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid REFERENCES konten (id) ON DELETE SET NULL,
    zeit timestamptz NOT NULL DEFAULT now(),
    modul text NOT NULL,
    aktion text NOT NULL,
    ergebnis text NOT NULL DEFAULT 'ok' CHECK (ergebnis IN ('ok', 'fehler', 'abgelehnt')),
    dauer_ms integer,
    kosten_cent integer NOT NULL DEFAULT 0,
    einzelheiten jsonb NOT NULL DEFAULT '{}'
);
CREATE INDEX protokoll_firma_zeit ON protokoll (firma_id, zeit DESC);
ALTER TABLE protokoll ENABLE ROW LEVEL SECURITY;
ALTER TABLE protokoll FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON protokoll
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT ON protokoll TO obtru_app;
