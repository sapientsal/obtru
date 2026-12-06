from server.werkzeuge.mail import tuer


def test_tuer_stellt_das_werkzeug_bereit():
    assert tuer.WERKZEUG.name == "mail_senden"
