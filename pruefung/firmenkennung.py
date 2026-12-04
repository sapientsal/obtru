"""Regel 3: Jede Tabelle hat firma_id und eine Zeilen-Regel in PostgreSQL.

Tabellen werden nur in .sql-Dateien angelegt. Verlangt wird je Tabelle:
- Spalte firma_id mit NOT NULL (außer bei der Tabelle firmen)
- ENABLE und FORCE ROW LEVEL SECURITY
- eine POLICY, die bei allen außer firmen firma_id benutzt
"""

import re
from pathlib import Path

from pruefung.befund import FEHLER, Befund, dateien

FIRMENTABELLE = "firmen"
NAME = r'((?:[\w"]+\.)?[\w"]+)'
TABELLE = re.compile(rf"create\s+table\s+(?:if\s+not\s+exists\s+)?{NAME}\s*\(", re.I)
SCHUTZ = r"alter\s+table\s+(?:only\s+)?{name}\s+{art}\s+row\s+level\s+security"
REGEL = re.compile(rf"create\s+policy\s+[\w\"]+\s+on\s+{NAME}([^;]*);", re.I | re.S)
IM_CODE = re.compile(r"create\s+table|__tablename__", re.I)


def ohne_kommentare(sql: str) -> str:
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    return re.sub(r"--[^\n]*", " ", sql)


def sauber(name: str) -> str:
    return name.replace('"', "").split(".")[-1].lower()


def klammerinhalt(sql: str, start: int) -> str:
    """Text zwischen der Klammer bei start und der passenden schließenden."""
    tiefe = 0
    for stelle in range(start, len(sql)):
        if sql[stelle] == "(":
            tiefe += 1
        elif sql[stelle] == ")":
            tiefe -= 1
            if tiefe == 0:
                return sql[start + 1 : stelle]
    return sql[start + 1 :]


def spalten(inhalt: str) -> list[str]:
    """Teilt die Spaltenliste an den Kommas der obersten Ebene."""
    teile, tiefe, aktuell = [], 0, ""
    for zeichen in inhalt:
        tiefe += (zeichen == "(") - (zeichen == ")")
        if zeichen == "," and tiefe == 0:
            teile.append(aktuell.strip())
            aktuell = ""
        else:
            aktuell += zeichen
    return teile + [aktuell.strip()]


def hat_firmenspalte(inhalt: str) -> bool:
    for spalte in spalten(inhalt):
        if re.match(r'"?firma_id"?\s', spalte, re.I):
            return bool(re.search(r"not\s+null", spalte, re.I))
    return False


def pruefe(wurzel: Path, ausnahmen: dict[str, str]) -> list[Befund]:
    befunde: list[Befund] = []
    tabellen: dict[str, tuple[str, str]] = {}
    gesamt = ""
    for pfad in dateien(wurzel, {".sql"}):
        sql = ohne_kommentare(pfad.read_text(encoding="utf-8"))
        gesamt += sql + "\n"
        for treffer in TABELLE.finditer(sql):
            ort = pfad.relative_to(wurzel).as_posix()
            tabellen[sauber(treffer.group(1))] = (ort, klammerinhalt(sql, treffer.end() - 1))

    regeln: dict[str, str] = {}
    for treffer in REGEL.finditer(gesamt):
        regeln[sauber(treffer.group(1))] = regeln.get(sauber(treffer.group(1)), "") + treffer.group(2)

    def melde(ort: str, tabelle: str, text: str) -> None:
        befunde.append(Befund("firmenkennung", FEHLER, ort, f"Tabelle '{tabelle}': {text}"))

    for tabelle, (ort, inhalt) in sorted(tabellen.items()):
        if tabelle in ausnahmen:
            continue
        eigene = tabelle != FIRMENTABELLE
        if eigene and not hat_firmenspalte(inhalt):
            melde(ort, tabelle, "Spalte 'firma_id ... NOT NULL' fehlt")
        for art in ("enable", "force"):
            muster = SCHUTZ.format(name=rf'(?:[\w"]+\.)?"?{tabelle}"?', art=art)
            if not re.search(muster, gesamt, re.I):
                melde(ort, tabelle, f"'{art.upper()} ROW LEVEL SECURITY' fehlt")
        if tabelle not in regeln:
            melde(ort, tabelle, "Zeilen-Regel (CREATE POLICY) fehlt")
        elif eigene and "firma_id" not in regeln[tabelle].lower():
            melde(ort, tabelle, "Zeilen-Regel benutzt firma_id nicht")

    for pfad in dateien(wurzel / "server", {".py"}) if (wurzel / "server").is_dir() else []:
        if IM_CODE.search(pfad.read_text(encoding="utf-8")):
            befunde.append(Befund("firmenkennung", FEHLER, pfad.relative_to(wurzel).as_posix(),
                                  "Tabellen werden nur in .sql-Dateien angelegt, nicht im Python-Code"))
    return befunde
