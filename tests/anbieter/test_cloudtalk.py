import json

import httpx
import pytest

from server.anbieter import cloudtalk
from server.anbieter.form import AnbieterFehler


def test_nummern_international():
    assert cloudtalk.international("0551 3010-25") == "+49551301025" == cloudtalk.international("+49 (0) 551 3010-25") == cloudtalk.international("0049 551 301025")
    assert cloudtalk.international("+44 20 1234 5678") == "+442012345678"
    assert cloudtalk.international("3010") == "" and cloudtalk.international("unbekannt") == "" and cloudtalk.international("0551") == ""


async def test_anruf_aufbauen_und_fehler_als_saetze(monkeypatch):
    gesehen, status = [], [200, 403, 409, 500]

    def antworte(anfrage: httpx.Request) -> httpx.Response:
        gesehen.append((str(anfrage.url), anfrage.headers["authorization"], json.loads(anfrage.content)))
        return httpx.Response(status.pop(0), json={"responseData": {"status": 200}})

    echt = httpx.AsyncClient
    monkeypatch.setattr(cloudtalk.httpx, "AsyncClient", lambda **k: echt(transport=httpx.MockTransport(antworte), **k))
    await cloudtalk.rufe_an("kennung", "geheim", "4711", "0551 3010-25")
    assert gesehen[0][0] == "https://my.cloudtalk.io/api/calls/create.json" and gesehen[0][1].startswith("Basic ")
    assert gesehen[0][2] == {"agent_id": 4711, "callee_number": "+49551301025"}
    for erwartet in ("nicht online", "telefonierst", "Fehler 500"):
        with pytest.raises(AnbieterFehler, match=erwartet):
            await cloudtalk.rufe_an("kennung", "geheim", "4711", "0551 3010-25")
    with pytest.raises(AnbieterFehler, match="richtige Form"):
        await cloudtalk.rufe_an("kennung", "geheim", "abc", "0551 3010-25")
    with pytest.raises(AnbieterFehler, match="richtige Form"):
        await cloudtalk.rufe_an("kennung", "geheim", "4711", "keine Nummer")
    assert len(gesehen) == 4


async def test_nicht_erreichbar(monkeypatch):
    def kaputt(anfrage):
        raise httpx.ConnectError("weg")

    echt = httpx.AsyncClient
    monkeypatch.setattr(cloudtalk.httpx, "AsyncClient", lambda **k: echt(transport=httpx.MockTransport(kaputt), **k))
    with pytest.raises(AnbieterFehler, match="nicht erreichbar"):
        await cloudtalk.rufe_an("kennung", "geheim", "4711", "0551 3010-25")
