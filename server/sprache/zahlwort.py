"""Zahlen als gesprochene deutsche Wörter: 27800 → „siebenundzwanzigtausendachthundert“.

Die Stimme (ElevenLabs Flash) schreibt Zahlen nicht selbst aus und liest sie dann oft falsch. Darum macht Obtru das
vorher, mit festen Regeln. Gesprochen wird, wie man es im Geschäft sagt: „hundertfünfzig“ statt „einhundertfünfzig“,
Jahre wie „neunzehnhundertachtundneunzig“.
"""

EINER = ("null", "eins", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht", "neun", "zehn", "elf", "zwölf",
         "dreizehn", "vierzehn", "fünfzehn", "sechzehn", "siebzehn", "achtzehn", "neunzehn")
ZEHNER = ("", "", "zwanzig", "dreißig", "vierzig", "fünfzig", "sechzig", "siebzig", "achtzig", "neunzig")
MONATE = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember")
ORDNUNG = {1: "ers", 3: "drit", 7: "sieb", 8: "ach"}


def _unter_hundert(n: int, am_ende: bool) -> str:
    if n == 0:
        return ""
    if n == 1:
        return "eins" if am_ende else "ein"
    if n < 20:
        return EINER[n]
    zehner, einer = divmod(n, 10)
    return (("ein" if einer == 1 else EINER[einer]) + "und" if einer else "") + ZEHNER[zehner]


def _unter_tausend(n: int, am_ende: bool) -> str:
    hunderter, rest = divmod(n, 100)
    vorn = ("hundert" if hunderter == 1 else EINER[hunderter] + "hundert") if hunderter else ""
    return vorn + _unter_hundert(rest, am_ende)


def zahl(n: int) -> str:
    """Eine ganze Zahl als Wort, bis unter eine Milliarde; größere bleiben Ziffern."""
    if n < 0:
        return "minus " + zahl(-n)
    if n == 0:
        return "null"
    if n >= 1_000_000_000:
        return str(n)
    millionen, rest = divmod(n, 1_000_000)
    tausend, einer = divmod(rest, 1000)
    teile = []
    if millionen:
        teile.append("eine Million" if millionen == 1 else f"{_unter_tausend(millionen, False)} Millionen")
    hinten = ("tausend" if tausend == 1 else _unter_tausend(tausend, False) + "tausend") if tausend else ""
    hinten += _unter_tausend(einer, True)
    if hinten:
        teile.append(hinten)
    return " ".join(teile)


def jahr(n: int) -> str:
    """1998 → „neunzehnhundertachtundneunzig“, 2025 → „zweitausendfünfundzwanzig“."""
    if 1100 <= n <= 1999:
        hundert, rest = divmod(n, 100)
        return _unter_hundert(hundert, False) + "hundert" + _unter_hundert(rest, True)
    return zahl(n)


def ordnungszahl(n: int, gebeugt: bool = False) -> str:
    """3 → „dritter“ (gebeugt: „dritten“, etwa nach „am“). 29 → „neunundzwanzigster“."""
    stamm = ORDNUNG.get(n) or (zahl(n) + ("s" if n >= 20 else ""))
    return stamm + ("ten" if gebeugt else "ter")


def ziffern(text: str) -> str:
    """Eine Ziffernfolge einzeln, etwa für Telefonnummern: „0170“ → „null eins sieben null“."""
    return " ".join(EINER[int(z)] for z in text if z.isdigit())


def monat(n: int) -> str:
    return MONATE[n - 1] if 1 <= n <= 12 else str(n)
