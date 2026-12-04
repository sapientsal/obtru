-- Admin-Seite: gebuchte Module je Firma und Sitzungen des Obtru-Admins.
ALTER TABLE firmen ADD COLUMN module text[] NOT NULL DEFAULT '{}';

-- Gehört keiner Firma. Ohne Zeilen-Regel und ohne Rechte für obtru_app:
-- Aus einer Firmen-Verbindung ist die Tabelle gar nicht erreichbar.
CREATE TABLE admin_sitzungen (
    schluessel_hash text PRIMARY KEY,
    laeuft_ab_am timestamptz NOT NULL,
    erstellt_am timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE admin_sitzungen ENABLE ROW LEVEL SECURITY;
ALTER TABLE admin_sitzungen FORCE ROW LEVEL SECURITY;
