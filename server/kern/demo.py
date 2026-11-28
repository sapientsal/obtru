"""Demo- und Testkonten zum direkten Anmelden. Nur in der Test-Umgebung."""

from datetime import date, timedelta

from server.kern import firmen, konten
from server.kern.datenbank import system_verbindung
from server.kern.passwort import neuer_schluessel

# Name, Kürzel, Status, Ablauf in Tagen ab heute (None = kein Ablauf)
DEMO_FIRMEN = (
    ("Testfirma Nord", "nord", "aktiv", None),
    ("Testfirma Süd", "sued", "test", 14),
    ("Testfirma Abgelaufen", "abgelaufen", "demo", -1),
    ("Testfirma Autohandel", "autohandel", "aktiv", None),      # Händler-Angebote (Entscheidung 026), vorerst ohne Passwort
)
PERSONEN = (("inhaber", "Inhaber"), ("fuehrungskraft", "Führungskraft"), ("mitarbeiter", "Mitarbeiter"))


def _ablauf(tage: int | None) -> date | None:
    return None if tage is None else date.today() + timedelta(days=tage)


def richte_ein() -> None:
    """Legt die Testfirmen an, falls sie fehlen, und frischt die Ablaufdaten auf."""
    with system_verbindung() as verbindung:
        vorhanden = {
            zeile["name"]: zeile["id"]
            for zeile in verbindung.execute(
                "SELECT DISTINCT f.name, f.id FROM firmen f JOIN konten k ON k.firma_id = f.id WHERE k.demo_konto"
            )
        }
    for name, kurz, status, tage in DEMO_FIRMEN:
        if name in vorhanden:
            firmen.setze_status(vorhanden[name], status, _ablauf(tage))
            continue
        firma = firmen.lege_firma_an(
            name, status, _ablauf(tage),
            grenze_sprachminuten=60, grenze_ki_aufrufe=500, grenze_kosten_cent=2000,
        )
        vorgesetzt = None
        for rolle, titel in PERSONEN:
            konto = konten.lege_konto_an(
                firma, f"{rolle}@{kurz}.obtru.test", f"{titel} {name.split()[-1]}", rolle,
                neuer_schluessel(), vorgesetzter_id=vorgesetzt if rolle == "mitarbeiter" else None,
                demo_konto=True,
            )
            if rolle == "fuehrungskraft":
                vorgesetzt = konto


def demo_konten() -> list[dict]:
    with system_verbindung() as verbindung:
        return verbindung.execute(
            "SELECT k.email, k.name, k.rolle, f.name AS firma, f.status FROM konten k "
            "JOIN firmen f ON f.id = k.firma_id WHERE k.demo_konto ORDER BY f.name, "
            "array_position(ARRAY['inhaber', 'fuehrungskraft', 'mitarbeiter'], k.rolle)"
        ).fetchall()
