"""Vorschläge zum Aufräumen des Gedächtnisses: anlegen, zeigen, entscheiden (Entscheidung 037, Baustein 5).

Das nächtliche Prüfen (pruefen.py) ändert nichts selbst. Es legt hier Vorschläge an, und erst die Person entscheidet:
stimmt noch oder gilt nicht mehr, zusammenführen oder getrennt lassen, welcher von zwei widersprüchlichen Einträgen
bleibt. Persönliches entscheidet die Person, Firmenwissen die Leitung. Was sich dabei ändert, bleibt unter „Früher“
sichtbar und lässt sich zurückholen. Ein abgelehnter Vorschlag kommt nicht wieder.
"""

from datetime import date
from uuid import UUID

from server.gedaechtnis import ablage
from server.kern.tuer import firmen_verbindung

ARTEN = ("veraltet", "abgelaufen", "doppelt", "widerspruch")
ANTWORTEN = {"veraltet": ("stimmt", "vorbei"), "abgelaufen": ("stimmt", "vorbei"), "doppelt": ("zusammen", "lassen"),
             "widerspruch": ("erstes", "zweites", "lassen")}
HOECHSTENS_OFFEN = 20             # je Person; mehr Vorschläge auf einmal liest niemand
QUELLE = "Beim Aufräumen zusammengeführt"


def schluessel(art: str, eintrag_ids: list[UUID], zusatz: str = "") -> str:
    """Woran ein Vorschlag wiedererkannt wird: Art, die Einträge (Reihenfolge egal) und bei „veraltet“ das Datum der letzten Bestätigung."""
    return f"{art}:{','.join(sorted(str(n) for n in eintrag_ids))}" + (f":{zusatz}" if zusatz else "")


def schlage_vor(konto: dict, bereich: str, art: str, eintrag_ids: list[UUID], vorschlag: str = "", grund: str = "", zusatz: str = "") -> bool:
    """Legt einen Vorschlag an. False, wenn es ihn schon gibt (auch erledigt oder abgelehnt) oder schon genug offen sind."""
    if art not in ARTEN or bereich not in ("ich", "firma") or not 1 <= len(eintrag_ids) <= 4:
        raise ValueError("Diesen Vorschlag gibt es nicht")
    eigner = konto["id"] if bereich == "ich" else None
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        offen = verbindung.execute("SELECT count(*) AS n FROM gedaechtnis_aufraeumen WHERE status = 'offen' AND konto_id IS NOT DISTINCT FROM %s",
                                   (eigner,)).fetchone()["n"]
        if offen >= HOECHSTENS_OFFEN:
            return False
        return verbindung.execute(
            "INSERT INTO gedaechtnis_aufraeumen (firma_id, konto_id, bereich, art, eintrag_ids, vorschlag, grund, schluessel) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (firma_id, schluessel) DO NOTHING",
            (konto["firma_id"], eigner, bereich, art, eintrag_ids, " ".join(vorschlag.split())[:600], " ".join(grund.split())[:300],
             schluessel(art, eintrag_ids, zusatz))).rowcount == 1


