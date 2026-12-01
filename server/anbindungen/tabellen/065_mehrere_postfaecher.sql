-- Mehrere Postfächer je Person (Entscheidung 044): etwa ein geschäftliches und ein privates, oder mehrere geschäftliche.
-- fach: leer beim ersten Postfach eines Dienstes (dem Hauptpostfach), sonst eine kurze Kennung des weiteren Postfachs.
-- bezeichnung: wie die Person das Postfach nennt, etwa „Geschäftlich“ oder „Privat“.
-- privat: Aus einem privaten Postfach lernt Obtru nichts für die Firma, und nichts daraus geht in Vorschläge für andere.
ALTER TABLE verbindungen ADD COLUMN fach text NOT NULL DEFAULT '' CHECK (char_length(fach) <= 12);
ALTER TABLE verbindungen ADD COLUMN bezeichnung text NOT NULL DEFAULT '' CHECK (char_length(bezeichnung) <= 40);
ALTER TABLE verbindungen ADD COLUMN privat boolean NOT NULL DEFAULT false;
ALTER TABLE verbindungen DROP CONSTRAINT verbindungen_konto_id_adapter_key;
ALTER TABLE verbindungen ADD CONSTRAINT verbindungen_konto_adapter_fach UNIQUE (konto_id, adapter, fach);
