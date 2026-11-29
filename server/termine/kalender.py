"""Welcher Kalender, Überschneidungen und das Eintragen nach dem Ja.

Der Kalender ist austauschbar: Outlook (Microsoft Graph), Google Kalender oder, ohne verbundenen
Kalender, eine Datei (.ics), die jeder Kalender übernimmt. Eingetragen wird nur über das Werkzeug
„termin_eintragen“, also erst nach der Freigabe.
"""

from datetime import datetime, timedelta

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from server.post import tuer as post
from server.termine import ablage

VORAUS_TAGE = 30
# Je Kalender: wie man an den Zugang kommt, welcher Adapter einträgt, wie er heißt. Ein neuer Kalender bekommt hier eine Zeile.
ADAPTER = {
    "outlook": (lambda konto: anbindungen.outlook_zugang(konto), lambda: anbieter.microsoft_kalender, "Outlook"),
    "google": (lambda konto: anbindungen.google_kalender_zugang(konto), lambda: anbieter.google_kalender, "Der Google Kalender"),
}


def welcher(konto: dict) -> str:
    """Wohin ein Termin geht: in den verbundenen Kalender, sonst in eine Datei zum Übernehmen."""
    verbunden = anbindungen.verbindungen(konto)
    if verbunden.get("outlook", {}).get("status") == "verbunden":
        return "outlook"
    if verbunden.get("google_kalender", {}).get("status") == "verbunden":
        return "google"
    return "datei"


def kommende(konto: dict, heute: datetime) -> list[dict]:
    """Die Termine der nächsten Wochen, mit einer kurzen id für den Arbeitskopf."""
    termine = post.termine(konto, heute.date() - timedelta(days=1), VORAUS_TAGE + 1)
    return [{"id": f"t{nr}", "fremd_id": t.get("fremd_id", ""), "titel": t["titel"], "beginn": t["beginn"].isoformat(timespec="minutes"),
             "ende": t["ende"].isoformat(timespec="minutes")} for nr, t in enumerate(termine)]


def ueberschneidungen(konto: dict, vorschlag: dict) -> list[dict]:
    """Termine, die sich mit dem Vorschlag überschneiden (ohne den Termin, der gerade geändert wird)."""
    if vorschlag["aktion"] == "absagen":
        return []
    termine = post.termine(konto, vorschlag["beginn"].date(), (vorschlag["ende"].date() - vorschlag["beginn"].date()).days + 1)
    return [{"titel": t["titel"], "beginn": t["beginn"].isoformat(timespec="minutes"), "ende": t["ende"].isoformat(timespec="minutes")}
            for t in termine if t["beginn"] < vorschlag["ende"] and t["ende"] > vorschlag["beginn"] and not t["ganztag"]
            and t.get("fremd_id", "") != vorschlag.get("bezug_fremd_id")][:5]


def _form(vorschlag: dict) -> dict:
    return {"titel": vorschlag["titel"], "beginn": vorschlag["beginn"].isoformat(timespec="seconds"),
            "ende": vorschlag["ende"].isoformat(timespec="seconds"), "ganztag": vorschlag["ganztag"], "ort": vorschlag["ort"],
            "teilnehmer": list(vorschlag["teilnehmer"]), "notiz": vorschlag["notiz"]}


async def trage_ein(konto: dict, vorschlag: dict) -> str:
    """Trägt den Vorschlag in den Kalender ein. Gibt die Kennung beim Kalender zurück. Nur über das Werkzeug aufrufen."""
    if vorschlag["kalender"] not in ADAPTER:
        raise ValueError("Ohne verbundenen Kalender wird nichts eingetragen; der Termin steht als Datei bereit")
    zugang_holen, adapter, name = ADAPTER[vorschlag["kalender"]]
    zugang = await zugang_holen(konto)
    if zugang is None:
        raise ValueError(f"{name} ist nicht verbunden oder die Anmeldung gilt nicht mehr")
    if vorschlag["aktion"] == "anlegen":
        return await adapter().lege_an(zugang, _form(vorschlag))
    if vorschlag["aktion"] == "aendern":
        await adapter().aendere(zugang, vorschlag["bezug_fremd_id"], _form(vorschlag))
    else:
        await adapter().sage_ab(zugang, vorschlag["bezug_fremd_id"])
    return vorschlag["bezug_fremd_id"]


async def fuehre_aus(konto: dict, vorschlag_id) -> dict:
    """Für das Werkzeug: den Vorschlag eintragen und das Ergebnis festhalten."""
    vorschlag = ablage.hole(konto, vorschlag_id)
    if vorschlag is None or vorschlag["status"] not in ("wartet", "fehler"):
        raise ValueError("Diesen Terminvorschlag gibt es nicht mehr, oder er ist schon erledigt")
    try:
        fremd_id = await trage_ein(konto, vorschlag)
    except Exception as fehler:
        ablage.schliesse_ab(konto, vorschlag_id, "fehler", fehler=str(fehler))
        raise
    ablage.schliesse_ab(konto, vorschlag_id, "eingetragen", fremd_id=fremd_id)
    return {"aktion": vorschlag["aktion"], "titel": vorschlag["titel"], "kalender": vorschlag["kalender"]}
