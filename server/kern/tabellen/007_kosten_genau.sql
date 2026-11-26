-- Kosten genauer zählen: Eine einzelne Antwort kostet Bruchteile eines Cents.
-- kosten_mikro zählt in Millionstel US-Dollar (die Anbieter rechnen in Dollar ab).
ALTER TABLE protokoll ADD COLUMN kosten_mikro bigint NOT NULL DEFAULT 0;
UPDATE protokoll SET kosten_mikro = kosten_cent * 10000;
ALTER TABLE protokoll DROP COLUMN kosten_cent;

ALTER TABLE verbrauch ADD COLUMN kosten_mikro bigint NOT NULL DEFAULT 0;
UPDATE verbrauch SET kosten_mikro = kosten_cent * 10000;
ALTER TABLE verbrauch DROP COLUMN kosten_cent;
