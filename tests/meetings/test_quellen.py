from server.anbindungen import ablage as anbindungen
from server.meetings import ablage, quellen


def test_quellen_passen_zu_adaptern_und_meeting_arten():
    from server.anbindungen.verzeichnis import NACH_ID

    for quelle in quellen.QUELLEN:
        assert NACH_ID[quelle.adapter].bereich == "meeting" and quelle.art in ablage.ARTEN


def test_nur_eingeschaltete_quellen_sind_erlaubt(personen):
    chef = personen["nord_inhaber"]
    firma = chef["firma_id"]
    assert quellen.erlaubte(firma) == ["vor_ort", "rechner"] and quellen.waehle(firma, "rechner").art == "online"
    anbindungen.schalte(chef, "meeting_rechner_ton", False)
    assert quellen.erlaubte(firma) == ["vor_ort"] and quellen.waehle(firma, "rechner") is None
    assert quellen.waehle(firma, "erfunden") is None and quellen.waehle(firma, "vor_ort").adapter == "meeting_vor_ort"
