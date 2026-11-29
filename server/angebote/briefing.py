"""Der Teil der Händler-Angebote im Briefing: neue Listen, Mails, die auf das Ja warten, und Antworten der Händler."""

from server.angebote import antworten, senden
from server.briefing.tuer import Teil
from server.kern.tuer import firmen_verbindung

STUNDEN = 24


def briefing(konto: dict) -> Teil | None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        listen = verbindung.execute("SELECT name FROM angebot_listen WHERE konto_id = %s AND eingegangen_am > now() - make_interval(hours => %s) "
                                    "ORDER BY eingegangen_am DESC", (konto["id"], STUNDEN)).fetchall()
    bereit = senden.zahl(konto)["entwuerfe"]
    offen = antworten.liste(konto, nur_offene=True)
    interessiert = [a["haendler_name"] for a in offen if a["art"] == "interessiert"]
    zeilen = []
    if listen:
        zeilen.append("1 neue Angebotsliste ist gekommen." if len(listen) == 1 else f"{len(listen)} neue Angebotslisten sind gekommen.")
    if bereit:
        zeilen.append("1 Mail an einen Händler liegt bereit." if bereit == 1 else f"{bereit} Mails an Händler liegen bereit.")
    if interessiert:
        zeilen.append(f"Interesse gemeldet: {', '.join(interessiert[:3])}.")
    elif offen:
        zeilen.append("1 Händler hat geantwortet." if len(offen) == 1 else f"{len(offen)} Händler haben geantwortet.")
    if not zeilen:
        return None
    return Teil(zeilen, {"neue_listen": [l["name"] for l in listen[:6]], "mails_bereit": bereit,
                         "antworten": [{"haendler": a["haendler_name"], "art": a["art"], "worum": a["zusammenfassung"]} for a in offen[:6]]})
