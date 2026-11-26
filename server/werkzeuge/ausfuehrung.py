"""Der einzige Weg, ein Werkzeug zu benutzen.

Braucht das Werkzeug eine Freigabe, wird nichts ausgeführt, sondern eine
Freigabe beantragt. Jeder Aufruf steht im Protokoll.
"""

import time

from server.freigaben.tuer import beantrage
from server.kern.tuer import protokolliere
from server.werkzeuge import verzeichnis
from server.werkzeuge.form import Kontext, Werkzeug


class UnbekanntesWerkzeug(Exception):
    pass


def _hole(name: str) -> Werkzeug:
    werkzeug = verzeichnis.hole(name)
    if werkzeug is None:
        raise UnbekanntesWerkzeug(name)
    return werkzeug


def _fuehre_aus(konto: dict, werkzeug: Werkzeug, eingabe: dict, freigabe_id: str | None = None) -> dict:
    einzelheiten = {"werkzeug": werkzeug.name, "art": werkzeug.art}
    if freigabe_id:
        einzelheiten["freigabe"] = freigabe_id
    beginn = time.monotonic()
    try:
        ergebnis = werkzeug.ausfuehren(Kontext(konto["firma_id"], konto["id"]), eingabe)
    except Exception as fehler:
        protokolliere(konto["firma_id"], "werkzeuge", "ausgefuehrt", konto["id"], ergebnis="fehler",
                      dauer_ms=int((time.monotonic() - beginn) * 1000),
                      einzelheiten={**einzelheiten, "fehler": str(fehler)})
        raise
    protokolliere(konto["firma_id"], "werkzeuge", "ausgefuehrt", konto["id"],
                  dauer_ms=int((time.monotonic() - beginn) * 1000), einzelheiten=einzelheiten)
    return ergebnis


def rufe_auf(konto: dict, name: str, eingabe: dict) -> dict:
    werkzeug = _hole(name)
    if not werkzeug.braucht_freigabe:
        return {"status": "erledigt", "ergebnis": _fuehre_aus(konto, werkzeug, eingabe)}
    freigabe_id = beantrage(konto, werkzeug.name, werkzeug.titel(eingabe), eingabe)
    protokolliere(konto["firma_id"], "werkzeuge", "freigabe_beantragt", konto["id"],
                  einzelheiten={"werkzeug": werkzeug.name, "freigabe": str(freigabe_id)})
    return {"status": "wartet_auf_freigabe", "freigabe_id": str(freigabe_id)}


def fuehre_freigegebenes_aus(konto: dict, freigabe: dict) -> dict:
    """Wird von den Freigaben nach einem Ja aufgerufen."""
    return _fuehre_aus(konto, _hole(freigabe["werkzeug"]), freigabe["eingabe"], str(freigabe["id"]))
