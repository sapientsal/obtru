from server.briefing import quellen
from server.briefing.quellen import Teil


def test_reihenfolge_kuerzen_und_kaputte_quellen():
    def kaputt(konto):
        raise RuntimeError("weg")

    quellen.registriere_quelle("spaeter", "Agenten", 50, lambda konto: Teil(["Über Nacht: 2 Listen."]))
    quellen.registriere_quelle("zuerst", "Aufgaben", 10, lambda konto: Teil(["a", "b", "c", "d", "e"], {"x": 1}))
    quellen.registriere_quelle("leer", "Post", 20, lambda konto: None)
    quellen.registriere_quelle("kaputt", "Vertrieb", 30, kaputt)
    gesammelt = quellen.sammle({"id": "x"})
    assert [(q.name, t.zeilen) for q, t in gesammelt] == [("zuerst", ["a", "b", "c", "d"]), ("spaeter", ["Über Nacht: 2 Listen."])]
    assert gesammelt[0][1].daten == {"x": 1}
    quellen.leere()
    assert quellen.sammle({"id": "x"}) == []
