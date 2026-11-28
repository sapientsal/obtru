from datetime import date

from server.kern import demo
from server.kern.datenbank import system_verbindung


def test_demo_firmen_werden_einmal_angelegt(db):
    demo.richte_ein()
    demo.richte_ein()
    liste = demo.demo_konten()
    assert len(liste) == 3 * len(demo.DEMO_FIRMEN)
    assert {zeile["firma"] for zeile in liste} == {name for name, *_ in demo.DEMO_FIRMEN}
    assert [zeile["rolle"] for zeile in liste[:3]] == ["inhaber", "fuehrungskraft", "mitarbeiter"]


def test_ablaufdaten_werden_aufgefrischt(db):
    demo.richte_ein()
    with system_verbindung() as verbindung:
        verbindung.execute("UPDATE firmen SET laeuft_ab_am = '2020-01-01', status = 'gesperrt'")
    demo.richte_ein()
    with system_verbindung() as verbindung:
        firmen = {z["name"]: z for z in verbindung.execute("SELECT * FROM firmen")}
    assert firmen["Testfirma Nord"]["status"] == "aktiv"
    assert firmen["Testfirma Süd"]["laeuft_ab_am"] > date.today()
    assert firmen["Testfirma Abgelaufen"]["laeuft_ab_am"] < date.today()
