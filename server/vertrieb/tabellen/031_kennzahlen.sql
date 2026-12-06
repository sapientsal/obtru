-- Kennzahlen aus dem CRM, mit Datum: der Verlauf, aus dem Vergleiche, Trends und Hochrechnungen entstehen.
-- tag ist der Tag, für den die Zahl gilt: bei „_tag“ der Tag selbst, bei „_woche“ der Montag, bei „_monat“ der Erste,
-- bei Beständen (freie Gebiete, zu prüfende Verträge) der Tag, an dem sie gelesen wurden.
CREATE TABLE vertrieb_kennzahlen (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    schluessel text NOT NULL,
    tag date NOT NULL,
    wert numeric NOT NULL,
    quelle text NOT NULL DEFAULT '',
    geholt_am timestamptz NOT NULL DEFAULT now(),
    UNIQUE (konto_id, schluessel, tag)
);
CREATE INDEX vertrieb_kennzahlen_verlauf ON vertrieb_kennzahlen (firma_id, konto_id, schluessel, tag DESC);
ALTER TABLE vertrieb_kennzahlen ENABLE ROW LEVEL SECURITY;
ALTER TABLE vertrieb_kennzahlen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON vertrieb_kennzahlen
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON vertrieb_kennzahlen TO obtru_app;

-- Wann zuletzt Kennzahlen herausgezogen wurden, damit das nicht öfter als nötig geschieht (es kostet einen KI-Aufruf).
CREATE TABLE vertrieb_erfassungen (
    konto_id uuid PRIMARY KEY REFERENCES konten (id) ON DELETE CASCADE,
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    zuletzt_am timestamptz NOT NULL DEFAULT now(),
    ergebnis text NOT NULL DEFAULT ''
);
ALTER TABLE vertrieb_erfassungen ENABLE ROW LEVEL SECURITY;
ALTER TABLE vertrieb_erfassungen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON vertrieb_erfassungen
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON vertrieb_erfassungen TO obtru_app;
