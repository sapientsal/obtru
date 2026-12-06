"""Geplantes Senden (Entscheidung 052): Die Person sagt jetzt Ja und nennt den Zeitpunkt, die Mail geht dann von selbst hinaus.

Das Ja zum Zeitpunkt ist die Freigabe. Sie steht im Protokoll. Bis die Mail hinausgeht, kann die Person es zurücknehmen.
Gesendet wird über denselben Weg wie sofort: über die Freigaben.
"""

import asyncio
from datetime import UTC, datetime, timedelta
from uuid import UUID

from server.kern.tuer import firmen_verbindung, protokolliere
from server.post import dateien, entwuerfe, senden

FRUEHESTENS = timedelta(minutes=1)
SPAETESTENS = timedelta(days=60)


def plane(konto: dict, entwurf_id: UUID, wann: datetime, jetzt: datetime | None = None) -> datetime:
    """Legt fest, wann ein fertiger Entwurf hinausgeht. Wirft LookupError, wenn es ihn nicht gibt, ValueError, wenn er noch
    nicht sendebereit ist oder der Zeitpunkt nicht passt."""
    jetzt = jetzt or datetime.now(UTC)
    if wann.tzinfo is None:
        raise ValueError("Der Zeitpunkt braucht eine Zeitzone")
    if not jetzt + FRUEHESTENS <= wann <= jetzt + SPAETESTENS:
        raise ValueError("Der Zeitpunkt muss in der Zukunft liegen, höchstens 60 Tage voraus")
    entwurf = entwuerfe.hole(konto, entwurf_id)
    if entwurf is None or entwurf["status"] != "offen":
        raise LookupError("Diesen Entwurf gibt es nicht mehr, oder er ist schon gesendet")
    grund = entwuerfe.bereit_zum_senden(entwurf, dateien.liste(konto, entwurf_id))
    if grund:
        raise ValueError(grund)
    _setze(konto, entwurf_id, wann)
    protokolliere(konto["firma_id"], "post", "senden_geplant", konto["id"], einzelheiten={"entwurf": str(entwurf_id), "senden_am": wann.isoformat()})
    return wann


def hebe_auf(konto: dict, entwurf_id: UUID) -> bool:
    """Die Person nimmt den Zeitpunkt zurück. Der Entwurf wartet wieder auf ihr Ja."""
    if not _setze(konto, entwurf_id, None):
        return False
    protokolliere(konto["firma_id"], "post", "senden_geplant_aufgehoben", konto["id"], einzelheiten={"entwurf": str(entwurf_id)})
    return True


def _setze(konto: dict, entwurf_id: UUID, wann: datetime | None) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("UPDATE post_entwuerfe SET senden_am = %s WHERE id = %s AND konto_id = %s AND status = 'offen' "
                                  "AND (%s::timestamptz IS NOT NULL OR senden_am IS NOT NULL)", (wann, entwurf_id, konto["id"], wann)).rowcount == 1


def _nimm_faellige(konto: dict, jetzt: datetime) -> list[UUID]:
    """Was jetzt dran ist. Der Zeitpunkt wird dabei gelöscht: So geht nichts zweimal hinaus, auch wenn zwei Läufe sich treffen."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return [zeile["id"] for zeile in verbindung.execute(
            "UPDATE post_entwuerfe SET senden_am = NULL WHERE konto_id = %s AND status = 'offen' AND senden_am <= %s RETURNING id",
            (konto["id"], jetzt)).fetchall()]


def _sende(konto: dict, entwurf_id: UUID) -> str:
    try:
        ergebnis = senden.gib_frei(konto, entwurf_id)
    except (LookupError, ValueError) as grund:               # inzwischen fehlt etwas: Der Entwurf bleibt und wartet wieder auf die Person
        protokolliere(konto["firma_id"], "post", "geplant_nicht_gesendet", konto["id"], "fehler", einzelheiten={"entwurf": str(entwurf_id), "grund": str(grund)[:300]})
        return "nicht"
    if ergebnis["status"] == "fehler":
        protokolliere(konto["firma_id"], "post", "geplant_nicht_gesendet", konto["id"], "fehler", einzelheiten={"entwurf": str(entwurf_id), "grund": ergebnis["fehler"][:300]})
        return "fehler"
    protokolliere(konto["firma_id"], "post", "gesendet", konto["id"], einzelheiten={"entwurf": str(entwurf_id), "geplant": True, "korrigiert": ergebnis["korrigiert"]})
    return "gesendet"


async def sende_faellige(konto: dict, jetzt: datetime | None = None) -> int:
    """Der Hintergrundlauf: sendet, was die Person für jetzt oder früher geplant hat. Gibt zurück, wie viele Mails hinausgingen."""
    faellige = await asyncio.to_thread(_nimm_faellige, konto, jetzt or datetime.now(UTC))
    return sum([await asyncio.to_thread(_sende, konto, entwurf_id) == "gesendet" for entwurf_id in faellige])
