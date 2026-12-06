-- Ein Anruf mit einem Kunden, direkt in Obtru aufgenommen (Entscheidung 049). Er läuft wie ein Meeting: Mitschrift, Punkte, Freigabe.
ALTER TABLE meetings DROP CONSTRAINT meetings_art_check;
ALTER TABLE meetings ADD CONSTRAINT meetings_art_check CHECK (art IN ('nacherzaehlt', 'vor_ort', 'online', 'anruf'));
