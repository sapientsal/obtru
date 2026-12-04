import json

import httpx
import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from server.anbieter import webpush


def browser():
    """Was ein Browser beim Abo anlegt: ein eigenes Schlüsselpaar und ein Geheimnis."""
    privat = ec.generate_private_key(ec.SECP256R1())
    oeffentlich = privat.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return privat, webpush.b64(oeffentlich), webpush.b64(b"0123456789abcdef")


def entschluessele(koerper: bytes, privat, p256dh: str, auth: str) -> bytes:
    """So entschlüsselt der Browser (RFC 8291): die Gegenprobe zu verschluessele."""
    salz, rs, laenge = koerper[:16], int.from_bytes(koerper[16:20], "big"), koerper[20]
    absender, chiffre = koerper[21:21 + laenge], koerper[21 + laenge:]
    assert rs == 4096
    geteilt = privat.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), absender))
    hk = lambda salt, ikm, info, n: HKDF(algorithm=hashes.SHA256(), length=n, salt=salt, info=info).derive(ikm)
    ikm = hk(webpush.unb64(auth), geteilt, b"WebPush: info\x00" + webpush.unb64(p256dh) + absender, 32)
    klar = AESGCM(hk(salz, ikm, b"Content-Encoding: aes128gcm\x00", 16)).decrypt(hk(salz, ikm, b"Content-Encoding: nonce\x00", 12), chiffre, None)
    assert klar.endswith(b"\x02")
    return klar[:-1]


def test_nur_der_browser_kann_lesen():
    privat, p256dh, auth = browser()
    koerper = webpush.verschluessele(b'{"titel":"Dein Briefing"}', p256dh, auth)
    assert entschluessele(koerper, privat, p256dh, auth) == b'{"titel":"Dein Briefing"}'
    with pytest.raises(Exception):
        anderer, p2, a2 = browser()
        entschluessele(koerper, anderer, p2, auth)


def test_vapid_ausweis_ist_richtig_unterschrieben():
    pem, oeffentlich = webpush.neues_schluesselpaar()
    kopf = webpush.vapid_kopf("https://web.push.apple.com/abc", pem, "https://obtru.unfovia.com", jetzt=1_000_000)
    jwt, k = kopf.removeprefix("vapid t=").split(", k=")
    assert k == oeffentlich
    teil1, teil2, unterschrift = jwt.split(".")
    inhalt = json.loads(webpush.unb64(teil2))
    assert inhalt == {"aud": "https://web.push.apple.com", "exp": 1_000_000 + 12 * 3600, "sub": "https://obtru.unfovia.com"}
    roh = webpush.unb64(unterschrift)
    schluessel = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), webpush.unb64(oeffentlich))
    schluessel.verify(encode_dss_signature(int.from_bytes(roh[:32], "big"), int.from_bytes(roh[32:], "big")),
                      f"{teil1}.{teil2}".encode(), ec.ECDSA(hashes.SHA256()))


def test_senden_und_abgemeldete_geraete(monkeypatch):
    pem, _ = webpush.neues_schluesselpaar()
    privat, p256dh, auth = browser()
    abo = {"endpunkt": "https://fcm.googleapis.com/fcm/send/x", "p256dh": p256dh, "auth": auth}
    gesendet = []

    def post(adresse, content, timeout, headers):
        gesendet.append((adresse, content, headers))
        return httpx.Response(status, text="")

    monkeypatch.setattr(webpush.httpx, "post", post)
    status = 201
    webpush.sende(abo, {"titel": "Hallo", "text": "Ä"}, pem, "https://obtru.unfovia.com", dringend=True)
    adresse, koerper, kopf = gesendet[0]
    assert kopf["Content-Encoding"] == "aes128gcm" and kopf["Urgency"] == "high" and kopf["Authorization"].startswith("vapid t=")
    assert json.loads(entschluessele(koerper, privat, p256dh, auth)) == {"titel": "Hallo", "text": "Ä"}
    status = 410
    with pytest.raises(webpush.AboWeg):
        webpush.sende(abo, {"titel": "x"}, pem, "k")
    status = 500
    with pytest.raises(webpush.AnbieterFehler):
        webpush.sende(abo, {"titel": "x"}, pem, "k")
