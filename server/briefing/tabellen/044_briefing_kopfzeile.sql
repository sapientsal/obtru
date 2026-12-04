-- Die Kopfzeile des Briefings: ein kurzer Satz für oben auf der Übersicht und für die Mitteilung am Morgen.
ALTER TABLE briefings ADD COLUMN kopfzeile text NOT NULL DEFAULT '' CHECK (char_length(kopfzeile) <= 160);
