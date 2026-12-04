"""Die Wahl einer Firma: welche Adapter ein- und welche ausgeschaltet sind."""

from uuid import UUID

from server.anbindungen.verzeichnis import ADAPTER, NACH_ID
from server.kern.tuer import firmen_verbindung

LEITUNG = ("inhaber", "fuehrungskraft")


def _gewaehlt(firma_id: UUID) -> dict[str, bool]:
    with firmen_verbindung(firma_id) as verbindung:
        return {zeile["adapter"]: zeile["eingeschaltet"]
                for zeile in verbindung.execute("SELECT adapter, eingeschaltet FROM anbindungen").fetchall()}


def stand(firma_id: UUID) -> list[dict]:
    """Alle Adapter mit dem, was für diese Firma gilt."""
    gewaehlt = _gewaehlt(firma_id)
    return [{"id": a.id, "bereich": a.bereich, "name": a.name, "beschreibung": a.beschreibung, "gebaut": a.gebaut, "persoenlich": a.persoenlich,
             "eingeschaltet": a.gebaut and gewaehlt.get(a.id, a.standard)} for a in ADAPTER]


def ist_an(firma_id: UUID, adapter: str) -> bool:
    return any(eintrag["id"] == adapter and eintrag["eingeschaltet"] for eintrag in stand(firma_id))


def eingeschaltete(firma_id: UUID, bereich: str) -> list[str]:
    return [eintrag["id"] for eintrag in stand(firma_id) if eintrag["bereich"] == bereich and eintrag["eingeschaltet"]]


def schalte(konto: dict, adapter: str, an: bool) -> bool:
    """Schaltet einen Adapter für die Firma. Das darf nur die Leitung, und nur bei gebauten Adaptern."""
    bekannt = NACH_ID.get(adapter)
    if bekannt is None:
        raise ValueError("Diese Anbindung gibt es nicht")
    if not bekannt.gebaut:
        raise ValueError("Diese Anbindung ist noch nicht gebaut")
    if konto["rolle"] not in LEITUNG:
        return False
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "INSERT INTO anbindungen (firma_id, adapter, eingeschaltet, geaendert_von) VALUES (%s, %s, %s, %s) "
            "ON CONFLICT (firma_id, adapter) DO UPDATE SET eingeschaltet = EXCLUDED.eingeschaltet, "
            "geaendert_von = EXCLUDED.geaendert_von, geaendert_am = now()",
            (konto["firma_id"], adapter, an, konto["id"]))
    return True
