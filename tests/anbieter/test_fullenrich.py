import json

import httpx
import pytest

from server.anbieter import fullenrich
from server.anbieter.form import AnbieterFehler


def netz(monkeypatch, antworten, gesehen):
    def antworte(anfrage: httpx.Request) -> httpx.Response:
        gesehen.append((anfrage.method, str(anfrage.url), anfrage.headers.get("authorization"), json.loads(anfrage.content) if anfrage.content else None))
        status, daten = antworten.pop(0)
        return httpx.Response(status, json=daten)

    echt = httpx.AsyncClient
    monkeypatch.setattr(fullenrich.httpx, "AsyncClient", lambda **k: echt(transport=httpx.MockTransport(antworte), **k))


def test_nummern_nachsichtig_lesen():
    daten = [{"contact": {"most_probable_phone": "+49 171 2345678", "phones": [{"number": "+49 171 2345678", "region": "DE"}, {"number": "+49 151 000111222"}],
                          "emails": [{"email": "x@firma.de"}], "profile": {"employee_number": "12345678"}}, "custom": {"phone_hint": "nicht bekannt"}}]
    assert fullenrich.nummern_aus(daten) == ["+49 171 2345678", "+49 151 000111222"] and fullenrich.nummern_aus({"data": []}) == []


async def test_starten_und_ergebnis_holen(monkeypatch):
    gesehen, antworten = [], [(200, {"enrichment_id": "abc-1"}), (200, {"id": "abc-1", "status": "IN_PROGRESS"}),
                              (200, {"status": "FINISHED", "data": [{"contact": {"phones": [{"number": "+49 171 2345678"}]}}]}),
                              (200, {"status": "CREDITS_INSUFFICIENT"}), (401, {}), (200, {})]
    netz(monkeypatch, antworten, gesehen)
    assert not fullenrich.bereit()
    with pytest.raises(AnbieterFehler, match="nicht eingerichtet"):
        await fullenrich.starte("Maria", "Muster", "firma.de", "Firma GmbH")
    monkeypatch.setenv("FULLENRICH_API_KEY", "geheim")
    assert fullenrich.bereit() and await fullenrich.starte("Maria", "Muster", "firma.de", "Firma GmbH") == "abc-1"
    methode, adresse, kopf, daten = gesehen[0]
    assert (methode, adresse, kopf) == ("POST", "https://app.fullenrich.com/api/v2/contact/enrich/bulk", "Bearer geheim")
    assert daten["data"] == [{"first_name": "Maria", "last_name": "Muster", "enrich_fields": ["contact.phones"], "domain": "firma.de", "company_name": "Firma GmbH"}]
    assert await fullenrich.ergebnis("abc-1") is None and await fullenrich.ergebnis("abc-1") == ["+49 171 2345678"]
    assert gesehen[1][:2] == ("GET", "https://app.fullenrich.com/api/v2/contact/enrich/bulk/abc-1")
    for erwartet in ("credits_insufficient", "Schlüssel abgelehnt", "keine Kennung"):
        with pytest.raises(AnbieterFehler, match=erwartet):
            await (fullenrich.starte("a", "b", "c.de", "") if erwartet == "keine Kennung" else fullenrich.ergebnis("abc-1"))
