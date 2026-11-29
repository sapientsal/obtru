from server.kontakte import quellen


def test_quellen_fragen_und_kaputte_ueberspringen():
    def kaputt(konto, name):
        raise RuntimeError("weg")

    quellen.registriere("Händler-Angebote", lambda konto, name: ["Sucht Opel."] if name == "König" else [],
                        lambda konto: [{"name": "König", "rolle": "Händler", "emails": []}])
    quellen.registriere("Vertrieb", kaputt, kaputt)
    assert quellen.zu({}, "König") == {"Händler-Angebote": ["Sucht Opel."]}
    assert quellen.zu({}, "Tim") == {}
    assert quellen.bekannte_namen({}) == [{"name": "König", "rolle": "Händler", "emails": [], "bereich": "Händler-Angebote"}]
    quellen.leere()
    assert quellen.zu({}, "König") == {}
