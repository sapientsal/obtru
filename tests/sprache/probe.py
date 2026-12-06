"""Eine Quelle zum Testen der Werkzeuge: ein kleines Postfach im Speicher."""

from datetime import datetime, timedelta
from uuid import uuid4

from server.sprache import werkzeuge

JETZT = datetime(2026, 12, 2, 10, 0, tzinfo=werkzeuge.ORT)


def mail(wer, betreff, worum, vor_tagen=0.0, ordner="eingang", **mehr):
    return {"id": uuid4(), "ordner": ordner, "betreff": betreff, "von_name": wer, "von_email": f"{wer.split()[0].lower()}@firma.test", "an": mehr.pop("an", ["salem@unfold.test"]),
            "zeit": JETZT - timedelta(days=vor_tagen), "zusammenfassung": worum, "art": mehr.pop("art", "persoenlich"), "antwort_offen": mehr.pop("offen", False),
            "anhaenge": [], "postfach": mehr.pop("postfach", ""), "privat": False, "text": mehr.pop("text", f"Text der Mail: {worum}"), **mehr}


class Quelle:
    def __init__(self, mails=None, lage=None, termine=None, auftraege=None, neu=None):
        self.mails = mails if mails is not None else [
            mail("Omar Hassan", "Zahlen November", "Bittet um die Zahlen vom November für Donnerstag.", 3, offen=True),
            mail("Dirk Hoffmann", "Vertragsentwurf", "Bittet um Prüfung des Vertragsentwurfs.", 1, offen=True),
            mail("Newsletter", "Fünf Tipps", "Tipps für den Dezember.", 0.1, art="rundschreiben")]
        self.lage = lage if lage is not None else [{"name": "Geschäftlich", "dienst": "outlook", "privat": False, "gestoert": False, "fehler": "",
                                                   "zuletzt_abgerufen_am": JETZT - timedelta(minutes=3)}]
        self._termine, self._auftraege, self.neu = termine or [], auftraege or [], neu or ([], [])
        self.gesucht, self.entworfen, self.im_chrome_laeuft = [], [], ""

    async def chrome_aufgabe(self):
        return self.im_chrome_laeuft

    async def postfach_lage(self):
        return self.lage

    async def suche_mails(self, worte, wer, tage, ordner):
        self.gesucht.append((worte, wer, tage, ordner))
        return [m for m in self.mails if all(w.lower() in m["von_name"].lower() for w in wer.split())
                and all(w.lower() in (m["betreff"] + m["zusammenfassung"]).lower() for w in worte.split())
                and m["zeit"] > JETZT - timedelta(days=tage) and (not ordner or m["ordner"] == ordner)]

    async def lies_mail(self, mail_id):
        return next((m for m in self.mails if m["id"] == mail_id), None)

    async def hole_neu(self):
        return self.neu

    async def termine(self, ab, tage):
        return [t for t in self._termine if ab <= t["beginn"].date() < ab + timedelta(days=tage)]

    async def auftraege(self):
        return self._auftraege

    async def verwirf_entwurf(self, an_name):
        self.verworfen = an_name
        return "Verworfen: 1 Entwurf an Tim. Gesendet wurde nichts."

    async def entwirf(self, anlass, mail_id, an, an_name):
        self.entworfen.append((anlass, mail_id, an, an_name))
        return "Der Entwurf wird geschrieben und liegt gleich unter „Heute“ zum Prüfen. Er geht erst nach dem Ja der Person hinaus."
