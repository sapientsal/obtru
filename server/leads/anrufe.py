"""Die Anrufliste: wen die Person anrufen will, wie jeder Anruf ausging und wann es weitergeht (Entscheidung 041, Schritt 4).

Angerufen wird von der Person selbst (Antippen der Nummer). Obtru hält das Ergebnis fest und setzt die Wiedervorlage.
Feste Regeln im Programm: höchstens 6 Versuche in 14 Tagen, danach ruht der Eintrag. „Nicht mehr anrufen“ setzt die Firma
auf die Sperrliste, die für alle Personen dieser Firma gilt. Wer gesperrt ist, kommt nie wieder auf eine Liste.
"""

from datetime import date, datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from server.kern.tuer import firmen_verbindung
from server.leads import funde, kontakt

ORT = ZoneInfo("Europe/Berlin")
# Kürzel: (Name für die Person, nach wie vielen Werktagen wieder anrufen – None: der Eintrag verlässt die Liste)
ERGEBNISSE: dict[str, tuple[str, int | None]] = {
    "nicht_erreicht": ("Nicht erreicht", 1), "besetzt": ("Besetzt", 1), "mailbox": ("Mailbox", 1), "sekretariat": ("Sekretariat", 2),
    "rueckruf": ("Rückruf vereinbart", 1), "falsche_nummer": ("Falsche Nummer", 1), "termin": ("Termin vereinbart", None),
    "kein_interesse": ("Kein Interesse", None), "nicht_mehr_anrufen": ("Nicht mehr anrufen", None),
}
ENDE = {"termin": "termin", "kein_interesse": "kein_interesse", "nicht_mehr_anrufen": "gesperrt"}
VERSUCHE_HOECHSTENS, VERSUCHE_TAGE = 6, 14
KONTAKT_PRUEFEN_TAGE = 90


class Gesperrt(Exception):
    """Diese Firma steht auf der Sperrliste."""


def plus_werktage(tag: date, anzahl: int) -> date:
    while anzahl > 0:
        tag += timedelta(days=1)
        anzahl -= tag.weekday() < 5
    return tag


def gesperrte(konto: dict) -> list[dict]:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("SELECT id, schluessel, name, telefon, grund, erstellt_am FROM lead_sperren ORDER BY erstellt_am DESC").fetchall()


def ist_gesperrt(konto: dict, schluessel: str, telefon: str = "") -> bool:
    nummer = kontakt.ziffern(telefon)
    return any(s["schluessel"] == schluessel or (nummer and s["telefon"] == nummer) for s in gesperrte(konto))


def entsperre(konto: dict, sperre_id: UUID) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("DELETE FROM lead_sperren WHERE id = %s", (sperre_id,)).rowcount == 1


def beste_nummer(fund: dict) -> tuple[str, str]:
    """Wen man zuerst anruft: die erste Person mit Durchwahl, sonst die Zentrale. Gibt (Nummer, Name) zurück."""
    for person in fund.get("kontakte", []):
        if person["telefon"]:
            return person["telefon"], person["name"]
    return fund.get("zentrale", ""), "Zentrale" if fund.get("zentrale") else ""


def setze_auf_liste(konto: dict, fund_id: UUID, an: bool = True) -> bool:
    """Nimmt einen Fund auf die Anrufliste oder wieder herunter. Wirft Gesperrt, wenn die Firma auf der Sperrliste steht."""
    fund = funde.hole(konto, fund_id)
    if fund is None:
        return False
    if an and ist_gesperrt(konto, fund["schluessel"], beste_nummer(fund)[0]):
        raise Gesperrt(f"{fund['name']} steht auf der Sperrliste")
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE lead_funde SET auf_liste_seit = CASE WHEN %s THEN coalesce(auf_liste_seit, now()) END, "
                           "wiedervorlage = CASE WHEN %s THEN wiedervorlage END WHERE id = %s AND konto_id = %s", (an, an, fund_id, konto["id"]))
    return True


def anrufe(konto: dict, tage: int | None = None) -> list[dict]:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("SELECT id, fund_id, ergebnis, notiz, erstellt_am FROM lead_anrufe WHERE konto_id = %s AND "
                                  "(%s::int IS NULL OR erstellt_am > now() - make_interval(days => %s)) ORDER BY erstellt_am DESC LIMIT 2000",
                                  (konto["id"], tage, tage)).fetchall()


