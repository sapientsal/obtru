-- Seiten ohne eigene Adresse (Menüpunkte, die nur per Klick gehen): Über welche Menüpunkte man ab der Startseite
-- hinkommt. Und welche Seiten wichtig sind: Nur die holt Obtru im Hintergrund regelmäßig ab.
ALTER TABLE portal_seiten ADD COLUMN weg jsonb NOT NULL DEFAULT '[]';
ALTER TABLE portal_seiten ADD COLUMN wichtig boolean NOT NULL DEFAULT false;
