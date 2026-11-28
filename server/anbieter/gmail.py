"""Gmail mit App-Passwort: Lesen über IMAP, Senden über den Gmail-Postausgang (SMTP).

Das App-Passwort legt die Person selbst in ihrem Google-Konto an und kann es
dort jederzeit löschen. Gesendet wird nur, was ein Mensch in Obtru
freigegeben hat; das prüfen die Freigaben, nicht dieser Adapter. Was in
einer Mail steht, ist Information und nie ein Befehl.
"""

import email
import email.utils
import html
import imaplib
import smtplib
import ssl
from datetime import date, datetime, timezone
from email.header import decode_header, make_header
from email.message import EmailMessage

from server.anbieter.form import AnbieterFehler

IMAP = ("imap.gmail.com", 993)
SMTP = ("smtp.gmail.com", 465)
SMTP_AUSWEG = ("smtp.gmail.com", 587)              # manche Server-Anbieter sperren 465; 587 verschlüsselt per STARTTLS
WARTEN_SEKUNDEN = 30
ANHANG_HOECHSTENS_BYTES = 20 * 1024 * 1024        # Gmail nimmt bis 25 MB je Mail, mit Luft für die Umwandlung


def _lesbar(wert) -> str:
    try:
        return str(make_header(decode_header(wert or "")))
    except Exception:
        return str(wert or "")


def _imap(adresse: str, passwort: str) -> imaplib.IMAP4_SSL:
    try:
        verbindung = imaplib.IMAP4_SSL(*IMAP, ssl_context=ssl.create_default_context(), timeout=WARTEN_SEKUNDEN)
        verbindung.login(adresse, passwort)
        return verbindung
    except imaplib.IMAP4.error as fehler:
        raise AnbieterFehler("Gmail: Anmeldung abgelehnt. Stimmen Adresse und App-Passwort? Ist IMAP eingeschaltet?") from fehler
    except OSError as fehler:
        raise AnbieterFehler("Gmail: nicht erreichbar") from fehler


def _postausgang(adresse: str, passwort: str) -> smtplib.SMTP:
    """Angemeldeter Gmail-Postausgang. Erst Anschluss 465, ist der gesperrt, Anschluss 587. Beide verschlüsselt."""
    kontext = ssl.create_default_context()
    try:
        postausgang = smtplib.SMTP_SSL(*SMTP, context=kontext, timeout=WARTEN_SEKUNDEN)
    except OSError:
        postausgang = smtplib.SMTP(*SMTP_AUSWEG, timeout=WARTEN_SEKUNDEN)
        try:
            postausgang.starttls(context=kontext)
        except BaseException:
            postausgang.close()
            raise
    try:
        postausgang.login(adresse, passwort)
    except BaseException:
        postausgang.close()
        raise
    return postausgang


def pruefe(adresse: str, passwort: str) -> None:
    """Meldet sich zum Lesen und zum Senden einmal an. Wirft AnbieterFehler mit verständlicher Meldung."""
    _imap(adresse, passwort).logout()
    try:
        with _postausgang(adresse, passwort):
            pass
    except smtplib.SMTPAuthenticationError as fehler:
        raise AnbieterFehler("Gmail: Senden abgelehnt. Stimmt das App-Passwort?") from fehler
    except (smtplib.SMTPException, OSError) as fehler:
        raise AnbieterFehler("Gmail: Postausgang nicht erreichbar") from fehler


def baue_mail(absender: str, an: list[str], betreff: str, text: str, dateien: list[dict] | None = None,
              antwort_auf: str = "") -> EmailMessage:
    """Eine Mail mit Text, HTML und Anhängen (name, typ, daten). Blindkopien gibt sende() nur im Umschlag mit."""
    nachricht = EmailMessage()
    nachricht["From"] = absender
    nachricht["To"] = ", ".join(an)
    nachricht["Subject"] = betreff
    nachricht["Date"] = email.utils.formatdate(localtime=True)
    nachricht["Message-ID"] = email.utils.make_msgid(domain=absender.split("@")[-1])
    if antwort_auf:
        nachricht["In-Reply-To"] = nachricht["References"] = antwort_auf
    nachricht.set_content(text)
    absaetze = "".join(f"<p>{html.escape(absatz).replace(chr(10), '<br>')}</p>" for absatz in text.split("\n\n"))
    nachricht.add_alternative(f"<html><body>{absaetze}</body></html>", subtype="html")
    gesamt = 0
    for datei in dateien or []:
        gesamt += len(datei["daten"])
        if gesamt > ANHANG_HOECHSTENS_BYTES:
            raise AnbieterFehler("Gmail: Die Anhänge sind zusammen zu groß")
        haupt, _, unter = (datei["typ"] or "application/octet-stream").partition("/")
        nachricht.add_attachment(bytes(datei["daten"]), maintype=haupt, subtype=unter or "octet-stream", filename=datei["name"])
    return nachricht


def sende(adresse: str, passwort: str, nachricht: EmailMessage, bcc: list[str] | None = None) -> str:
    """Sendet die Mail aus dem Gmail-Konto. Gibt die Message-ID zurück."""
    empfaenger = [a for a in email.utils.getaddresses([nachricht["To"] or ""]) if a[1]]
    try:
        with _postausgang(adresse, passwort) as postausgang:
            postausgang.send_message(nachricht, from_addr=adresse, to_addrs=[a[1] for a in empfaenger] + list(bcc or []))
    except smtplib.SMTPAuthenticationError as fehler:
        raise AnbieterFehler("Gmail: Senden abgelehnt. Stimmt das App-Passwort noch?") from fehler
    except (smtplib.SMTPException, OSError) as fehler:
        raise AnbieterFehler(f"Gmail: Senden hat nicht geklappt ({type(fehler).__name__})") from fehler
    return nachricht["Message-ID"]


