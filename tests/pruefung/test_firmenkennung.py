from pruefung.firmenkennung import pruefe
from tests.pruefung.hilfe import schreibe, texte

GUT = """
-- Kommentar mit create table falsch ( darf nicht stören
CREATE TABLE firmen (id uuid PRIMARY KEY, name text NOT NULL);
ALTER TABLE firmen ENABLE ROW LEVEL SECURITY;
ALTER TABLE firmen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene ON firmen USING (id = aktuelle_firma());

CREATE TABLE IF NOT EXISTS notizen (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id),
    betrag numeric(10, 2),
    text text
);
ALTER TABLE notizen ENABLE ROW LEVEL SECURITY;
ALTER TABLE notizen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene ON notizen USING (firma_id = aktuelle_firma());
"""


def test_saubere_tabellen_bestehen(tmp_path):
    schreibe(tmp_path, "server/kern/tabellen/001.sql", GUT)
    assert pruefe(tmp_path, {}) == []


def test_tabelle_ohne_firmenkennung_wird_abgelehnt(tmp_path):
    schreibe(tmp_path, "server/kern/tabellen/001.sql", GUT.replace(
        "firma_id uuid NOT NULL REFERENCES firmen (id),", ""))
    assert "Spalte 'firma_id ... NOT NULL' fehlt" in texte(pruefe(tmp_path, {}))


def test_firmenkennung_muss_pflicht_sein(tmp_path):
    schreibe(tmp_path, "a.sql", GUT.replace("firma_id uuid NOT NULL", "firma_id uuid"))
    assert "NOT NULL" in texte(pruefe(tmp_path, {}))


def test_fehlender_zeilenschutz_wird_abgelehnt(tmp_path):
    schreibe(tmp_path, "a.sql", GUT.replace("ALTER TABLE notizen FORCE ROW LEVEL SECURITY;", ""))
    befunde = pruefe(tmp_path, {})
    assert len(befunde) == 1
    assert "FORCE ROW LEVEL SECURITY" in befunde[0].text


def test_fehlende_zeilenregel_wird_abgelehnt(tmp_path):
    schreibe(tmp_path, "a.sql", GUT.replace(
        "CREATE POLICY nur_eigene ON notizen USING (firma_id = aktuelle_firma());", ""))
    assert "CREATE POLICY" in texte(pruefe(tmp_path, {}))


def test_zeilenregel_ohne_firmenkennung_wird_abgelehnt(tmp_path):
    schreibe(tmp_path, "a.sql", GUT.replace("USING (firma_id = aktuelle_firma())", "USING (true)"))
    assert "benutzt firma_id nicht" in texte(pruefe(tmp_path, {}))


def test_schutz_darf_in_anderer_datei_stehen(tmp_path):
    kopf, schutz = GUT.split("ALTER TABLE notizen ENABLE")
    schreibe(tmp_path, "a.sql", kopf)
    schreibe(tmp_path, "b.sql", "ALTER TABLE notizen ENABLE" + schutz)
    assert pruefe(tmp_path, {}) == []


def test_begruendete_ausnahme_fuer_tabelle(tmp_path):
    schreibe(tmp_path, "a.sql", "CREATE TABLE laender (kuerzel text);")
    assert len(pruefe(tmp_path, {})) == 4
    assert pruefe(tmp_path, {"laender": "Gehört keiner Firma"}) == []


def test_tabellen_im_python_code_werden_abgelehnt(tmp_path):
    schreibe(tmp_path, "server/kern/a.py", 'sql = "CREATE TABLE heimlich (id int)"\n')
    assert "nur in .sql-Dateien" in texte(pruefe(tmp_path, {}))
