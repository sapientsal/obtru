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
