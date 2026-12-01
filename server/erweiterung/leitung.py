"""Die Leitung zur Chrome-Erweiterung: wer gerade verbunden ist, und Aufträge dorthin schicken (Entscheidung 043).

Die Erweiterung hält eine Verbindung zum Server offen und weist sich mit ihrem Schlüssel aus. Der Server schickt einen
Auftrag („öffne diese Adresse“, „lies die Seite“) und wartet auf die Antwort. Ist kein Chrome verbunden, bleibt der Auftrag in der
Ablage liegen und geht hinaus, sobald sich die Erweiterung meldet. Der Stand liegt nur im Speicher dieses Servers.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from uuid import UUID

from server.erweiterung import ablage
from server.kern.tuer import protokolliere

FRIST_SEKUNDEN = 8.0
log = logging.getLogger(__name__)
Sender = Callable[[dict], Awaitable[None]]
_verbunden: dict[UUID, dict[UUID, Sender]] = {}          # konto_id → geraet_id → wie man dorthin schreibt
_zeigend: set = set()
_offen: dict[str, asyncio.Future] = {}                    # Auftrag, der auf die Bestätigung der Erweiterung wartet


def verbunden(konto: dict) -> bool:
    return bool(_verbunden.get(konto["id"]))


def melde_an(konto_id: UUID, geraet_id: UUID, sende: Sender) -> None:
    _verbunden.setdefault(konto_id, {})[geraet_id] = sende


def melde_ab(konto_id: UUID, geraet_id: UUID) -> None:
    _verbunden.get(konto_id, {}).pop(geraet_id, None)
    if not _verbunden.get(konto_id):
        _verbunden.pop(konto_id, None)


def zeige(konto: dict, meldung: dict) -> None:
    """Schickt jedem verbundenen Chrome der Person etwas zum Anzeigen (den Stand ihrer Aufgabe). Wartet nicht und wirft nie."""
    async def sicher(sende: Sender) -> None:
        try:
            await sende(meldung)
        except Exception:
            log.info("Stand ließ sich nicht an die Erweiterung schicken")

    try:
        schleife = asyncio.get_running_loop()
    except RuntimeError:
        return
    for sende in list(_verbunden.get(konto["id"], {}).values()):
        aufgabe = schleife.create_task(sicher(sende))
        _zeigend.add(aufgabe)
        aufgabe.add_done_callback(_zeigend.discard)


def bestaetige(nummer: str, fehler: str = "", ergebnis: dict | None = None) -> None:
    """Die Erweiterung meldet, wie ein Auftrag ausging, und bei „lies“, was sie gelesen hat."""
    wartet = _offen.get(nummer)
    if wartet and not wartet.done():
        wartet.set_result({"fehler": fehler, "ergebnis": ergebnis})


async def schicke(konto: dict, auftrag: dict, frist: float | None = None) -> dict | None:
    """Schickt einen Auftrag an den zuletzt verbundenen Chrome: {fehler ('' wenn es klappte), ergebnis}. None ohne Verbindung."""
    sender = list(_verbunden.get(konto["id"], {}).values())
    if not sender:
        return None
    nummer = str(auftrag["id"])
    wartet = _offen[nummer] = asyncio.get_running_loop().create_future()
    try:
        await sender[-1]({**{k: v for k, v in auftrag.items() if k not in ("id", "erstellt_am")}, "nr": nummer})
        return await asyncio.wait_for(wartet, frist or FRIST_SEKUNDEN)
    except TimeoutError:
        return {"fehler": "Chrome hat nicht geantwortet", "ergebnis": None}
    except Exception:
        log.exception("Auftrag an die Erweiterung ließ sich nicht schicken")
        return None                                   # die Verbindung war weg: der Auftrag wartet weiter
    finally:
        _offen.pop(nummer, None)


async def oeffne(konto: dict, adresse: str) -> str:
    """Öffnet eine Adresse im Chrome der Person. Gibt zurück: geoeffnet, wartet (Chrome ist zu) oder fehler."""
    nummer = await asyncio.to_thread(ablage.lege_auftrag_an, konto, "oeffne", adresse)
    ergebnis = await schicke(konto, {"id": nummer, "art": "oeffne", "adresse": adresse})
    if ergebnis is None:
        stand = "wartet"
    else:
        await asyncio.to_thread(ablage.schliesse_ab, konto, nummer, ergebnis["fehler"])
        stand = "fehler" if ergebnis["fehler"] else "geoeffnet"
    await asyncio.to_thread(protokolliere, konto["firma_id"], "erweiterung", "oeffne", konto["id"], "ok" if stand != "fehler" else "fehler",
                            einzelheiten={"adresse": adresse, "stand": stand})
    return stand


async def hole_nach(konto: dict) -> int:
    """Sobald sich ein Chrome meldet: was gewartet hat, geht jetzt hinaus. Gibt zurück, wie viel erledigt wurde."""
    erledigt = 0
    for auftrag in await asyncio.to_thread(ablage.wartende, konto):
        ergebnis = await schicke(konto, auftrag)
        if ergebnis is None:
            break
        await asyncio.to_thread(ablage.schliesse_ab, konto, auftrag["id"], ergebnis["fehler"])
        erledigt += ergebnis["fehler"] == ""
    return erledigt
