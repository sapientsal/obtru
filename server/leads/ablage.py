"""Produktprofil und Recherche-Aufträge speichern und lesen. Das Profil gehört der Firma, Aufträge sieht nur, wer sie gab."""

from uuid import UUID

from psycopg.types.json import Jsonb

from server.kern.tuer import firmen_verbindung

SPALTEN = "id, frage, auftrag, plan, hinweise, stufe, status, erstellt_am, bestaetigt_am"
PROFILFELDER = {"angebot": 600, "zielkunden": 600, "gebiet": 300, "ausschluesse": 600}


def profil(konto: dict) -> dict:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute("SELECT angebot, zielkunden, gebiet, ausschluesse, geaendert_am FROM lead_profile WHERE firma_id = %s",
                                   (konto["firma_id"],)).fetchone()
    return zeile or {"angebot": "", "zielkunden": "", "gebiet": "", "ausschluesse": "", "geaendert_am": None}


def setze_profil(konto: dict, felder: dict, nur_leere: bool = False) -> dict:
    """Ändert das Profil der Firma. nur_leere: füllt nur, was noch leer ist (so ergänzt Obtru aus dem Gespräch, ohne zu überschreiben)."""
    jetzt = profil(konto)
    neu = {feld: " ".join(str(felder[feld]).split())[:laenge] for feld, laenge in PROFILFELDER.items()
           if feld in felder and not (nur_leere and (jetzt[feld] or not str(felder[feld]).strip()))}
    if not neu:
        return jetzt
    werte = {feld: neu.get(feld, jetzt[feld]) for feld in PROFILFELDER}
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "INSERT INTO lead_profile (firma_id, angebot, zielkunden, gebiet, ausschluesse, geaendert_von) "
            "VALUES (%(firma)s, %(angebot)s, %(zielkunden)s, %(gebiet)s, %(ausschluesse)s, %(konto)s) ON CONFLICT (firma_id) DO UPDATE SET "
            "angebot = EXCLUDED.angebot, zielkunden = EXCLUDED.zielkunden, gebiet = EXCLUDED.gebiet, ausschluesse = EXCLUDED.ausschluesse, "
            "geaendert_von = EXCLUDED.geaendert_von, geaendert_am = now()", {**werte, "firma": konto["firma_id"], "konto": konto["id"]})
    return profil(konto)


def lege_an(konto: dict, frage: str, auftrag: dict, plan: dict, hinweise: list[str]) -> dict:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            f"INSERT INTO lead_auftraege (firma_id, konto_id, frage, auftrag, plan, hinweise) VALUES (%s, %s, %s, %s, %s, %s) RETURNING {SPALTEN}",
            (konto["firma_id"], konto["id"], frage[:2000] or "Recherche", Jsonb(auftrag), Jsonb(plan), Jsonb(hinweise))).fetchone()


def hole(konto: dict, auftrag_id: UUID) -> dict | None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(f"SELECT {SPALTEN} FROM lead_auftraege WHERE id = %s AND konto_id = %s", (auftrag_id, konto["id"])).fetchone()


def liste(konto: dict, hoechstens: int = 30) -> list[dict]:
    """Die eigenen Aufträge, neueste zuerst. Verworfene bleiben weg."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(f"SELECT {SPALTEN} FROM lead_auftraege WHERE konto_id = %s AND status <> 'verworfen' "
                                  "ORDER BY erstellt_am DESC LIMIT %s", (konto["id"], hoechstens)).fetchall()


def letzter_entwurf(konto: dict) -> dict | None:
    """Der jüngste Auftrag, der noch auf das Ja wartet."""
    return next((a for a in liste(konto) if a["status"] == "entwurf"), None)


def bestaetige(konto: dict, auftrag_id: UUID, stufe: str) -> dict | None:
    """Das Ja der Person: Aus dem Entwurf wird ein bestätigter Auftrag in der gewählten Stufe. None, wenn er nicht (mehr) wartet."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(f"UPDATE lead_auftraege SET status = 'bestaetigt', stufe = %s, bestaetigt_am = now() "
                                  f"WHERE id = %s AND konto_id = %s AND status = 'entwurf' RETURNING {SPALTEN}",
                                  (stufe, auftrag_id, konto["id"])).fetchone()


def verwirf(konto: dict, auftrag_id: UUID) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("UPDATE lead_auftraege SET status = 'verworfen' WHERE id = %s AND konto_id = %s AND status IN "
                                  "('entwurf', 'bestaetigt')", (auftrag_id, konto["id"])).rowcount == 1
