"""Die festen Testsätze und ihre eingesprochenen Aufnahmen."""

import tomllib
from functools import lru_cache
from pathlib import Path

from server.kern.tuer import firmen_verbindung

DATEI = Path(__file__).with_name("testsaetze.toml")
ERWARTUNGEN = ("beantworten", "nicht_wissen", "vorbereiten", "nachfragen")
MAX_BYTES = 30 * 16000 * 2   # 30 Sekunden Ton


@lru_cache(maxsize=1)
def saetze() -> list[dict]:
    liste = tomllib.loads(DATEI.read_text(encoding="utf-8"))["satz"]
    return [{"nr": nr, "text": satz["text"], "erwartet": satz["erwartet"]} for nr, satz in enumerate(liste, start=1)]


def uebersicht(konto: dict) -> list[dict]:
    """Alle Sätze, jeweils mit der Angabe, ob schon eine Aufnahme da ist."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        da = {zeile["satz"]: zeile["sekunden"] for zeile in verbindung.execute(
            "SELECT satz, octet_length(ton) / 32000.0 AS sekunden FROM sprach_aufnahmen WHERE konto_id = %s",
            (konto["id"],))}
    return [{**satz, "aufgenommen": satz["nr"] in da, "sekunden": round(float(da.get(satz["nr"], 0)), 1)}
            for satz in saetze()]


def speichere_aufnahme(konto: dict, nr: int, ton: bytes) -> None:
    if not any(satz["nr"] == nr for satz in saetze()):
        raise ValueError("Diesen Satz gibt es nicht")
    ton = ton[: len(ton) - (len(ton) % 2)]
    if not 3200 <= len(ton) <= MAX_BYTES:
        raise ValueError("Die Aufnahme ist zu kurz oder länger als 30 Sekunden")
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "INSERT INTO sprach_aufnahmen (konto_id, firma_id, satz, ton) VALUES (%s, %s, %s, %s) "
            "ON CONFLICT (konto_id, satz) DO UPDATE SET ton = EXCLUDED.ton, aufgenommen_am = now()",
            (konto["id"], konto["firma_id"], nr, ton),
        )


def lies_aufnahme(konto: dict, nr: int) -> bytes | None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute(
            "SELECT ton FROM sprach_aufnahmen WHERE konto_id = %s AND satz = %s", (konto["id"], nr)).fetchone()
    return bytes(zeile["ton"]) if zeile else None


def loesche_aufnahmen(konto: dict) -> int:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("DELETE FROM sprach_aufnahmen WHERE konto_id = %s", (konto["id"],)).rowcount
