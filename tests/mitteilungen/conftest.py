import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec

from server.anbieter import tuer as anbieter
from server.kern import datenbank, tresor
from server.mitteilungen import schluessel

TRESOR = tresor.neuer_schluessel()


@pytest.fixture
def mit_tresor(db, monkeypatch):
    """Ein Tresor und ein frisches Schlüsselpaar des Servers."""
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", TRESOR)
    with datenbank.system_verbindung() as verbindung:
        verbindung.execute("DELETE FROM push_schluessel")
    schluessel.vergiss()
    yield
    schluessel.vergiss()


@pytest.fixture
def push(monkeypatch):
    """Fängt alles ab, was an den Push-Dienst ginge."""
    gesendet = []
    weg = set()

    def sende(abo, nachricht, pem, kontakt, dringend=False):
        if abo["endpunkt"] in weg:
            raise anbieter.webpush.AboWeg("weg")
        gesendet.append((abo["endpunkt"], nachricht))

    monkeypatch.setattr(anbieter.webpush, "sende", sende)
    return gesendet, weg


def abo(nr: int = 1) -> dict:
    oeffentlich = ec.generate_private_key(ec.SECP256R1()).public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return {"endpunkt": f"https://web.push.apple.com/geraet-{nr}", "p256dh": anbieter.webpush.b64(oeffentlich),
            "auth": anbieter.webpush.b64(b"0123456789abcdef"), "geraet": f"iPhone {nr}"}
