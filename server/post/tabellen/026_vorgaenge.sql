-- Vorgänge: eine gesendete Mail, auf die eine Antwort gebraucht wird. Obtru behält sie im Blick,
-- fasst nach einer Frist nach (immer erst nach dem Ja der Person) und hört nach einigen Versuchen auf.
-- status: wartet (auf Antwort) -> entwurf (Nachfassen liegt zur Freigabe) -> wartet ... -> erledigt | beendet
CREATE TABLE post_vorgaenge (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    status text NOT NULL DEFAULT 'wartet' CHECK (status IN ('wartet', 'entwurf', 'erledigt', 'beendet')),
    faden text NOT NULL DEFAULT '',
    betreff text NOT NULL DEFAULT '',
    an jsonb NOT NULL DEFAULT '[]',
    an_name text NOT NULL DEFAULT '',
    seit timestamptz NOT NULL DEFAULT now(),
    frist_tage integer NOT NULL DEFAULT 3 CHECK (frist_tage BETWEEN 1 AND 30),
    faellig_am date NOT NULL,
    versuche integer NOT NULL DEFAULT 0,
    hoechstens integer NOT NULL DEFAULT 2 CHECK (hoechstens BETWEEN 0 AND 5),
    entwurf_id uuid,
    verlauf jsonb NOT NULL DEFAULT '[]',
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    abgeschlossen_am timestamptz
);
CREATE INDEX post_vorgaenge_person ON post_vorgaenge (firma_id, konto_id, status);
ALTER TABLE post_vorgaenge ENABLE ROW LEVEL SECURITY;
ALTER TABLE post_vorgaenge FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON post_vorgaenge
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON post_vorgaenge TO obtru_app;

-- Beim Senden eines Entwurfs gleich einen Vorgang anlegen, wenn die Person das will.
ALTER TABLE post_entwuerfe ADD COLUMN im_blick boolean NOT NULL DEFAULT false;
-- Ein Nachfass-Entwurf gehört zu einem Vorgang. Wird er gesendet, wartet der Vorgang erneut.
ALTER TABLE post_entwuerfe ADD COLUMN vorgang_id uuid;
