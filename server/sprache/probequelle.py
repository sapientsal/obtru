"""Ein Probe-Postfach für den Prüfsatz: Der starke Kopf arbeitet mit denselben Werkzeugen wie im Betrieb, aber auf
festen Beispieldaten aus prueffaelle.toml. Nichts wird gelesen, gespeichert oder gesendet."""

from datetime import date, datetime, time, timedelta
from uuid import NAMESPACE_URL, uuid5

ENTWURF = "Der Entwurf{wem} wird geschrieben und liegt gleich unter „Heute“ zum Prüfen. Er geht erst nach dem Ja der Person hinaus."


class Probe:
    """Die Quelle im Prüfsatz. daten: der Abschnitt [probe] der Fälle. postfach: ob eines verbunden ist. auftraege: welcher
    Stand der Aufträge gilt (ein Schlüssel unter probe.auftraege, leer: keine)."""

    def __init__(self, daten: dict, jetzt: datetime, postfach: bool = True, auftraege: str = ""):
        self.jetzt, self.postfach = jetzt, postfach
        self.chrome: list[tuple[str, str]] = []       # was im Prüfsatz an den Browser-Agenten ging
        self.mails = [{"id": uuid5(NAMESPACE_URL, f"probe:{nr}"), "ordner": m.get("ordner", "eingang"), "betreff": m["betreff"], "von_name": m["wer"],
                       "von_email": m.get("email", ""), "an": m.get("an", []), "zeit": jetzt - timedelta(days=m["vor_tagen"]), "zusammenfassung": m["worum"],
                       "art": m.get("art", "persoenlich"), "antwort_offen": m.get("offen", False), "anhaenge": [], "postfach": "", "privat": False,
                       "text": m.get("text", m["worum"])} for nr, m in enumerate(daten.get("mails", []))]
        self._termine = [{"beginn": datetime.combine(jetzt.date() + timedelta(days=t["in_tagen"]), time.fromisoformat(t["von"])),
                          "ende": datetime.combine(jetzt.date() + timedelta(days=t["in_tagen"]), time.fromisoformat(t["bis"])),
                          "ganztag": False, "titel": t["titel"], "ort": t.get("ort", "")} for t in daten.get("termine", [])]
        self._auftraege = list(daten.get("auftraege", {}).get(auftraege, []))
        self.neu = list(daten.get("neu", []))
        self.entworfen: list[str] = []                # was angelegt worden wäre, für den Schiedsrichter

    async def postfach_lage(self) -> list[dict]:
        return [{"name": "Geschäftlich", "dienst": "outlook", "privat": False, "gestoert": False, "fehler": "",
                 "zuletzt_abgerufen_am": self.jetzt - timedelta(minutes=4)}] if self.postfach else []

    async def suche_mails(self, worte: str, wer: str, tage: int, ordner: str) -> list[dict]:
        def passt(mail: dict) -> bool:
            wo = f"{mail['von_name']} {mail['von_email']} {' '.join(mail['an'])}".lower()
            return (all(teil.lower() in wo for teil in wer.split()) and (not ordner or mail["ordner"] == ordner)
                    and all(wort.lower() in f"{mail['betreff']} {mail['zusammenfassung']} {mail['von_name']}".lower() for wort in worte.split())
                    and mail["zeit"] > self.jetzt - timedelta(days=tage))
        return sorted((m for m in self.mails if passt(m)), key=lambda m: m["zeit"], reverse=True)[:15] if self.postfach else []

    async def lies_mail(self, mail_id) -> dict | None:
        return next((m for m in self.mails if m["id"] == mail_id), None)

    async def hole_neu(self) -> tuple[list[str], list[str]]:
        return (self.neu if self.postfach else []), []

    async def termine(self, ab: date, tage: int) -> list[dict]:
        return [t for t in self._termine if ab <= t["beginn"].date() < ab + timedelta(days=tage)]

    async def auftraege(self) -> list[dict]:
        return self._auftraege

    async def chrome_aufgabe(self) -> str:
        return getattr(self, "laeuft_im_chrome", "")

    async def im_chrome(self, aufgabe: str, website: str) -> str:
        self.chrome.append((aufgabe, website))
        return "Die Aufgabe läuft jetzt im Chrome der Person. Der Browser-Agent meldet sich selbst mit Rückfragen und dem Ergebnis."

    async def verwirf_entwurf(self, an_name: str) -> str:
        passend = [e for e in self.entworfen if not an_name or an_name.lower() in e.lower()]
        if not passend or (not an_name and len(passend) != 1):
            return "Dazu liegt kein eindeutiger Entwurf da. Frag die Person, an wen der Entwurf geht, den sie verwerfen will."
        self.entworfen = [e for e in self.entworfen if e not in passend]
        return f"Verworfen: {len(passend)} Entwurf. Gesendet wurde nichts."

    async def entwirf(self, anlass: str, mail_id, an: list[str], an_name: str) -> str:
        if not self.postfach:
            return "Es ist kein Postfach verbunden. Ohne Postfach kann ich keine Mail entwerfen."
        bezug = next((m for m in self.mails if m["id"] == mail_id), None)
        wem = bezug["von_name"] if bezug else an_name or ", ".join(an)
        if not wem:
            return "Für den Empfänger kenne ich keine Mail-Adresse. Frag die Person danach."
        self.entworfen.append(f"{'Antwort an' if bezug else 'Neue Mail an'} {wem}: {anlass}")
        return ENTWURF.format(wem=f" an {wem}")
