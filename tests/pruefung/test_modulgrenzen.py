from pruefung.modulgrenzen import pruefe
from tests.pruefung.hilfe import schreibe, texte


def geruest(wurzel):
    schreibe(wurzel, "server/app.py")
    schreibe(wurzel, "server/kern/tuer.py")
    schreibe(wurzel, "server/kern/konten.py")
    schreibe(wurzel, "server/freigaben/tuer.py")
    schreibe(wurzel, "server/werkzeuge/tuer.py")
    schreibe(wurzel, "server/werkzeuge/mail/tuer.py")
    schreibe(wurzel, "server/werkzeuge/kalender/tuer.py")


def test_import_ueber_die_tuer_ist_erlaubt(tmp_path):
    geruest(tmp_path)
    schreibe(tmp_path, "server/freigaben/a.py",
             "from server.kern.tuer import x\nfrom server.kern import tuer\nimport server.kern.tuer\n")
    assert pruefe(tmp_path) == []


def test_import_im_eigenen_modul_ist_erlaubt(tmp_path):
    geruest(tmp_path)
    schreibe(tmp_path, "server/kern/a.py", "from server.kern.konten import x\nfrom . import konten\n")
    assert pruefe(tmp_path) == []


def test_griff_in_fremde_datei_wird_abgelehnt(tmp_path):
    geruest(tmp_path)
    schreibe(tmp_path, "server/freigaben/a.py", "from server.kern.konten import x\n")
    befunde = pruefe(tmp_path)
    assert len(befunde) == 1
    assert "an der Tür vorbei" in befunde[0].text
    assert befunde[0].ort == "server/freigaben/a.py:1"


def test_relativer_griff_in_fremdes_modul_wird_abgelehnt(tmp_path):
    geruest(tmp_path)
    schreibe(tmp_path, "server/freigaben/a.py", "from ..kern import konten\n")
    assert len(pruefe(tmp_path)) == 1


def test_ganzes_fremdes_modul_importieren_wird_abgelehnt(tmp_path):
    geruest(tmp_path)
    schreibe(tmp_path, "server/freigaben/a.py", "import server.kern\nfrom server import kern\n")
    assert len(pruefe(tmp_path)) == 2


def test_werkzeug_greift_nie_in_anderes_werkzeug(tmp_path):
    geruest(tmp_path)
    schreibe(tmp_path, "server/werkzeuge/mail/a.py", "from server.werkzeuge.kalender.tuer import x\n")
    assert "Werkzeug greift in das Werkzeug" in texte(pruefe(tmp_path))


def test_werkzeug_darf_gemeinsame_werkzeug_tuer_und_kern_nutzen(tmp_path):
    geruest(tmp_path)
    schreibe(tmp_path, "server/werkzeuge/mail/a.py",
             "from server.werkzeuge.tuer import x\nfrom server.kern.tuer import y\n")
    assert pruefe(tmp_path) == []


def test_einstieg_muss_auch_durch_die_tuer(tmp_path):
    geruest(tmp_path)
    schreibe(tmp_path, "server/app.py", "from server.kern.tuer import a\nfrom server.kern.konten import b\n")
    assert [b.ort for b in pruefe(tmp_path)] == ["server/app.py:2"]


def test_modul_greift_nicht_in_den_einstieg(tmp_path):
    geruest(tmp_path)
    schreibe(tmp_path, "server/kern/a.py", "from server.app import app\n")
    assert len(pruefe(tmp_path)) == 1


def test_fremde_bibliotheken_sind_egal(tmp_path):
    geruest(tmp_path)
    schreibe(tmp_path, "server/kern/a.py", "import os\nfrom fastapi import FastAPI\n")
    assert pruefe(tmp_path) == []
