"""Ein Portal kennenlernen, im Hintergrund und sichtbar als Lauf des Browser-Agenten.

Obtru geht das Menü durch, lässt jede Seite in einem Satz beschreiben und merkt sich die wichtigen. Der Stand
(läuft, fertig, Fehler) liegt nur im Speicher; die gelernten Seiten in der Ablage.
"""

import asyncio
import logging
from datetime import date, datetime
from zoneinfo import ZoneInfo

from server.agenten import tuer as agenten
from server.anbieter import tuer as anbieter_tuer
from server.anbindungen import tuer as anbindungen
from server.kern.tuer import berechne_kosten, buche_verbrauch, protokolliere
from server.portale import ablage, erkunden
from server.portale.browser import PortalFehler
from server.portale.verzeichnis import Portal

log = logging.getLogger(__name__)
_erkundung: dict[tuple, dict] = {}         # läuft gerade ein Erkunden, und wie weit ist es: je Person und Portal
fehlbilder: dict[tuple, bytes] = {}          # wie die Seite nach einem gescheiterten Versuch aussah, je Person und Portal
_laufend: set[asyncio.Task] = set()


def heute() -> date:
    return datetime.now(ZoneInfo("Europe/Berlin")).date()


def starte_erkunden(konto: dict, portal: Portal) -> bool:
    """Lernt das Portal im Hintergrund kennen. Gibt False zurück, wenn das gerade schon läuft."""
    schluessel = (konto["id"], portal.id)
    if _erkundung.get(schluessel, {}).get("zustand") == "laeuft":
        return False
    _erkundung[schluessel] = {"zustand": "laeuft", "schritt": "Fange an …", "seiten": 0}
    aufgabe = asyncio.get_running_loop().create_task(_erkunde(konto, portal, _erkundung[schluessel]))
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)
    return True


def erkundung(konto: dict, portal: Portal) -> dict | None:
    return _erkundung.get((konto["id"], portal.id))


async def _erkunde(konto: dict, portal: Portal, stand_: dict) -> None:
    async with agenten.lauf(konto, "browser", f"{portal.name} kennenlernen") as lauf:
        await _erkunde_mit(konto, portal, stand_, lauf)
        if stand_.get("zustand") == "fehler":
            lauf.fehler = stand_.get("schritt", "")
        else:
            lauf.ergebnis = stand_.get("schritt", "")


async def _erkunde_mit(konto: dict, portal: Portal, stand_: dict, lauf) -> None:
    sitzung = await asyncio.to_thread(anbindungen.verbindungs_marken, konto, portal.adapter)
    try:
        if sitzung is None:
            raise PortalFehler(f"{portal.name} ist nicht verbunden")
        eigene = sitzung.get("startseite", "")
        if eigene or portal.start:                           # auch für Anmeldungen, die noch eine alte Startseite gespeichert haben
            sitzung = {**sitzung, "adresse": eigene or portal.start}
        try:
            seiten, zustand = await asyncio.wait_for(erkunden.gehe_durch(sitzung, lambda text: (stand_.update(schritt=text), lauf.schritt(text)),
                                                                         portal.vorlagen),
                                                     erkunden.DAUER_SEKUNDEN + 120)
        except TimeoutError:
            raise PortalFehler(f"{portal.name} hat zu lange nicht geantwortet. Versuch es mit „Neu kennenlernen“.") from None
        if not seiten:
            raise PortalFehler("Ich habe keine Seiten gefunden")
        stand_.update(schritt=f"Verstehe {len(seiten)} Seiten …", seiten=len(seiten))
        beschrieben, verbrauch = await erkunden.beschreibe(seiten, portal.name, konto["name"], heute())
        if eigene:
            beschrieben[0]["wichtig"] = True                 # die selbst gewählte Startseite liest Obtru immer mit
        await asyncio.to_thread(_merke_alles, konto, portal, beschrieben)
        await asyncio.to_thread(anbindungen.setze_verbindungs_marken, konto, portal.adapter, {**sitzung, "zustand": zustand})
        wichtige = [s["titel"] or s["adresse"] for s in beschrieben if s["wichtig"]]
        stand_.update(zustand="fertig", schritt=f"{len(beschrieben)} Seiten kennengelernt, wichtig: {', '.join(wichtige) or 'keine'}.",
                      gefunden=[s["titel"] for s in beschrieben][:40])
        summe = berechne_kosten({"denken": verbrauch, "sprechen": {}})["summe"]
        await asyncio.to_thread(buche_verbrauch, konto["firma_id"], ki_aufrufe=1, kosten_mikro=summe)
        await asyncio.to_thread(protokolliere, konto["firma_id"], "portale", "erkundet", konto["id"], kosten_mikro=summe,
                                einzelheiten={"portal": portal.id, "seiten": len(beschrieben), "wichtig": len(wichtige)})
    except PortalFehler as fehler:
        if fehler.bild:
            fehlbilder[(konto["id"], portal.id)] = fehler.bild
        stand_.update(zustand="fehler", schritt=str(fehler))
        if "Anmeldung" in str(fehler):
            await asyncio.to_thread(anbindungen.melde_verbindung, konto, portal.adapter, str(fehler))
    except anbieter_tuer.AnbieterFehler as fehler:
        stand_.update(zustand="fehler", schritt=f"Die Seiten habe ich gelesen, aber beim Verstehen hakte es: {fehler}. Versuch es gleich noch einmal.")
    except Exception as fehler:
        log.exception("Kennenlernen von %s gescheitert", portal.id)
        bis_dahin = stand_.get("schritt", "")[:200]
        stand_.update(zustand="fehler", schritt=f"Beim Kennenlernen von {portal.name} ging etwas schief ({type(fehler).__name__}).")
        await asyncio.to_thread(protokolliere, konto["firma_id"], "portale", "erkunden_gescheitert", konto["id"],
                                einzelheiten={"portal": portal.id, "fehler": type(fehler).__name__, "schritt": bis_dahin})


def _merke_alles(konto: dict, portal: Portal, seiten: list[dict]) -> None:
    for seite in seiten:
        ablage.merke_seite(konto, portal.id, seite["adresse"], seite["titel"], seite["inhalt"], ablage.fingerabdruck(seite["ueberschriften"]),
                           seite["weg"], seite["wichtig"])
        ablage.speichere_stand(konto, portal.id, seite["adresse"], seite["titel"], seite["text"])
