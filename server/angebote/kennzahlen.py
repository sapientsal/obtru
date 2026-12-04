"""Kennzahlen der Händler-Angebote für die Übersicht: was in den letzten sieben Tagen geschah.

Nur Zahlen aus den eigenen Tabellen, nichts geschätzt. Die Übersicht zeigt sie als Kacheln,
solange es in diesem Bereich überhaupt schon etwas gibt.
"""

from server.kern.tuer import firmen_verbindung

TAGE = 7


def woche(konto: dict) -> dict:
    """Listen, gesendete Mails, Antworten und interessierte Händler der letzten sieben Tage, dazu ob es den Bereich schon gibt."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute(
            "SELECT (SELECT count(*) FROM angebot_listen WHERE konto_id = %(k)s AND eingegangen_am > now() - make_interval(days => %(t)s)) AS listen,"
            " (SELECT count(*) FROM angebot_mails WHERE konto_id = %(k)s AND status = 'gesendet'"
            "  AND gesendet_am > now() - make_interval(days => %(t)s)) AS gesendet,"
            " (SELECT count(*) FROM angebot_antworten WHERE konto_id = %(k)s AND art <> 'abwesend'"
            "  AND erhalten_am > now() - make_interval(days => %(t)s)) AS antworten,"
            " (SELECT count(DISTINCT coalesce(haendler_id::text, von)) FROM angebot_antworten WHERE konto_id = %(k)s AND art = 'interessiert'"
            "  AND erhalten_am > now() - make_interval(days => %(t)s)) AS interessiert,"
            " EXISTS (SELECT 1 FROM angebot_listen WHERE konto_id = %(k)s) AS genutzt",
            {"k": konto["id"], "t": TAGE}).fetchone()
    return dict(zeile)
