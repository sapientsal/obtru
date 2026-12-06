"""Die gemerkte Wahl für das Gespräch: Stimme, Gesprächskopf und Regler je Konto."""

from psycopg.types.json import Jsonb

from server.kern.tuer import firmen_verbindung

# Erlaubte Felder und ihre Art. Alles andere wird verworfen.
FELDER: dict[str, type | tuple[type, ...]] = {
    "kopf": str, "stimme": str, "modell": str, "voreilig": bool, "laufend": bool,
    "schwelleEnde": (int, float), "schwelleFrueh": (int, float),
}
MAX_TEXT = 100


def saeubere(werte: dict) -> dict:
    """Behält nur bekannte Felder mit passender Art."""
    sauber = {}
    for feld, art in FELDER.items():
        wert = werte.get(feld)
        if isinstance(wert, bool) and art is not bool:
            continue
        if isinstance(wert, art) and not (isinstance(wert, str) and len(wert) > MAX_TEXT):
            sauber[feld] = wert
    return sauber


def lies(konto: dict) -> dict:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute("SELECT werte FROM sprach_wahl WHERE konto_id = %s", (konto["id"],)).fetchone()
    return saeubere(zeile["werte"]) if zeile else {}


def speichere(konto: dict, werte: dict) -> dict:
    sauber = saeubere(werte)
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "INSERT INTO sprach_wahl (konto_id, firma_id, werte) VALUES (%s, %s, %s) "
            "ON CONFLICT (konto_id) DO UPDATE SET werte = EXCLUDED.werte, geaendert_am = now()",
            (konto["id"], konto["firma_id"], Jsonb(sauber)),
        )
    return sauber
