"""Passwörter und Sitzungsschlüssel. Gespeichert wird immer nur die Prüfsumme."""

import hashlib
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

_hasher = PasswordHasher()
MINDESTLAENGE = 10


def hash_passwort(passwort: str) -> str:
    if len(passwort) < MINDESTLAENGE:
        raise ValueError(f"Das Passwort braucht mindestens {MINDESTLAENGE} Zeichen")
    return _hasher.hash(passwort)


def pruefe_passwort(gespeichert: str, passwort: str) -> bool:
    try:
        return _hasher.verify(gespeichert, passwort)
    except (VerificationError, InvalidHashError):
        return False


def neuer_schluessel() -> str:
    return secrets.token_urlsafe(32)


def schluessel_hash(schluessel: str) -> str:
    return hashlib.sha256(schluessel.encode()).hexdigest()
