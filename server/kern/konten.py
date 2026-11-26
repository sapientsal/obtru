"""Konten und Rollen.

Inhaber sieht alle Konten der Firma, Führungskraft sich und ihr Team,
Mitarbeiter nur sich selbst.
"""

from uuid import UUID

from server.kern.datenbank import firmen_verbindung, system_verbindung
from server.kern.passwort import hash_passwort

ROLLEN = ("inhaber", "fuehrungskraft", "mitarbeiter")
OEFFENTLICH = "id, firma_id, email, name, rolle, vorgesetzter_id, demo_konto, aktiv"


def lege_konto_an(
    firma_id: UUID,
    email: str,
    name: str,
    rolle: str,
    passwort: str,
    vorgesetzter_id: UUID | None = None,
    demo_konto: bool = False,
) -> UUID:
    if rolle not in ROLLEN:
        raise ValueError(f"Unbekannte Rolle: {rolle}")
    with firmen_verbindung(firma_id) as verbindung:
        zeile = verbindung.execute(
            "INSERT INTO konten (firma_id, email, name, rolle, passwort_hash, vorgesetzter_id, demo_konto) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id",
            (firma_id, email.strip().lower(), name, rolle, hash_passwort(passwort),
             vorgesetzter_id, demo_konto),
        ).fetchone()
    return zeile["id"]


def finde_fuer_anmeldung(email: str) -> dict | None:
    """Sucht über alle Firmen, weil die Firma vor der Anmeldung unbekannt ist."""
    with system_verbindung() as verbindung:
        return verbindung.execute(
            f"SELECT {OEFFENTLICH}, passwort_hash FROM konten WHERE email = %s",
            (email.strip().lower(),),
        ).fetchone()


def kuerzlich_aktive(tage: int = 7) -> list[dict]:
    """Konten über alle Firmen, die Obtru in den letzten Tagen selbst benutzt haben und deren Firma Zugang hat.

    Für Hintergrundläufe: So kostet ein ungenutztes Konto nichts. Was Hintergrundläufe selbst ins Protokoll
    schreiben, zählt nicht als Benutzung.
    """
    spalten = ", ".join(f"k.{spalte.strip()}" for spalte in OEFFENTLICH.split(","))
    with system_verbindung() as verbindung:
        return verbindung.execute(
            f"SELECT {spalten} FROM konten k JOIN firmen f ON f.id = k.firma_id "
            "WHERE k.aktiv AND f.status <> 'gesperrt' AND (f.laeuft_ab_am IS NULL OR f.laeuft_ab_am >= current_date) "
            "AND EXISTS (SELECT 1 FROM protokoll p WHERE p.konto_id = k.id AND p.zeit > now() - make_interval(days => %s) "
            "AND p.modul NOT IN ('auftraege', 'hinweise')) ORDER BY k.erstellt_am",
            (tage,),
        ).fetchall()


def sichtbare_konten(konto: dict) -> list[dict]:
    """Die Konten, die dieses Konto nach seiner Rolle sehen darf."""
    bedingung, werte = "", ()
    if konto["rolle"] == "fuehrungskraft":
        bedingung, werte = "WHERE id = %s OR vorgesetzter_id = %s", (konto["id"], konto["id"])
    elif konto["rolle"] != "inhaber":
        bedingung, werte = "WHERE id = %s", (konto["id"],)
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            f"SELECT {OEFFENTLICH} FROM konten {bedingung} ORDER BY name", werte
        ).fetchall()
