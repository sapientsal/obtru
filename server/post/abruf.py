"""Der Abruf: neue Mails und die Termine der nächsten Tage aus dem verbundenen Postfach holen."""

import asyncio
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from server.kern.tuer import berechne_kosten, buche_verbrauch, protokolliere
from server.post import ablage, bewerten, gmailfach, nachfassen

ADAPTER = "outlook"
ERSTER_RUECKBLICK_TAGE = 14
TERMINE_VORAUS_TAGE = 14
HOECHSTENS_JE_ORDNER = 300
ORT = ZoneInfo("Europe/Berlin")

_laeuft: set = set()
_nachgetragen: set = set()       # Konten, bei denen die Anhänge älterer Mails schon nachgetragen sind


async def rufe_ab(konto: dict) -> dict | None:
    """Holt Neues für ein Konto, aus Outlook und aus Gmail, je nachdem, was verbunden ist. Gibt None zurück, wenn kein Postfach
    verbunden ist oder schon ein Abruf läuft. Scheitert ein Postfach, wird das andere trotzdem geholt; der Fehler kommt danach."""
    if konto["id"] in _laeuft:
        return None
    _laeuft.add(konto["id"])
    try:
        ergebnis, gescheitert = None, None
        zugang = await anbindungen.outlook_zugang(konto)
        if zugang is not None:
            try:
                ergebnis = await _hole(konto, zugang)
            except anbieter.AnbieterFehler as fehler:
                await asyncio.to_thread(anbindungen.melde_verbindung, konto, ADAPTER, str(fehler))
                gescheitert = fehler
        try:
            aus_gmail = await _hole_gmail(konto)
        except anbieter.AnbieterFehler as fehler:
            aus_gmail, gescheitert = None, gescheitert or fehler
        if aus_gmail is not None:
            ergebnis = {"mails": (ergebnis or {}).get("mails", 0) + aus_gmail, "termine": (ergebnis or {}).get("termine", 0)}
        if gescheitert and ergebnis is None:
            raise gescheitert
        return ergebnis
    finally:
        _laeuft.discard(konto["id"])


async def _hole_gmail(konto: dict) -> int | None:
    """Neue Mails aus Gmail bewerten und speichern. None, wenn Gmail nicht verbunden ist. Gibt die Zahl der neuen Mails zurück."""
    neue = await gmailfach.neue(konto)
    if neue is None:
        return None
    eigene = (await asyncio.to_thread(anbindungen.verbindungen, konto)).get(gmailfach.ADAPTER, {})
    verbrauch = await bewerten.bewerte(neue, eigene.get("email") or "") if neue else []
    gespeichert = await asyncio.to_thread(ablage.speichere_mails, konto, neue)
    await asyncio.to_thread(_halte_fest, konto, verbrauch, gespeichert, 0, gmailfach.ADAPTER)
    if gespeichert:
        try:
            await nachfassen.pruefe(konto)
        except Exception as fehler:
            await asyncio.to_thread(protokolliere, konto["firma_id"], "post", "nachfassen", konto["id"], "fehler", None, 0,
                                    {"fehler": str(fehler)[:300]})
    return gespeichert


