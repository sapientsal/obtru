"""Leads im täglichen Briefing und die Erinnerung an Fristen (Entscheidung 041, Schritt 5).

Im Briefing steht, wer heute auf der Anrufliste dran ist, welche Fristen bald ablaufen und ob neue Funde warten.
Zusätzlich meldet sich Obtru aufs Handy, wenn eine Frist in 7 Tagen und wenn sie morgen abläuft.
"""

from datetime import date, datetime, timedelta

from server.briefing.tuer import Teil
from server.leads import anrufe, funde
from server.mitteilungen import tuer as mitteilungen

FRIST_IM_BRIEFING_TAGE = 14
ERINNERN_TAGE = (7, 1)


def _tage(zahl: int) -> str:
    return "heute" if zahl == 0 else "morgen" if zahl == 1 else f"in {zahl} Tagen"


def fristen(konto: dict, heute: date, bis_tage: int = FRIST_IM_BRIEFING_TAGE) -> list[dict]:
    """Funde mit einer Frist in den nächsten Tagen, die nächste zuerst. Erledigtes (Termin, kein Interesse, gesperrt) zählt nicht."""
    offen = [f for f in funde.liste(konto) if f["frist"] and not f["anruf_stand"] and 0 <= (f["frist"] - heute).days <= bis_tage]
    return sorted(offen, key=lambda f: f["frist"])


def frist_satz(fund: dict, heute: date) -> str:
    was = fund["frist_was"] or "Frist"
    return f"{fund['name']}: {was} {_tage((fund['frist'] - heute).days)} ({fund['frist']:%d.%m.})"


def briefing(konto: dict, jetzt: datetime | None = None) -> Teil | None:
    jetzt = jetzt or datetime.now(anrufe.ORT)
    heute = jetzt.date()
    liste = anrufe.liste(konto, heute)
    bald = fristen(konto, heute)
    neu = [f for f in funde.liste(konto) if f["auf_liste_seit"] is None and f["erstellt_am"] > jetzt - timedelta(days=1)]
    zeilen = []
    if liste["heute"]:
        erste = liste["heute"][0]
        zeilen.append(f"Anrufliste: {len(liste['heute'])} heute dran, zuerst {erste['name']}" + (f" ({erste['wen']})" if erste["wen"] else "") + ".")
    if bald:
        zeilen.append("Frist: " + "; ".join(frist_satz(f, heute) for f in bald[:2]) + ".")
    if neu:
        zeilen.append(f"{len(neu)} {'neuer Fund wartet' if len(neu) == 1 else 'neue Funde warten'} unter Leads.")
    if not zeilen:
        return None
    return Teil(zeilen, {
        "anrufe_heute": [{"firma": e["name"], "wen": e["wen"], "warum_jetzt": e["warum_jetzt"], "versuche": e["versuche"]} for e in liste["heute"][:8]],
        "fristen": [{"firma": f["name"], "was": f["frist_was"], "am": f["frist"].isoformat()} for f in bald[:8]],
        "neue_funde": len(neu),
    })


def erinnere(konto: dict, heute: date | None = None) -> int:
    """Meldet Fristen aufs Handy, sieben Tage und einen Tag vorher. Jede Erinnerung nur einmal. Gibt die Zahl zurück."""
    heute = heute or datetime.now(anrufe.ORT).date()
    gemeldet = 0
    for fund in fristen(konto, heute, max(ERINNERN_TAGE)):
        tage = (fund["frist"] - heute).days
        if tage in ERINNERN_TAGE:
            wie = mitteilungen.melde(konto, "braucht_dich", f"Frist {_tage(tage)}: {fund['name']}"[:120],
                                     f"{fund['frist_was'] or 'Frist'} am {fund['frist']:%d.%m.%Y}. {fund['warum_jetzt']}"[:400], "leads",
                                     f"leadfrist:{fund['id']}:{tage}")
            gemeldet += wie != "schon_gemeldet"
    return gemeldet
