-- Meetings können jetzt auch online stattfinden (Teams, Zoom, Meet).
ALTER TABLE meetings DROP CONSTRAINT meetings_art_check;
ALTER TABLE meetings ADD CONSTRAINT meetings_art_check CHECK (art IN ('nacherzaehlt', 'vor_ort', 'online'));
