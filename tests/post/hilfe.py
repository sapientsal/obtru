"""Gemeinsame Bausteine für die Tests der Post."""

from datetime import UTC, datetime, timedelta


def mail(fremd_id, ordner="eingang", faden="", vor_tagen=0.0, offen=False, **mehr):
    return {"fremd_id": fremd_id, "ordner": ordner, "faden": faden, "betreff": mehr.pop("betreff", f"Betreff {fremd_id}"),
            "von_name": mehr.pop("von_name", "Herr Brandt"), "von_email": "brandt@wobcom.test", "an": mehr.pop("an", ["salem@unfold.test"]),
            "zeit": (datetime.now(UTC) - timedelta(days=vor_tagen)).isoformat(), "vorschau": "Erste Zeilen.",
            "zusammenfassung": mehr.pop("zusammenfassung", "Worum es geht."), "art": "persoenlich", "antwort_offen": offen, **mehr}


def termin(fremd_id, beginn, ende, titel="Jour fixe", **mehr):
    return {"fremd_id": fremd_id, "titel": titel, "beginn": beginn, "ende": ende, "ganztag": False, "ort": "", "online": False,
            "teilnehmer": [], "abgesagt": False, **mehr}


def verbinde(monkeypatch, konto, adapter="outlook", email="salem@unfold.test", fach="", bezeichnung="", privat=False, lesen=False):
    """Legt eine echte Verbindung an, wie nach dem Verbinden eines Postfachs. Gibt ihre Zeile zurück (ohne Marken)."""
    from server.anbindungen import verbindung
    from server.kern import tresor
    import os
    if not os.environ.get("OBTRU_TRESOR_SCHLUESSEL"):           # ein Schlüssel je Test, sonst lassen sich frühere Marken nicht mehr öffnen
        monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())
    marken = {"passwort": "geheim"} if adapter == "gmail" else {"zugang": "zu", "erneuerung": "er", "laeuft_ab": 2e9}
    verbindung.speichere(konto, adapter, "Salem", email, marken, fach, bezeichnung)
    if lesen:
        verbindung.setze_postfach(konto, adapter, True, fach)
    eigene = next(v for v in verbindung.postfaecher(konto) if v["adapter"] == adapter and v["fach"] == fach)
    if privat:
        verbindung.benenne(konto, eigene["id"], privat=True)
    return next(v for v in verbindung.postfaecher(konto) if v["id"] == eigene["id"])
