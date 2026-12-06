import anthropic
import httpx
import pytest

from server.anbieter import guthaben


class Antwort:
    def __init__(self, status, daten=None):
        self.status_code, self._daten = status, daten or {}

    def json(self):
        return self._daten


class Netz:
    """Nachgestellte Anbieter: Adresse → Antwort (oder ein Fehler)."""

    def __init__(self, antworten):
        self.antworten, self.gefragt = antworten, []

    async def get(self, adresse, headers=None):
        self.gefragt.append((adresse, headers))
        antwort = next(wert for teil, wert in self.antworten.items() if teil in adresse)
        if isinstance(antwort, Exception):
            raise antwort
        return antwort


@pytest.fixture(autouse=True)
def schluessel(monkeypatch):
    for name in ("ANTHROPIC_API_KEY", "ELEVENLABS_API_KEY", "DEEPGRAM_API_KEY"):
        monkeypatch.setenv(name, f"geheim-{name}")


def modell(monkeypatch, fehler=None):
    class Kunde:
        messages = None

        def with_options(self, **werte):
            return self

        async def create(self, **werte):
            Kunde.aufruf = werte
            if fehler:
                raise fehler

    Kunde.messages = Kunde()
    monkeypatch.setattr(guthaben, "kunde", lambda: Kunde())
    return Kunde


def statusfehler(code, text):
    anfrage = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    klasse = anthropic.AuthenticationError if code == 401 else anthropic.APIStatusError
    return klasse(text, response=httpx.Response(code, request=anfrage), body={"error": {"message": text}})


async def test_ki_modell_arbeitet_ist_leer_oder_abgelehnt(monkeypatch):
    kunde = modell(monkeypatch)
    ok = await guthaben.anthropic_stand()
    assert ok["lage"] == "ok" and ok["guthaben"] == "nicht abfragbar" and kunde.aufruf["max_tokens"] == 1 and "console.anthropic.com" in ok["aufladen"]
    modell(monkeypatch, statusfehler(400, "Your credit balance is too low to access the Anthropic API."))
    leer = await guthaben.anthropic_stand()
    assert leer["lage"] == "leer" and "aufgebraucht" in leer["text"] and "geheim" not in str(leer)
    modell(monkeypatch, statusfehler(401, "invalid x-api-key"))
    assert (await guthaben.anthropic_stand())["lage"] == "fehler"
    modell(monkeypatch, statusfehler(429, "rate limit"))
    assert (await guthaben.anthropic_stand())["lage"] == "knapp"
    modell(monkeypatch, statusfehler(500, "overloaded"))
    assert "(500)" in (await guthaben.anthropic_stand())["text"]
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    assert (await guthaben.anthropic_stand())["lage"] == "fehlt"


async def test_stimme_zeigt_die_zeichen_die_uebrig_sind(monkeypatch):
    netz = Netz({"subscription": Antwort(200, {"character_count": 12300, "character_limit": 100000, "next_character_count_reset_unix": 1798761600})})
    ok = await guthaben.elevenlabs_stand(netz)
    assert ok["lage"] == "ok" and ok["guthaben"] == "noch 87.700 von 100.000 Zeichen, neu ab 01.01.2027" and netz.gefragt[0][1] == {"xi-api-key": "geheim-ELEVENLABS_API_KEY"}
    knapp = await guthaben.elevenlabs_stand(Netz({"subscription": Antwort(200, {"character_count": 95000, "character_limit": 100000})}))
    leer = await guthaben.elevenlabs_stand(Netz({"subscription": Antwort(200, {"character_count": 100500, "character_limit": 100000})}))
    assert knapp["lage"] == "knapp" and leer["lage"] == "leer" and leer["guthaben"].startswith("noch 0 von 100.000") and "nicht sprechen" in leer["text"]
    assert (await guthaben.elevenlabs_stand(Netz({"subscription": Antwort(401)})))["lage"] == "fehler"
    assert "(503)" in (await guthaben.elevenlabs_stand(Netz({"subscription": Antwort(503)})))["text"]
    assert "nicht erreichbar" in (await guthaben.elevenlabs_stand(Netz({"subscription": httpx.ConnectError("weg")})))["text"]
    monkeypatch.delenv("ELEVENLABS_API_KEY")
    assert (await guthaben.elevenlabs_stand(netz))["lage"] == "fehlt"


async def test_zuhoeren_zeigt_das_guthaben_wenn_der_schluessel_es_darf(monkeypatch):
    projekte = Antwort(200, {"projects": [{"project_id": "p1"}]})
    ok = await guthaben.deepgram_stand(Netz({"balances": Antwort(200, {"balances": [{"amount": 180.5, "units": "usd"}, {"amount": 4.5, "units": "usd"}]}), "projects": projekte}))
    assert ok["lage"] == "ok" and ok["guthaben"] == "noch 185,00 Dollar"
    knapp = await guthaben.deepgram_stand(Netz({"balances": Antwort(200, {"balances": [{"amount": 2.0, "units": "usd"}]}), "projects": projekte}))
    leer = await guthaben.deepgram_stand(Netz({"balances": Antwort(200, {"balances": [{"amount": 0, "units": "usd"}]}), "projects": projekte}))
    assert knapp["lage"] == "knapp" and leer["lage"] == "leer" and "nicht zuhören" in leer["text"]
    darf_nicht = await guthaben.deepgram_stand(Netz({"balances": Antwort(403), "projects": projekte}))
    assert darf_nicht["lage"] == "ok" and darf_nicht["guthaben"] == "nicht abfragbar"
    assert (await guthaben.deepgram_stand(Netz({"projects": Antwort(403)})))["guthaben"] == "nicht abfragbar"
    assert (await guthaben.deepgram_stand(Netz({"projects": Antwort(401)})))["lage"] == "fehler"
    assert (await guthaben.deepgram_stand(Netz({"projects": httpx.ConnectError("weg")})))["lage"] == "fehler"
    monkeypatch.delenv("DEEPGRAM_API_KEY")
    assert (await guthaben.deepgram_stand(Netz({})))["lage"] == "fehlt"


async def test_stand_aller_anbieter_wird_eine_minute_gemerkt(monkeypatch):
    gerufen = []

    async def einer(*werte):
        gerufen.append(1)
        return {"anbieter": "X", "lage": "ok"}

    monkeypatch.setattr(guthaben, "anthropic_stand", einer)
    monkeypatch.setattr(guthaben, "elevenlabs_stand", einer)
    monkeypatch.setattr(guthaben, "deepgram_stand", einer)
    monkeypatch.setattr(guthaben, "_gemerkt", {"um": 0.0, "stand": []})
    erster = await guthaben.stand()
    assert len(erster) == 3 and all(e["geprueft_am"] for e in erster) and len(gerufen) == 3
    assert await guthaben.stand() == erster and len(gerufen) == 3                     # gemerkt
    await guthaben.stand(frisch=True)
    assert len(gerufen) == 6 and guthaben.zahl(1234567.8) == "1.234.567"
