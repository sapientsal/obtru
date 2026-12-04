-- Die Chrome-Erweiterung (Entscheidung 043): gekoppelte Browser und Aufträge, die auf einen offenen Chrome warten.

-- Ein gekoppelter Browser einer Person. Der Schlüssel der Erweiterung steht nur als Prüfsumme hier.
CREATE TABLE erweiterung_geraete (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    name text NOT NULL DEFAULT 'Chrome' CHECK (char_length(name) BETWEEN 1 AND 80),
    schluessel_hash text NOT NULL UNIQUE,
    gekoppelt_am timestamptz NOT NULL DEFAULT now(),
    zuletzt_gesehen_am timestamptz
);
CREATE INDEX erweiterung_geraete_person ON erweiterung_geraete (firma_id, konto_id);
ALTER TABLE erweiterung_geraete ENABLE ROW LEVEL SECURITY;
ALTER TABLE erweiterung_geraete FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON erweiterung_geraete
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON erweiterung_geraete TO obtru_app;

-- Was die Erweiterung tun soll. art: oeffne. status: wartet (Chrome ist zu), erledigt, fehler, verfallen.
CREATE TABLE erweiterung_auftraege (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    art text NOT NULL CHECK (art IN ('oeffne')),
    adresse text NOT NULL CHECK (char_length(adresse) BETWEEN 1 AND 2000),
    status text NOT NULL DEFAULT 'wartet' CHECK (status IN ('wartet', 'erledigt', 'fehler', 'verfallen')),
    fehler text NOT NULL DEFAULT '' CHECK (char_length(fehler) <= 300),
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    erledigt_am timestamptz
);
CREATE INDEX erweiterung_auftraege_person ON erweiterung_auftraege (firma_id, konto_id, status, erstellt_am);
ALTER TABLE erweiterung_auftraege ENABLE ROW LEVEL SECURITY;
ALTER TABLE erweiterung_auftraege FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON erweiterung_auftraege
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON erweiterung_auftraege TO obtru_app;
