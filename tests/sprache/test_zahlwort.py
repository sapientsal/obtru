from server.sprache import zahlwort


def test_zahlen_wie_man_sie_sagt():
    faelle = {0: "null", 1: "eins", 7: "sieben", 17: "siebzehn", 21: "einundzwanzig", 30: "dreißig", 101: "hunderteins",
              150: "hundertfünfzig", 495: "vierhundertfünfundneunzig", 1000: "tausend", 1001: "tausendeins",
              7500: "siebentausendfünfhundert", 13100: "dreizehntausendhundert", 21000: "einundzwanzigtausend",
              27800: "siebenundzwanzigtausendachthundert", 101000: "hunderteintausend",
              1_000_000: "eine Million", 2_500_000: "zwei Millionen fünfhunderttausend", -5: "minus fünf"}
    for zahl, wort in faelle.items():
        assert zahlwort.zahl(zahl) == wort, zahl
    assert zahlwort.zahl(2_000_000_000) == "2000000000"


def test_jahre_ordnungszahlen_ziffern_monate():
    assert zahlwort.jahr(1998) == "neunzehnhundertachtundneunzig" and zahlwort.jahr(2025) == "zweitausendfünfundzwanzig"
    assert [zahlwort.ordnungszahl(n) for n in (1, 2, 3, 7, 8, 19, 20, 29)] == [
        "erster", "zweiter", "dritter", "siebter", "achter", "neunzehnter", "zwanzigster", "neunundzwanzigster"]
    assert zahlwort.ordnungszahl(29, gebeugt=True) == "neunundzwanzigsten"
    assert zahlwort.ziffern("0170") == "null eins sieben null" and zahlwort.monat(11) == "November" and zahlwort.monat(13) == "13"
