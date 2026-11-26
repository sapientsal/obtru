"""Die Lage: was der Assistent im Sprach-Test über die Person weiß."""

from server.kern.tuer import firmen_verbindung

MAX_ZEICHEN = 6000


def lies(konto: dict) -> str:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute("SELECT text FROM sprach_lage WHERE konto_id = %s", (konto["id"],)).fetchone()
    return zeile["text"] if zeile else ""


def loesche(konto: dict) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("DELETE FROM sprach_lage WHERE konto_id = %s", (konto["id"],))


def speichere(konto: dict, text: str) -> None:
    if len(text) > MAX_ZEICHEN:
        raise ValueError(f"Die Lage darf höchstens {MAX_ZEICHEN} Zeichen haben")
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "INSERT INTO sprach_lage (konto_id, firma_id, text) VALUES (%s, %s, %s) "
            "ON CONFLICT (konto_id) DO UPDATE SET text = EXCLUDED.text, geaendert_am = now()",
            (konto["id"], konto["firma_id"], text),
        )
