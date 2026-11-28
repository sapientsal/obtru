"""Neue Firmen mit echtem Konto einladen. Das Konto legt sein Passwort selbst fest, niemand sonst kennt es.

Solche Konten stehen nicht in der Liste der Testkonten. Man kommt nur mit
E-Mail und Passwort hinein.
"""

from datetime import datetime, timedelta, timezone

from server.kern import firmen, konten
from server.kern.datenbank import firmen_verbindung, system_verbindung
from server.kern.passwort import hash_passwort, neuer_schluessel, schluessel_hash

GUELTIG_TAGE = 3


def lade_ein(firmenname: str, name: str, email: str) -> dict:
    """Legt eine Testfirma mit einem Inhaber-Konto an. Gibt den einmaligen Schlüssel für den Einladungslink zurück."""
    firmenname, name, email = firmenname.strip(), name.strip(), email.strip().lower()
    if not firmenname or not name or "@" not in email:
        raise ValueError("Firma, Name und E-Mail-Adresse fehlen")
    if konten.finde_fuer_anmeldung(email) is not None:
        raise ValueError("Für diese E-Mail-Adresse gibt es schon ein Konto")
    firma_id = firmen.lege_firma_an(firmenname[:120], "test", None, grenze_sprachminuten=300, grenze_ki_aufrufe=3000,
                                    grenze_kosten_cent=5000)
    konto_id = konten.lege_konto_an(firma_id, email, name[:120], "inhaber", neuer_schluessel())   # unbekanntes Passwort bis zur Einladung
    return {"firma_id": firma_id, "konto_id": konto_id, "schluessel": erneuere(firma_id, konto_id)}


def erneuere(firma_id, konto_id) -> str:
    """Ein neuer Einladungslink für ein Konto, zum Beispiel wenn der alte abgelaufen ist."""
    schluessel = neuer_schluessel()
    with firmen_verbindung(firma_id) as verbindung:
        verbindung.execute("DELETE FROM einladungen WHERE konto_id = %s AND eingeloest_am IS NULL", (konto_id,))
        verbindung.execute("INSERT INTO einladungen (firma_id, konto_id, schluessel_hash, gueltig_bis) VALUES (%s, %s, %s, %s)",
                           (firma_id, konto_id, schluessel_hash(schluessel), datetime.now(timezone.utc) + timedelta(days=GUELTIG_TAGE)))
    return schluessel


def loese_ein(schluessel: str, passwort: str) -> dict:
    """Setzt das Passwort und verbraucht den Link. Gibt das Konto zurück. Wirft LookupError, wenn der Link nicht (mehr) gilt."""
    passwort_hash = hash_passwort(passwort)                     # prüft die Länge, bevor irgendetwas geändert wird
    with system_verbindung() as verbindung:
        zeile = verbindung.execute(
            "UPDATE einladungen SET eingeloest_am = now() WHERE schluessel_hash = %s AND eingeloest_am IS NULL AND gueltig_bis > now() "
            "RETURNING firma_id, konto_id", (schluessel_hash(schluessel),)).fetchone()
        if zeile is None:
            raise LookupError("Dieser Einladungslink gilt nicht mehr. Bitte um einen neuen.")
        verbindung.execute("UPDATE konten SET passwort_hash = %s WHERE id = %s", (passwort_hash, zeile["konto_id"]))
        konto = verbindung.execute(f"SELECT {konten.OEFFENTLICH} FROM konten WHERE id = %s", (zeile["konto_id"],)).fetchone()
    return konto
