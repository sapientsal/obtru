from pruefung.befund import FEHLER, dateien, lade_ausnahmen
from tests.pruefung.hilfe import schreibe


def test_dateien_ueberspringt_fremde_ordner(tmp_path):
    schreibe(tmp_path, "a.py")
    schreibe(tmp_path, "node_modules/b.py")
    schreibe(tmp_path, ".venv/c.py")
    assert [p.name for p in dateien(tmp_path, {".py"})] == ["a.py"]


def test_ohne_ausnahmen_datei_ist_alles_leer(tmp_path):
    ausnahmen, befunde = lade_ausnahmen(tmp_path)
    assert ausnahmen == {"dateilaenge": {}, "tabelle": {}}
    assert befunde == []


def test_ausnahme_mit_grund_wird_gelesen(tmp_path):
    schreibe(tmp_path, "pruefung/ausnahmen.toml",
             '[[dateilaenge]]\ndatei = "server/x.py"\ngrund = "Erzeugte Datei, nicht teilbar"\n')
    ausnahmen, befunde = lade_ausnahmen(tmp_path)
    assert "server/x.py" in ausnahmen["dateilaenge"]
    assert befunde == []


def test_ausnahme_ohne_grund_wird_abgelehnt(tmp_path):
    schreibe(tmp_path, "pruefung/ausnahmen.toml",
             '[[tabelle]]\nname = "geheim"\ngrund = "so"\n')
    ausnahmen, befunde = lade_ausnahmen(tmp_path)
    assert ausnahmen["tabelle"] == {}
    assert befunde[0].schwere == FEHLER
