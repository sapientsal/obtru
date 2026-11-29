-- Mitteilungen aufs Handy (Web-Push, Entscheidung 035).

-- Das Schlüsselpaar, mit dem sich der Server beim Push-Dienst ausweist (VAPID). Eines für den ganzen Server,
-- der private Teil verschlossen mit dem Tresor. Gehört keiner Firma (Ausnahme in pruefung/ausnahmen.toml).
CREATE TABLE push_schluessel (
    nr integer PRIMARY KEY CHECK (nr = 1),
    privat_verschlossen text NOT NULL,
    oeffentlich text NOT NULL,
    erstellt_am timestamptz NOT NULL DEFAULT now()
);
-- Zeilenschutz ohne Regel: Firmen-Verbindungen sehen hier nichts, nur der Server selbst (wie admin_sitzungen).
ALTER TABLE push_schluessel ENABLE ROW LEVEL SECURITY;
ALTER TABLE push_schluessel FORCE ROW LEVEL SECURITY;

-- Je Gerät ein Abo: wohin der Push-Dienst die Mitteilung bringt.
CREATE TABLE push_abos (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    endpunkt text NOT NULL UNIQUE CHECK (char_length(endpunkt) BETWEEN 10 AND 1000),
    p256dh text NOT NULL CHECK (char_length(p256dh) BETWEEN 20 AND 200),
    auth text NOT NULL CHECK (char_length(auth) BETWEEN 10 AND 100),
    geraet text NOT NULL DEFAULT '' CHECK (char_length(geraet) <= 200),
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    zuletzt_am timestamptz
);
CREATE INDEX push_abos_person ON push_abos (firma_id, konto_id);
ALTER TABLE push_abos ENABLE ROW LEVEL SECURITY;
ALTER TABLE push_abos FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON push_abos
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON push_abos TO obtru_app;

-- Was Obtru gemeldet hat. schluessel verhindert, dass dasselbe Ereignis zweimal kommt.
-- status: gesendet, still (Ruhezeit oder Art ausgeschaltet), gedrosselt (zu viele kurz hintereinander), ohne_geraet.
CREATE TABLE mitteilungen (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    art text NOT NULL CHECK (art IN ('briefing', 'braucht_dich', 'antworten', 'fehler', 'probe')),
    titel text NOT NULL CHECK (char_length(titel) BETWEEN 1 AND 120),
    text text NOT NULL DEFAULT '' CHECK (char_length(text) <= 400),
    ziel text NOT NULL DEFAULT 'heute' CHECK (char_length(ziel) <= 40),
    schluessel text NOT NULL CHECK (char_length(schluessel) BETWEEN 1 AND 200),
    status text NOT NULL CHECK (status IN ('gesendet', 'still', 'gedrosselt', 'ohne_geraet')),
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    UNIQUE (konto_id, schluessel)
);
CREATE INDEX mitteilungen_person ON mitteilungen (firma_id, konto_id, erstellt_am DESC);
ALTER TABLE mitteilungen ENABLE ROW LEVEL SECURITY;
ALTER TABLE mitteilungen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON mitteilungen
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON mitteilungen TO obtru_app;

-- Was die Person hören will: ausgeschaltete Arten und die Ruhezeit (deutsche Zeit, ganze Stunden).
CREATE TABLE mitteilung_einstellungen (
    konto_id uuid PRIMARY KEY REFERENCES konten (id) ON DELETE CASCADE,
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    aus text[] NOT NULL DEFAULT '{}',
    ruhe_ab integer NOT NULL DEFAULT 21 CHECK (ruhe_ab BETWEEN 0 AND 23),
    ruhe_bis integer NOT NULL DEFAULT 7 CHECK (ruhe_bis BETWEEN 0 AND 23)
);
ALTER TABLE mitteilung_einstellungen ENABLE ROW LEVEL SECURITY;
ALTER TABLE mitteilung_einstellungen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON mitteilung_einstellungen
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON mitteilung_einstellungen TO obtru_app;
