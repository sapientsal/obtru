from server.anbindungen import verzeichnis


def test_adapter_sind_eindeutig_und_beschrieben():
    assert len(verzeichnis.NACH_ID) == len(verzeichnis.ADAPTER)
    for adapter in verzeichnis.ADAPTER:
        assert adapter.name and adapter.beschreibung and adapter.bereich
        assert adapter.gebaut or not adapter.standard          # was nicht gebaut ist, ist nie von selbst an
