import pytest

from server.anbindungen import ablage


def an(firma_id):
    return {e["id"]: e["eingeschaltet"] for e in ablage.stand(firma_id)}


def test_standard_gilt_bis_die_leitung_schaltet(personen):
    chef, mitarbeiter, fremd = personen["nord_inhaber"], personen["nord_mitarbeiter"], personen["sued_inhaber"]
    firma = chef["firma_id"]
    assert an(firma) == {"meeting_vor_ort": True, "meeting_rechner_ton": True, "anruf_aufnahme": True, "meeting_teilnehmer": False, "outlook": True, "gmail": True, "google_kalender": True,
                         "portal_accountable": False, "portal_crm": True, "portal_hubspot": True}
    assert ablage.eingeschaltete(firma, "meeting") == ["meeting_vor_ort", "meeting_rechner_ton", "anruf_aufnahme"]
    assert not ablage.schalte(mitarbeiter, "meeting_vor_ort", False) and ablage.ist_an(firma, "meeting_vor_ort")
    assert ablage.schalte(chef, "meeting_vor_ort", False)
    assert not ablage.ist_an(firma, "meeting_vor_ort") and ablage.eingeschaltete(firma, "meeting") == ["meeting_rechner_ton", "anruf_aufnahme"]
    assert ablage.ist_an(fremd["firma_id"], "meeting_vor_ort")              # andere Firma bleibt unberührt
    assert ablage.schalte(chef, "meeting_vor_ort", True) and ablage.ist_an(firma, "meeting_vor_ort")
    assert not ablage.ist_an(firma, "gibt_es_nicht") and ablage.eingeschaltete(firma, "mail") == []


def test_unbekanntes_und_ungebautes_laesst_sich_nicht_schalten(personen):
    chef = personen["nord_inhaber"]
    with pytest.raises(ValueError, match="gibt es nicht"):
        ablage.schalte(chef, "erfunden", True)
    with pytest.raises(ValueError, match="noch nicht gebaut"):
        ablage.schalte(chef, "meeting_teilnehmer", True)
    assert not ablage.ist_an(chef["firma_id"], "meeting_teilnehmer")
