"""Der Ablauf einer Entscheidung: Ja führt aus, Nein verwirft. Beides steht im Protokoll."""

from collections.abc import Callable
from uuid import UUID

from server.freigaben import ablage
from server.kern.tuer import protokolliere

Ausfuehrer = Callable[[dict, dict], dict]
_ausfuehrer: Ausfuehrer | None = None


def setze_ausfuehrer(ausfuehrer: Ausfuehrer | None) -> None:
    """Wer eine freigegebene Aufgabe ausführt. Wird beim Start des Servers gesetzt."""
    global _ausfuehrer
    _ausfuehrer = ausfuehrer


def entscheide(konto: dict, freigabe_id: UUID, ja: bool) -> dict | None:
    freigabe = ablage.entscheide(konto, freigabe_id, ja)
    if freigabe is None:
        return None
    einzelheiten = {"freigabe": str(freigabe_id), "werkzeug": freigabe["werkzeug"]}
    protokolliere(konto["firma_id"], "freigaben", "freigegeben" if ja else "abgelehnt",
                  konto["id"], einzelheiten=einzelheiten)
    if not ja:
        return freigabe
    if _ausfuehrer is None:
        raise RuntimeError("Kein Ausführer für Freigaben gesetzt")
    try:
        ergebnis, gelungen = _ausfuehrer(konto, freigabe), True
    except Exception as fehler:  # Jeder Fehler wird festgehalten, nicht verschluckt.
        ergebnis, gelungen = {"fehler": str(fehler)}, False
    ablage.schliesse_ab(konto, freigabe_id, gelungen, ergebnis)
    return {**freigabe, "status": "ausgefuehrt" if gelungen else "fehlgeschlagen", "ergebnis": ergebnis}