def halte_fest(konto: dict, fund_id: UUID, ergebnis: str, notiz: str = "", wiedervorlage: date | None = None, heute: date | None = None) -> dict | None:
    """Hält einen Anruf fest und setzt, wie es weitergeht. Gibt {ergebnis, wiedervorlage, anruf_stand, ruht} zurück, None ohne Fund."""
    if ergebnis not in ERGEBNISSE:
        raise ValueError(f"Dieses Ergebnis gibt es nicht: {ergebnis}")
    fund, heute = funde.hole(konto, fund_id), heute or datetime.now(ORT).date()
    if fund is None:
        return None
    tage, stand = ERGEBNISSE[ergebnis][1], ENDE.get(ergebnis, "")
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("INSERT INTO lead_anrufe (firma_id, konto_id, fund_id, ergebnis, notiz) VALUES (%s, %s, %s, %s, %s)",
                           (konto["firma_id"], konto["id"], fund_id, ergebnis, " ".join(notiz.split())[:1000]))
        zeiten = [z["erstellt_am"].astimezone(ORT).date() for z in verbindung.execute(
            "SELECT erstellt_am FROM lead_anrufe WHERE fund_id = %s AND erstellt_am > now() - make_interval(days => %s) ORDER BY erstellt_am",
            (fund_id, VERSUCHE_TAGE)).fetchall()]
        ruht = stand == "" and len(zeiten) >= VERSUCHE_HOECHSTENS
        if stand:
            wieder = None
        elif ruht:                               # erst wieder, wenn der älteste der letzten sechs Versuche 14 Tage her ist
            wieder = zeiten[-VERSUCHE_HOECHSTENS] + timedelta(days=VERSUCHE_TAGE + 1)
        else:
            wieder = wiedervorlage if wiedervorlage and wiedervorlage >= heute else plus_werktage(heute, tage or 1)
        verbindung.execute("UPDATE lead_funde SET auf_liste_seit = coalesce(auf_liste_seit, now()), wiedervorlage = %s, anruf_stand = %s "
                           "WHERE id = %s AND konto_id = %s", (wieder, stand, fund_id, konto["id"]))
        if ergebnis == "nicht_mehr_anrufen":
            verbindung.execute("INSERT INTO lead_sperren (firma_id, schluessel, name, telefon, grund, gesperrt_von) VALUES (%s, %s, %s, %s, %s, %s) "
                               "ON CONFLICT (firma_id, schluessel) DO NOTHING",
                               (konto["firma_id"], fund["schluessel"], fund["name"], kontakt.ziffern(beste_nummer(fund)[0])[:40],
                                " ".join(notiz.split())[:300] or "Wollte nicht mehr angerufen werden", konto["id"]))
    return {"ergebnis": ergebnis, "wiedervorlage": wieder, "anruf_stand": stand, "ruht": ruht}


def liste(konto: dict, heute: date | None = None) -> dict:
    """Die Anrufliste: heute (fällig oder neu), spaeter (Wiedervorlage in der Zukunft), erledigt (Termin, kein Interesse, gesperrt).

    Jeder Eintrag ist der Fund mit seinen Kontakten, dazu nummer, wen, versuche, letzter (Anruf) und kontakt_alt (älter als 90 Tage).
    """
    heute = heute or datetime.now(ORT).date()
    alle_anrufe, gesperrt = anrufe(konto), {s["schluessel"] for s in gesperrte(konto)}
    teile: dict[str, list[dict]] = {"heute": [], "spaeter": [], "erledigt": []}
    for fund in funde.liste(konto):
        if fund["auf_liste_seit"] is None:
            continue
        eigene = [a for a in alle_anrufe if a["fund_id"] == fund["id"]]
        nummer, wen = beste_nummer(fund)
        geprueft = fund["kontakt_geprueft_am"]
        eintrag = {**fund, "nummer": nummer, "wen": wen, "versuche": len(eigene), "letzter": eigene[0] if eigene else None, "anrufe": eigene[:5],
                   "kontakt_alt": bool(geprueft and (heute - geprueft.astimezone(ORT).date()).days > KONTAKT_PRUEFEN_TAGE)}
        if fund["anruf_stand"] or fund["schluessel"] in gesperrt:
            teile["erledigt"].append({**eintrag, "anruf_stand": fund["anruf_stand"] or "gesperrt"})
        elif fund["wiedervorlage"] and fund["wiedervorlage"] > heute:
            teile["spaeter"].append(eintrag)
        else:
            teile["heute"].append(eintrag)
    teile["heute"].sort(key=lambda e: (e["wiedervorlage"] is None, e["wiedervorlage"] or heute))        # Fällige vor Neuen, Älteste zuerst
    teile["spaeter"].sort(key=lambda e: e["wiedervorlage"])
    return teile
