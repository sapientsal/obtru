from pathlib import Path

from pruefung.lauf import haupt
from tests.pruefung.hilfe import schreibe


def test_sauberes_projekt_besteht(tmp_path, capsys):
    schreibe(tmp_path, "server/app.py", "x = 1\n")
    schreibe(tmp_path, "tests/test_app.py", "def test_x():\n    pass\n")
    assert haupt(tmp_path) == 0
    assert "Prüfung bestanden" in capsys.readouterr().out


def test_verstoss_fuehrt_zur_ablehnung(tmp_path, capsys):
    schreibe(tmp_path, "server/kern/tuer.py", "x = 1\n")
    schreibe(tmp_path, "server/kern/tabellen/001.sql", "CREATE TABLE offen (id int);")
    assert haupt(tmp_path) == 1
    ausgabe = capsys.readouterr().out
    assert "Abgelehnt" in ausgabe
    assert "firmenkennung" in ausgabe
    assert "tests" in ausgabe


def test_nur_hinweise_fuehren_nicht_zur_ablehnung(tmp_path):
    schreibe(tmp_path, "web/src/lang.ts", "let x = 1;\n" * 350)
    assert haupt(tmp_path) == 0


def test_das_echte_projekt_haelt_die_regeln_ein():
    assert haupt(Path(__file__).resolve().parents[2]) == 0