def offene(konto: dict) -> list[dict]:
    """Die offenen Vorschläge, über die dieses Konto entscheiden darf, mit den Einträgen im Wortlaut, die ältesten zuerst.
    Was sich inzwischen erledigt hat (Eintrag geändert, beendet, vergessen oder frisch bestätigt), fällt dabei weg."""
    leitung = ablage.ist_leitung(konto)
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "UPDATE gedaechtnis_aufraeumen a SET status = 'erledigt', entschieden_am = now() WHERE a.status = 'offen' AND ("
            "(SELECT count(*) FROM gedaechtnis g WHERE g.id = ANY(a.eintrag_ids) AND g.galt_bis IS NULL) < cardinality(a.eintrag_ids) "
            "OR (a.art IN ('veraltet', 'abgelaufen') AND EXISTS (SELECT 1 FROM gedaechtnis g WHERE g.id = ANY(a.eintrag_ids) AND g.bestaetigt_am > a.erstellt_am)))")
        vorschlaege = verbindung.execute(
            "SELECT id, bereich, art, eintrag_ids, vorschlag, grund, erstellt_am, gefragt_am FROM gedaechtnis_aufraeumen WHERE status = 'offen' "
            "AND (konto_id = %s OR (bereich = 'firma' AND %s)) ORDER BY erstellt_am, id", (konto["id"], leitung)).fetchall()
        nummern = [n for v in vorschlaege for n in v["eintrag_ids"]]
        texte = {z["id"]: z for z in verbindung.execute(
            "SELECT id, art, text, gilt_seit, bestaetigt_am, quelle FROM gedaechtnis WHERE id = ANY(%s)", (nummern,)).fetchall()} if nummern else {}
    return [{**v, "eintraege": [texte[n] for n in v["eintrag_ids"]]} for v in vorschlaege]


def markiere_gefragt(konto: dict, nummern: list[UUID], heute: date) -> None:
    """Hält fest, dass Obtru heute im Briefing nach diesen Vorschlägen gefragt hat."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE gedaechtnis_aufraeumen SET gefragt_am = %s WHERE id = ANY(%s) AND status = 'offen'", (heute, nummern))


def entscheide(konto: dict, nummer: UUID, antwort: str) -> str | None:
    """Die Person entscheidet über einen Vorschlag. Gibt zurück, was geschah (bestaetigt, beendet, zusammengefuehrt,
    gelassen), oder None, wenn es den Vorschlag nicht gibt, die Antwort nicht passt oder das Konto das nicht darf."""
    vorschlag = next((v for v in offene(konto) if v["id"] == nummer), None)
    if vorschlag is None or antwort not in ANTWORTEN[vorschlag["art"]]:
        return None
    ids = vorschlag["eintrag_ids"]
    if antwort == "stimmt":
        geschehen = "bestaetigt" if all(ablage.bestaetige(konto, n) for n in ids) else None
    elif antwort == "vorbei":
        geschehen = "beendet" if all(ablage.beende(konto, n) for n in ids) else None
    elif antwort == "zusammen":
        geschehen = "zusammengefuehrt" if vorschlag["vorschlag"] and ablage.fuehre_zusammen(konto, ids, vorschlag["vorschlag"], QUELLE) else None
    elif antwort in ("erstes", "zweites"):
        bleibt = ids[0] if antwort == "erstes" else ids[-1]
        geschehen = "beendet" if all(ablage.beende(konto, n) for n in ids if n != bleibt) and ablage.bestaetige(konto, bleibt) else None
    else:
        geschehen = "gelassen"
    if geschehen is None:
        return None
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE gedaechtnis_aufraeumen SET status = %s, entschieden_am = now() WHERE id = %s",
                           ("abgelehnt" if geschehen == "gelassen" else "angenommen", nummer))
    return geschehen


def frage(vorschlag: dict) -> str:
    """Der Vorschlag als ein Satz, wie Obtru ihn morgens fragt."""
    texte = [e["text"] for e in vorschlag["eintraege"]]
    if vorschlag["art"] in ("veraltet", "abgelaufen"):
        seit = vorschlag["eintraege"][0]["bestaetigt_am"].astimezone(ablage.ORT).strftime("%d.%m.%Y")
        return f"Stimmt noch: „{texte[0]}“? (zuletzt bestätigt am {seit})" if vorschlag["art"] == "veraltet" else f"Gilt noch: „{texte[0]}“? {vorschlag['grund']}".strip()
    if vorschlag["art"] == "doppelt":
        return f"Das steht doppelt im Gedächtnis: „{texte[0]}“ und „{texte[1]}“. Zusammenführen zu „{vorschlag['vorschlag']}“?"
    return f"Das passt nicht zusammen: „{texte[0]}“ und „{texte[-1]}“. Was gilt?"
