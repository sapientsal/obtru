import time

import pytest

from server.anbieter import tuer as anbieter
from server.anbindungen import ablage, outlook, verbindung
from server.kern import tresor


@pytest.fixture
def bereit(monkeypatch):
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())
    monkeypatch.setenv("MICROSOFT_CLIENT_ID", "app-123")
    monkeypatch.setenv("MICROSOFT_CLIENT_SECRET", "geheim")


def test_nicht_eingerichtet_oder_ausgeschaltet(personen, monkeypatch, bereit):
    chef = personen["nord_inhaber"]
    assert outlook.eingerichtet() and "login.microsoftonline.com" in outlook.anmelde_adresse(chef)
    ablage.schalte(chef, "outlook", False)
    with pytest.raises(anbieter.AnbieterFehler, match="nicht eingeschaltet"):
        outlook.anmelde_adresse(chef)
    monkeypatch.delenv("MICROSOFT_CLIENT_ID")
    assert not outlook.eingerichtet()
    with pytest.raises(anbieter.AnbieterFehler, match="noch nicht eingerichtet"):
        outlook.anmelde_adresse(chef)


def test_zustand_sagt_wer_sich_verbindet_und_laesst_sich_nicht_faelschen(personen, bereit, monkeypatch):
    chef = personen["nord_inhaber"]
    adresse = outlook.anmelde_adresse(chef)
    zustand = __import__("urllib.parse").parse.parse_qs(__import__("urllib.parse").parse.urlsplit(adresse).query)["state"][0]
    assert outlook.lies_zustand(zustand) == {"id": chef["id"], "firma_id": chef["firma_id"], "weiteres": False}
    weiterer = __import__("urllib.parse").parse.parse_qs(__import__("urllib.parse").parse.urlsplit(outlook.anmelde_adresse(chef, weiteres=True)).query)["state"][0]
    assert outlook.lies_zustand(weiterer)["weiteres"] is True
    assert str(chef["id"]) not in zustand                                  # verschlüsselt, nicht nur verpackt
    for falsch in ("erfunden", zustand[:-3] + "abc", ""):
        with pytest.raises(anbieter.AnbieterFehler, match="abgelaufen oder ungültig"):
            outlook.lies_zustand(falsch)
    monkeypatch.setattr(outlook, "ZUSTAND_GILT_SEKUNDEN", -1)
    with pytest.raises(anbieter.AnbieterFehler):
        outlook.lies_zustand(zustand)
    assert outlook.rueckweg() == "https://obtru-api.unfovia.com/anbindungen/outlook/rueckweg"


async def test_rueckweg_speichert_und_zugang_erneuert_bei_bedarf(personen, bereit, monkeypatch):
    import asyncio

    chef, aufrufe = personen["nord_inhaber"], []

    async def tausche_code(code, rueckweg):
        return {"zugang": "erste", "erneuerung": "er-1", "laeuft_ab": time.time() + 3600}

    async def profil(zugang):
        return {"name": "Salem", "email": "salem@unfold.test"}

    async def erneuere(erneuerung):
        aufrufe.append(erneuerung)
        if erneuerung == "kaputt":
            raise anbieter.AnbieterFehler("Microsoft: invalid_grant")
        return {"zugang": "zweite", "erneuerung": "er-2", "laeuft_ab": time.time() + 3600}

    for name, ersatz in (("tausche_code", tausche_code), ("profil", profil), ("erneuere", erneuere)):
        monkeypatch.setattr(anbieter.microsoft, name, ersatz)
    assert await outlook.zugang(chef) is None                               # noch nichts verbunden
    zustand = await asyncio.to_thread(lambda: outlook.anmelde_adresse(chef).split("state=")[1].split("&")[0])
    konto = await outlook.schliesse_ab("code-1", __import__("urllib.parse").parse.unquote(zustand))
    assert konto["id"] == chef["id"] and verbindung.stand(chef)["outlook"]["email"] == "salem@unfold.test"
    assert await outlook.zugang(chef) == "erste" and aufrufe == []          # noch lange gültig
    verbindung.setze_marken(chef, "outlook", {"zugang": "alt", "erneuerung": "er-1", "laeuft_ab": time.time() + 60})
    assert await outlook.zugang(chef) == "zweite" and aufrufe == ["er-1"]
    assert verbindung.marken(chef, "outlook")["erneuerung"] == "er-2"
    verbindung.setze_marken(chef, "outlook", {"zugang": "alt", "erneuerung": "kaputt", "laeuft_ab": 0})
    assert await outlook.zugang(chef) is None
    assert verbindung.stand(chef)["outlook"]["status"] == "fehler" and "neu verbinden" in verbindung.stand(chef)["outlook"]["fehler"]
    ablage.schalte(chef, "outlook", False)
    assert await outlook.zugang(chef) is None                               # ausgeschaltet: kein Zugriff mehr