async def _hole(konto: dict, zugang: str) -> dict:
    zuletzt = await asyncio.to_thread(ablage.neueste_zeit, konto)
    seit = (zuletzt - timedelta(minutes=5) if zuletzt else datetime.now(UTC) - timedelta(days=ERSTER_RUECKBLICK_TAGE))
    seit_text = seit.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    gefunden = []
    for ordner in ("eingang", "gesendet"):
        gefunden += await anbieter.microsoft.mails(zugang, ordner, seit_text, HOECHSTENS_JE_ORDNER)
    schon_da = await asyncio.to_thread(ablage.bekannte, konto, [mail["fremd_id"] for mail in gefunden])
    neue = [mail for mail in gefunden if mail["fremd_id"] not in schon_da and mail["zeit"]]
    for mail in neue:                              # nur Name, Art und Größe der Anhänge, nicht der Inhalt
        mail["anhaenge"] = await anbieter.microsoft.anhaenge(zugang, mail["fremd_id"]) if mail.get("hat_anhaenge") else []
    eigene = (await asyncio.to_thread(anbindungen.verbindungen, konto)).get(ADAPTER, {})
    verbrauch = await bewerten.bewerte(neue, eigene.get("email") or eigene.get("name") or "") if neue else []
    gespeichert = await asyncio.to_thread(ablage.speichere_mails, konto, neue)

    heute = datetime.now(ORT).replace(hour=0, minute=0, second=0, microsecond=0)
    termine = await anbieter.microsoft.termine(zugang, (heute - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S"),
                                               (heute + timedelta(days=TERMINE_VORAUS_TAGE)).strftime("%Y-%m-%dT%H:%M:%S"))
    await asyncio.to_thread(ablage.ersetze_termine, konto, termine)
    await asyncio.to_thread(_halte_fest, konto, verbrauch, gespeichert, len(termine))
    if konto["id"] not in _nachgetragen:
        await _trage_anhaenge_nach(konto, zugang)
    try:
        await nachfassen.pruefe(konto)                # neue Antworten erledigen Vorgänge, fällige werden nachgefasst
    except Exception as fehler:
        await asyncio.to_thread(protokolliere, konto["firma_id"], "post", "nachfassen", konto["id"], "fehler", None, 0,
                                {"fehler": str(fehler)[:300]})
    return {"mails": gespeichert, "termine": len(termine)}


async def _trage_anhaenge_nach(konto: dict, zugang: str) -> None:
    """Einmal je Konto: Mails, die vor dem Erkennen von Anhängen gespeichert wurden, bekommen ihre Anhänge nachgetragen."""
    seit = (datetime.now(UTC) - timedelta(days=ERSTER_RUECKBLICK_TAGE)).strftime("%Y-%m-%dT%H:%M:%SZ")
    mit_anhang = [mail["fremd_id"] for mail in await anbieter.microsoft.mails(zugang, "eingang", seit, HOECHSTENS_JE_ORDNER) if mail.get("hat_anhaenge")]
    for fremd_id in await asyncio.to_thread(ablage.ohne_anhang_angaben, konto, mit_anhang):
        await asyncio.to_thread(ablage.setze_anhaenge, konto, fremd_id, await anbieter.microsoft.anhaenge(zugang, fremd_id))
    _nachgetragen.add(konto["id"])


def _halte_fest(konto: dict, verbrauch: list[dict], mails: int, termine: int, adapter: str = ADAPTER) -> None:
    anbindungen.melde_verbindung(konto, adapter, abgerufen=True)
    summe = sum(berechne_kosten({"denken": zaehler, "sprechen": {}})["summe"] for zaehler in verbrauch)
    if mails:                                   # ein Abruf ohne Neues ist keinen Eintrag wert
        protokolliere(konto["firma_id"], "post", "abgerufen", konto["id"], kosten_mikro=summe,
                      einzelheiten={"mails": mails, "termine": termine, "postfach": adapter, "kosten": {"denken": summe}})
    if verbrauch:
        buche_verbrauch(konto["firma_id"], ki_aufrufe=len(verbrauch), kosten_mikro=summe)


def starte_abruf(konto: dict) -> None:
    """Direkt nach dem Verbinden: gleich abrufen, ohne darauf zu warten."""
    async def sicher() -> None:
        try:
            await rufe_ab(konto)
        except Exception:
            pass                                 # der Fehler steht schon an der Verbindung, der nächste Lauf versucht es wieder

    aufgabe = asyncio.get_running_loop().create_task(sicher())
    _hintergrund.add(aufgabe)
    aufgabe.add_done_callback(_hintergrund.discard)


_hintergrund: set[asyncio.Task] = set()
