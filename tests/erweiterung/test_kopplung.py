from server.erweiterung import kopplung


def test_code_gilt_einmal_und_nur_kurz():
    konto = {"id": "k1", "firma_id": "f1", "name": "geht nicht mit"}
    code = kopplung.neuer_code(konto, jetzt=1000.0)
    assert kopplung.loese_ein("erfunden", 1001.0) is None
    assert kopplung.loese_ein(code, 1001.0) == {"id": "k1", "firma_id": "f1"} and kopplung.loese_ein(code, 1002.0) is None      # nur einmal
    alt = kopplung.neuer_code(konto, jetzt=1000.0)
    assert kopplung.loese_ein(alt, 1000.0 + kopplung.GILT_SEKUNDEN + 1) is None                                                  # abgelaufen
    kopplung.neuer_code(konto, jetzt=1000.0)
    kopplung.neuer_code(konto, jetzt=5000.0)
    assert len(kopplung._codes) == 1 and code not in str(kopplung._codes)                                                         # Altes fällt weg, kein Klartext
    kopplung._codes.clear()
