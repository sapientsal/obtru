"""Welche Adapter es gibt. Ein Adapter hängt etwas von außen an Obtru an.

Ein neuer Adapter bekommt hier einen Eintrag. Erst mit `gebaut = True` lässt
er sich einschalten. So sieht eine Firma auch, was noch kommt.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Adapter:
    id: str
    bereich: str          # wozu er gehört, zum Beispiel "meeting"
    name: str
    beschreibung: str
    standard: bool        # gilt, solange die Firma nichts gewählt hat
    gebaut: bool = True
    persoenlich: bool = False   # jede Person verbindet ihr eigenes Konto, die Firma schaltet nur frei


ADAPTER = (
    Adapter("meeting_vor_ort", "meeting", "Meeting vor Ort",
            "Das Handy liegt auf dem Tisch und Obtru schreibt mit.", True),
    Adapter("meeting_rechner_ton", "meeting", "Online-Meeting über den Ton des Rechners",
            "Für Teams, Zoom und Meet im Browser: Du teilst den Ton des Meetings, Obtru schreibt mit. "
            "Geht am Rechner in Chrome oder Edge.", True),
    Adapter("anruf_aufnahme", "meeting", "Anrufe aufnehmen und auswerten",
            "Du startest die Aufnahme selbst, bevor du einen Kunden anrufst. Danach bekommst du eine Auswertung nur für dich: "
            "was gut lief, was besser geht, was für ein Kunde das war und was daraus folgt. Dein Gesprächspartner muss zustimmen.", True),
    Adapter("meeting_teilnehmer", "meeting", "Online-Meeting mit Obtru als Teilnehmer",
            "Obtru tritt dem Meeting über den Link bei, für alle sichtbar. Braucht einen zusätzlichen Dienst.", False, gebaut=False),
)
ADAPTER += (
    Adapter("outlook", "post", "Outlook: Mails und Kalender",
            "Obtru liest deine Mails und Termine, um mitzudenken, und entwirft Antworten. Gesendet wird nur, was du freigibst. "
            "Jede Person verbindet ihr eigenes Postfach.", True, persoenlich=True),
)
ADAPTER += (
    Adapter("gmail", "post", "Gmail: lesen und senden",
            "Obtru liest Mails aus deinem Gmail (zum Beispiel Listen, die dir geschickt werden) und sendet aus deinem Gmail, "
            "immer erst nach deinem Ja. Dafür legst du in deinem Google-Konto ein App-Passwort an. Jede Person verbindet ihr eigenes Konto.",
            True, persoenlich=True),
    Adapter("google_kalender", "post", "Google Kalender",
            "Obtru liest deine Termine, um mitzudenken, und trägt neue Termine ein, verschiebt oder sagt sie ab, immer erst nach "
            "deinem Ja. Dafür meldest du dich einmal bei Google an. Jede Person verbindet ihren eigenen Kalender.", True, persoenlich=True),
)
ADAPTER += (
    Adapter("portal_accountable", "portale", "Accountable: Buchhaltung",
            "Obtru liest deine Buchhaltung bei Accountable. Kommt später: Accountable lässt automatische Browser derzeit nicht zu.",
            False, gebaut=False, persoenlich=True),
    Adapter("portal_hubspot", "portale", "HubSpot",
            "Obtru meldet sich mit deinem HubSpot-Zugang an und liest dort, zum Beispiel deine Deals und Kontakte. Dein Passwort wird "
            "nicht gespeichert, nur die Anmeldung. Einen Bestätigungscode gibst du selbst ein. Später geht es auch über einen API-Schlüssel.",
            True, persoenlich=True),
    Adapter("portal_crm", "portale", "Euer CRM",
            "Obtru meldet sich im CRM an und liest dort Zahlen, zum Beispiel wie viele Verträge gestern gemacht wurden. "
            "Dein Passwort wird nicht gespeichert, nur die Anmeldung. Jede Person meldet sich selbst an.", True, persoenlich=True),
)
NACH_ID = {adapter.id: adapter for adapter in ADAPTER}
