"""Web-Push: Mitteilungen an Handy und Rechner über den Push-Dienst des Browsers (Apple, Google, Mozilla).

Nach den Standards RFC 8291 (Verschlüsselung, aes128gcm) und RFC 8292 (VAPID). Der Push-Dienst sieht
nur verschlüsselte Bytes; lesen kann sie nur der Browser, der das Abo angelegt hat.
"""

import base64
import json
import os
import time
from urllib.parse import urlsplit

import httpx
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from server.anbieter.form import AnbieterFehler

DATENSATZ = 4096                       # Größe eines Datensatzes (rs); eine Mitteilung passt immer in einen
GUELTIG_STUNDEN = 12
AUFHEBEN_SEKUNDEN = 24 * 3600          # so lange hält der Push-Dienst eine Mitteilung für ein ausgeschaltetes Gerät
ZEIT_SEKUNDEN = 10


class AboWeg(AnbieterFehler):
    """Das Abo gibt es beim Push-Dienst nicht mehr (Gerät abgemeldet). Es kann gelöscht werden."""


def b64(daten: bytes) -> str:
    return base64.urlsafe_b64encode(daten).rstrip(b"=").decode()


def unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def neues_schluesselpaar() -> tuple[str, str]:
    """Ein VAPID-Schlüsselpaar: (privat als PEM, öffentlich für den Browser als Base64url)."""
    privat = ec.generate_private_key(ec.SECP256R1())
    pem = privat.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
    return pem, oeffentlich(pem)


def oeffentlich(pem: str) -> str:
    privat = serialization.load_pem_private_key(pem.encode(), None)
    return b64(privat.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint))


def _hkdf(salz: bytes, ikm: bytes, info: bytes, laenge: int) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=laenge, salt=salz, info=info).derive(ikm)


def verschluessele(nutzlast: bytes, p256dh: str, auth: str, salz: bytes | None = None) -> bytes:
    """Verschlüsselt die Nachricht für genau einen Browser (aes128gcm, ein Datensatz)."""
    empfaenger = unb64(p256dh)
    geheimnis = unb64(auth)
    eigen = ec.generate_private_key(ec.SECP256R1())
    eigen_oeffentlich = eigen.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    geteilt = eigen.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), empfaenger))
    ikm = _hkdf(geheimnis, geteilt, b"WebPush: info\x00" + empfaenger + eigen_oeffentlich, 32)
    salz = salz or os.urandom(16)
    cek = _hkdf(salz, ikm, b"Content-Encoding: aes128gcm\x00", 16)
    nonce = _hkdf(salz, ikm, b"Content-Encoding: nonce\x00", 12)
    chiffre = AESGCM(cek).encrypt(nonce, nutzlast + b"\x02", None)          # \x02: letzter Datensatz, ohne Auffüllen
    return salz + DATENSATZ.to_bytes(4, "big") + bytes([len(eigen_oeffentlich)]) + eigen_oeffentlich + chiffre


def vapid_kopf(endpunkt: str, pem: str, kontakt: str, jetzt: float | None = None) -> str:
    """Der Ausweis des Servers gegenüber dem Push-Dienst (ein mit ES256 unterschriebenes JWT)."""
    teile = urlsplit(endpunkt)
    kopf = b64(json.dumps({"typ": "JWT", "alg": "ES256"}, separators=(",", ":")).encode())
    inhalt = b64(json.dumps({"aud": f"{teile.scheme}://{teile.netloc}", "exp": int((jetzt or time.time()) + GUELTIG_STUNDEN * 3600),
                             "sub": kontakt}, separators=(",", ":")).encode())
    privat = serialization.load_pem_private_key(pem.encode(), None)
    r, s = decode_dss_signature(privat.sign(f"{kopf}.{inhalt}".encode(), ec.ECDSA(hashes.SHA256())))
    unterschrift = b64(r.to_bytes(32, "big") + s.to_bytes(32, "big"))
    return f"vapid t={kopf}.{inhalt}.{unterschrift}, k={oeffentlich(pem)}"


def sende(abo: dict, nachricht: dict, pem: str, kontakt: str, dringend: bool = False) -> None:
    """Schickt eine Mitteilung an ein Abo ({endpunkt, p256dh, auth}). AboWeg, wenn das Gerät nicht mehr da ist."""
    koerper = verschluessele(json.dumps(nachricht, ensure_ascii=False).encode(), abo["p256dh"], abo["auth"])
    try:
        antwort = httpx.post(abo["endpunkt"], content=koerper, timeout=ZEIT_SEKUNDEN, headers={
            "Content-Encoding": "aes128gcm", "Content-Type": "application/octet-stream", "TTL": str(AUFHEBEN_SEKUNDEN),
            "Urgency": "high" if dringend else "normal", "Authorization": vapid_kopf(abo["endpunkt"], pem, kontakt)})
    except httpx.HTTPError as fehler:
        raise AnbieterFehler(f"Push-Dienst nicht erreichbar: {type(fehler).__name__}") from None
    if antwort.status_code in (404, 410):
        raise AboWeg("Das Gerät ist beim Push-Dienst nicht mehr angemeldet")
    if antwort.status_code >= 300:
        raise AnbieterFehler(f"Push-Dienst antwortet {antwort.status_code}: {antwort.text[:200]}")
