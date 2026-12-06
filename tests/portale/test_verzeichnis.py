from server.portale import ablauf, verzeichnis


def test_portale_und_ihre_besonderheiten():
    assert set(verzeichnis.PORTALE) == {"accountable", "crm", "hubspot"}
    hubspot = verzeichnis.PORTALE["hubspot"]
    assert hubspot.vorschlag == "https://app.hubspot.com/login" and all("{nr}" in v for v in hubspot.vorlagen)
    assert ablauf.PORTALE is verzeichnis.PORTALE and ablauf.Portal is verzeichnis.Portal          # weiter auch über den Ablauf
