from datetime import date, datetime, timedelta

from server.leads import anrufe, briefing, funde
from tests.leads.test_anrufe import lage  # noqa: F401
from tests.leads.test_funde import fund


def test_briefing_nennt_anrufe_fristen_und_neue_funde(lage):  # noqa: F811
    personen, auftrag, n = lage
    chef, jetzt = personen["nord_inhaber"], datetime.now(anrufe.ORT)
    heute = jetzt.date()
    assert briefing.briefing(personen["nord_mitarbeiter"]) is None
    funde.speichere(chef, auftrag, fund(art="ort", name="Musterdorf", website="", frist=heute + timedelta(days=5), frist_was="Vorvermarktung endet"))
    funde.speichere(chef, auftrag, fund(name="Weit GmbH", website="weit.de", frist=heute + timedelta(days=60), frist_was="Bewerbungsschluss"))
    anrufe.setze_auf_liste(chef, n["erste"])
    anrufe.setze_auf_liste(chef, n["zweite"])
    teil = briefing.briefing(chef, jetzt)
    assert teil.zeilen[0] in ("Anrufliste: 2 heute dran, zuerst Erste GmbH (Maria Muster).", "Anrufliste: 2 heute dran, zuerst Zweite GmbH.")
    assert teil.zeilen[1] == f"Frist: Musterdorf: Vorvermarktung endet in 5 Tagen ({heute + timedelta(days=5):%d.%m.})."
    assert teil.zeilen[2] == "3 neue Funde warten unter Leads."
    assert teil.daten["fristen"] == [{"firma": "Musterdorf", "was": "Vorvermarktung endet", "am": (heute + timedelta(days=5)).isoformat()}]
    assert len(teil.daten["anrufe_heute"]) == 2 and teil.daten["neue_funde"] == 3


def test_erinnerung_sieben_tage_und_einen_tag_vorher_je_einmal(lage, monkeypatch):  # noqa: F811
    personen, auftrag, n = lage
    chef, heute, gemeldet, bekannt = personen["nord_inhaber"], date(2026, 12, 1), [], set()

    def melde(konto, art, titel, text, ziel, kennung):
        if kennung in bekannt:
            return "schon_gemeldet"
        bekannt.add(kennung)
        gemeldet.append((art, titel, text, ziel))
        return "gesendet"

    monkeypatch.setattr(briefing.mitteilungen, "melde", melde)
    funde.speichere(chef, auftrag, fund(art="ort", name="Musterdorf", website="", frist=date(2026, 12, 8), frist_was="Vorvermarktung endet"))
    funde.speichere(chef, auftrag, fund(name="Schluss GmbH", website="schluss.de", frist=date(2026, 12, 8)))
    anrufe.halte_fest(chef, next(f["id"] for f in funde.liste(chef) if f["name"] == "Schluss GmbH"), "kein_interesse")
    assert briefing.erinnere(chef, heute) == 1 and briefing.erinnere(chef, heute) == 0
    assert gemeldet[0][:2] == ("braucht_dich", "Frist in 7 Tagen: Musterdorf") and "Vorvermarktung endet am 08.12.2026." in gemeldet[0][2] and gemeldet[0][3] == "leads"
    assert briefing.erinnere(chef, date(2026, 12, 4)) == 0 and briefing.erinnere(chef, date(2026, 12, 7)) == 1
    assert gemeldet[1][1] == "Frist morgen: Musterdorf" and briefing.erinnere(chef, date(2026, 12, 9)) == 0
    assert briefing.frist_satz({"name": "X", "frist_was": "", "frist": heute}, heute) == "X: Frist heute (01.12.)"
