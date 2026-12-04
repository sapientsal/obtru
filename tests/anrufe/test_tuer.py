from server.anrufe import tuer
from server.app import app


def test_tuer_stellt_das_noetige_bereit():
    assert set(tuer.__all__) == {"router", "werte_aus"} and all(hasattr(tuer, name) for name in tuer.__all__)
    assert {"/anrufe", "/anrufe/{anruf_id}", "/anrufe/{anruf_id}/nochmal", "/anrufe/probe"} <= {weg.path for weg in app.routes}
