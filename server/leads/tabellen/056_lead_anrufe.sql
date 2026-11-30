-- Lead-Recherche (Entscheidung 041), Schritt 4: Anrufliste, Anrufergebnisse und die Sperrliste je Firma.

-- Am Fund: seit wann er auf der Anrufliste steht, wann wieder angerufen wird und wie es um ihn steht.
-- anruf_stand: '' (offen), termin, kein_interesse, gesperrt.
ALTER TABLE lead_funde ADD COLUMN auf_liste_seit timestamptz;
ALTER TABLE lead_funde ADD COLUMN wiedervorlage date;
ALTER TABLE lead_funde ADD COLUMN anruf_stand text NOT NULL DEFAULT '' CHECK (anruf_stand IN ('', 'termin', 'kein_interesse', 'gesperrt'));

-- Jeder Anruf, den die Person meldet. Angerufen wird von ihr selbst; Obtru wählt nie von allein.
CREATE TABLE lead_anrufe (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    fund_id uuid NOT NULL REFERENCES lead_funde (id) ON DELETE CASCADE,
    ergebnis text NOT NULL CHECK (ergebnis IN ('nicht_erreicht', 'besetzt', 'mailbox', 'sekretariat', 'termin', 'rueckruf', 'kein_interesse',
                                               'falsche_nummer', 'nicht_mehr_anrufen')),
    notiz text NOT NULL DEFAULT '' CHECK (char_length(notiz) <= 1000),
    erstellt_am timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX lead_anrufe_fund ON lead_anrufe (firma_id, fund_id, erstellt_am DESC);
ALTER TABLE lead_anrufe ENABLE ROW LEVEL SECURITY;
ALTER TABLE lead_anrufe FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON lead_anrufe
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON lead_anrufe TO obtru_app;

-- Die Sperrliste: wen diese Firma nicht mehr anrufen darf. Gilt für alle Personen der Firma, nicht für andere Kunden (041).
-- schluessel: wie beim Fund (Domain oder Name). Bleibt bestehen, auch wenn der Fund gelöscht wird, damit der Wunsch gilt.
CREATE TABLE lead_sperren (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    schluessel text NOT NULL CHECK (char_length(schluessel) BETWEEN 1 AND 200),
    name text NOT NULL CHECK (char_length(name) BETWEEN 1 AND 200),
    telefon text NOT NULL DEFAULT '' CHECK (char_length(telefon) <= 40),
    grund text NOT NULL DEFAULT '' CHECK (char_length(grund) <= 300),
    gesperrt_von uuid REFERENCES konten (id) ON DELETE SET NULL,
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    UNIQUE (firma_id, schluessel)
);
ALTER TABLE lead_sperren ENABLE ROW LEVEL SECURITY;
ALTER TABLE lead_sperren FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON lead_sperren
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON lead_sperren TO obtru_app;