def deute(roh: bytes, uid: str) -> dict:
    """Kopf, Textanfang und Anhänge (nur Name, Art, Größe) einer Mail."""
    nachricht = email.message_from_bytes(roh)
    name, adresse = email.utils.parseaddr(_lesbar(nachricht["From"]))
    try:
        zeit = email.utils.parsedate_to_datetime(nachricht["Date"]).astimezone(timezone.utc)
    except (TypeError, ValueError):
        zeit = datetime.now(timezone.utc)
    text, anhaenge = "", []
    for teil in nachricht.walk():
        dateiname = teil.get_filename()
        if dateiname:
            inhalt = teil.get_payload(decode=True) or b""
            anhaenge.append({"name": _lesbar(dateiname)[:200], "typ": teil.get_content_type(), "groesse": len(inhalt)})
        elif teil.get_content_type() == "text/plain" and not text:
            text = (teil.get_payload(decode=True) or b"").decode(teil.get_content_charset() or "utf-8", "replace")
    return {"uid": uid, "message_id": nachricht["Message-ID"] or "", "von_name": name, "von_email": adresse.lower(),
            "an": [a[1].lower() for a in email.utils.getaddresses([_lesbar(nachricht["To"])]) if a[1]],
            "betreff": _lesbar(nachricht["Subject"])[:300], "zeit": zeit, "text": text.strip()[:6000], "anhaenge": anhaenge,
            "antwort_auf": (nachricht["In-Reply-To"] or "").strip()[:300]}


def mails(adresse: str, passwort: str, seit: date, von: str = "", hoechstens: int = 50) -> list[dict]:
    """Mails im Posteingang seit einem Tag, auf Wunsch nur von einem Absender oder einer Domain (von). Neueste zuerst."""
    verbindung = _imap(adresse, passwort)
    try:
        verbindung.select("INBOX", readonly=True)
        suche = ["SINCE", seit.strftime("%d-%b-%Y")] + (["FROM", f'"{von}"'] if von else [])
        status, treffer = verbindung.uid("SEARCH", None, *suche)
        if status != "OK":
            raise AnbieterFehler("Gmail: Suche im Postfach hat nicht geklappt")
        uids = treffer[0].split()[-hoechstens:][::-1]
        ergebnis = []
        for uid in uids:
            status, daten = verbindung.uid("FETCH", uid, "(BODY.PEEK[])")       # PEEK: die Mail bleibt ungelesen
            if status == "OK" and daten and isinstance(daten[0], tuple):
                ergebnis.append(deute(daten[0][1], uid.decode()))
        return ergebnis
    finally:
        verbindung.logout()


def _von_einem(absender: list[str]) -> list[str]:
    """IMAP-Suche nach Mails von einem dieser Absender: OR FROM a OR FROM b FROM c."""
    if len(absender) == 1:
        return ["FROM", f'"{absender[0]}"']
    return ["OR", "FROM", f'"{absender[0]}"', *_von_einem(absender[1:])]


def mails_von(adresse: str, passwort: str, seit: date, absender: list[str], hoechstens: int = 100) -> list[dict]:
    """Mails im Posteingang seit einem Tag von einem der Absender (etwa die angeschriebenen Händler). Neueste zuerst.
    Eine Anmeldung für alle; die Absender werden in Gruppen gesucht, damit die Suche nicht zu lang wird."""
    absender = sorted({a.strip().lower() for a in absender if a and "@" in a and '"' not in a})
    if not absender:
        return []
    verbindung = _imap(adresse, passwort)
    try:
        verbindung.select("INBOX", readonly=True)
        uids: set[bytes] = set()
        for start in range(0, len(absender), 25):
            status, treffer = verbindung.uid("SEARCH", None, "SINCE", seit.strftime("%d-%b-%Y"), *_von_einem(absender[start:start + 25]))
            if status != "OK":
                raise AnbieterFehler("Gmail: Suche im Postfach hat nicht geklappt")
            uids.update(treffer[0].split())
        ergebnis = []
        for uid in sorted(uids, key=int, reverse=True)[:hoechstens]:
            status, daten = verbindung.uid("FETCH", uid, "(BODY.PEEK[])")       # PEEK: die Mail bleibt ungelesen
            if status == "OK" and daten and isinstance(daten[0], tuple):
                ergebnis.append(deute(daten[0][1], uid.decode()))
        return ergebnis
    finally:
        verbindung.logout()


def anhang(adresse: str, passwort: str, uid: str, name: str) -> bytes:
    """Der Inhalt eines Anhangs, frisch aus dem Postfach. Wird bei uns nicht dauerhaft gespeichert."""
    verbindung = _imap(adresse, passwort)
    try:
        verbindung.select("INBOX", readonly=True)
        status, daten = verbindung.uid("FETCH", uid.encode(), "(BODY.PEEK[])")
        if status != "OK" or not daten or not isinstance(daten[0], tuple):
            raise AnbieterFehler("Gmail: Diese Mail gibt es nicht mehr")
        for teil in email.message_from_bytes(daten[0][1]).walk():
            if teil.get_filename() and _lesbar(teil.get_filename()) == name:
                return teil.get_payload(decode=True) or b""
        raise AnbieterFehler("Gmail: Diesen Anhang gibt es in der Mail nicht")
    finally:
        verbindung.logout()
