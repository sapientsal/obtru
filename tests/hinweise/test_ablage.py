import uuid
from datetime import date

from server.hinweise import ablage
from server.kern import datenbank

TAG = date(2026, 11, 26)
ZWEI = [{"art": "wartet", "titel": " Zusage  wartet seit 9 Tagen ", "text": "Du wolltest bei WOBCOM nachfassen."},
        {"art": "erfunden", "titel": "Fokus", "text": "Drei neue Ideen diese Woche."}, {"art": "wartet", "titel": " ", "text": "leer"}]


def test_hinweise_gehoeren_der_person_und_werden_taeglich_ersetzt(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    assert ablage.ersetze(chef, TAG, ZWEI) == 2
    erste, zweite = ablage.liste(chef)
    assert (erste["titel"], erste["art"], zweite["art"]) == ("Zusage wartet seit 9 Tagen", "wartet", "sonstiges")
    assert ablage.liste(mitarbeiter) == [] and ablage.liste(personen["sued_inhaber"]) == []
    assert ablage.als_text(chef).startswith("- Zusage wartet seit 9 Tagen: Du wolltest bei WOBCOM nachfassen.")
    assert not ablage.raeume_weg(mitarbeiter, erste["id"]) and not ablage.raeume_weg(chef, uuid.uuid4())
    assert ablage.raeume_weg(chef, erste["id"]) and not ablage.raeume_weg(chef, erste["id"])
    assert [h["titel"] for h in ablage.liste(chef)] == ["Fokus"] and ablage.weggeraeumte(chef) == ["Zusage wartet seit 9 Tagen"]
    assert ablage.ersetze(chef, date(2026, 11, 27), [{"art": "fokus", "titel": "Neu", "text": "Neuer Tag."}]) == 1
    assert [h["titel"] for h in ablage.liste(chef)] == ["Neu"]                  # die offenen von gestern sind ersetzt
    assert ablage.weggeraeumte(chef) == ["Zusage wartet seit 9 Tagen"]          # Weggeräumtes bleibt gemerkt
    assert ablage.ersetze(chef, date(2026, 11, 28), []) == 0 and ablage.liste(chef) == []


def test_hoechstens_vier_und_altes_weggeraeumtes_verschwindet(personen):
    chef = personen["nord_inhaber"]
    viele = [{"art": "sonstiges", "titel": f"Hinweis {nr}", "text": "x"} for nr in range(7)]
    assert ablage.ersetze(chef, TAG, viele) == 4
    ablage.raeume_weg(chef, ablage.liste(chef)[0]["id"])
    with datenbank.system_verbindung() as verbindung:
        verbindung.execute("UPDATE hinweise SET erstellt_am = now() - interval '20 days' WHERE status = 'weg'")
    ablage.ersetze(chef, TAG, [])
    assert ablage.weggeraeumte(chef) == []
