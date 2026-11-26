from pruefung.befund import FEHLER, HINWEIS
from pruefung.dateilaenge import pruefe
from tests.pruefung.hilfe import schreibe


def zeilen(anzahl: int) -> str:
    return "x = 1\n" * anzahl


def test_kurze_datei_ist_in_ordnung(tmp_path):
    schreibe(tmp_path, "server/a.py", zeilen(299))
    assert pruefe(tmp_path, {}) == []


def test_ab_300_zeilen_gibt_es_einen_hinweis(tmp_path):
    schreibe(tmp_path, "server/a.py", zeilen(300))
    assert [b.schwere for b in pruefe(tmp_path, {})] == [HINWEIS]


def test_ab_600_zeilen_wird_abgelehnt(tmp_path):
    schreibe(tmp_path, "web/src/Gross.tsx", zeilen(600))
    befunde = pruefe(tmp_path, {})
    assert [b.schwere for b in befunde] == [FEHLER]
    assert befunde[0].ort == "web/src/Gross.tsx"


def test_begruendete_ausnahme_wird_nur_gemeldet(tmp_path):
    schreibe(tmp_path, "server/a.py", zeilen(700))
    assert [b.schwere for b in pruefe(tmp_path, {"server/a.py": "Grund"})] == [HINWEIS]


def test_testdateien_sind_ausgenommen(tmp_path):
    schreibe(tmp_path, "tests/test_a.py", zeilen(900))
    schreibe(tmp_path, "web/src/a.test.ts", zeilen(900))
    assert pruefe(tmp_path, {}) == []
