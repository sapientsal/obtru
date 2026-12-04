"""Firmenstatus: Demo, Test, aktiv, gesperrt, dazu das Ablaufdatum."""

from dataclasses import dataclass
from datetime import date

STATUS = ("demo", "test", "aktiv", "gesperrt")


@dataclass(frozen=True)
class Zugang:
    erlaubt: bool
    grund: str = ""


def pruefe_zugang(status: str, laeuft_ab_am: date | None, heute: date) -> Zugang:
    """Darf diese Firma Obtru heute benutzen?"""
    if status not in STATUS:
        return Zugang(False, "Unbekannter Firmenstatus")
    if status == "gesperrt":
        return Zugang(False, "Der Zugang dieser Firma ist gesperrt")
    if laeuft_ab_am is not None and heute > laeuft_ab_am:
        art = {"demo": "Die Demo", "test": "Die Testphase"}.get(status, "Der Zugang")
        return Zugang(False, f"{art} ist am {laeuft_ab_am:%d.%m.%Y} abgelaufen")
    return Zugang(True)
