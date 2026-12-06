from pruefung.tests_vorhanden import pruefe
from tests.pruefung.hilfe import schreibe, texte


def test_datei_mit_test_besteht(tmp_path):
    schreibe(tmp_path, "server/kern/konten.py", "x = 1\n")
    schreibe(tmp_path, "tests/kern/test_konten.py", "def test_x():\n    pass\n")
    assert pruefe(tmp_path) == []


def test_datei_ohne_test_wird_abgelehnt(tmp_path):
    schreibe(tmp_path, "server/kern/konten.py", "x = 1\n")
    assert "erwartet: tests/kern/test_konten.py" in texte(pruefe(tmp_path))


def test_leere_testdatei_zaehlt_nicht(tmp_path):
    schreibe(tmp_path, "server/app.py", "x = 1\n")
    schreibe(tmp_path, "tests/test_app.py", "# kommt noch\n")
    assert "enthält keinen Test" in texte(pruefe(tmp_path))


def test_leere_init_datei_braucht_keinen_test(tmp_path):
    schreibe(tmp_path, "server/kern/__init__.py", '"""Nur Beschreibung."""\n')
    assert pruefe(tmp_path) == []


def test_init_datei_mit_code_braucht_einen_test(tmp_path):
    schreibe(tmp_path, "server/kern/__init__.py", "x = 1\n")
    assert len(pruefe(tmp_path)) == 1


def test_pruefprogramm_selbst_braucht_tests(tmp_path):
    schreibe(tmp_path, "pruefung/neu.py", "x = 1\n")
    assert "erwartet: tests/pruefung/test_neu.py" in texte(pruefe(tmp_path))
