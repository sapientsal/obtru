"""Regel 2: Module sprechen nur über die Tür (tuer.py) miteinander.

Ein Modul ist ein Ordner direkt unter server/, bei werkzeuge/ und branchen/
zusätzlich jeder Unterordner. Werkzeuge greifen nie in andere Werkzeuge.
"""

import ast
from pathlib import Path

from pruefung.befund import FEHLER, Befund, dateien

SAMMELORDNER = {"werkzeuge", "branchen"}
TUER = "tuer"


def zerlege(wurzel: Path, teile: list[str]) -> tuple[str, list[str]]:
    """Teilt einen Pfad unterhalb von server/ in (Modul, Rest)."""
    server = wurzel / "server"
    if not teile:
        return "", []
    if teile[0] in SAMMELORDNER and len(teile) > 1 and (server / teile[0] / teile[1]).is_dir():
        return f"{teile[0]}/{teile[1]}", teile[2:]
    if (server / teile[0]).is_dir():
        return teile[0], teile[1:]
    return "", teile


def importziele(baum: ast.AST, paket: list[str]) -> list[tuple[int, str]]:
    """Alle Importe als (Zeile, voller Name). Relative Importe werden aufgelöst."""
    ziele: list[tuple[int, str]] = []
    for knoten in ast.walk(baum):
        if isinstance(knoten, ast.Import):
            ziele += [(knoten.lineno, alias.name) for alias in knoten.names]
        elif isinstance(knoten, ast.ImportFrom):
            basis = knoten.module or ""
            if knoten.level:
                oben = paket[: len(paket) - (knoten.level - 1)]
                basis = ".".join(oben + ([basis] if basis else []))
            ziele += [(knoten.lineno, f"{basis}.{alias.name}") for alias in knoten.names]
    return ziele


def verstoss(quelle: str, ziel: str, rest: list[str]) -> str | None:
    if ziel == quelle:
        return None
    if ziel == "":
        return None if quelle == "" else "Module greifen nicht in den Einstieg des Servers"
    if quelle.startswith("werkzeuge/") and ziel.startswith("werkzeuge/"):
        return f"Werkzeug greift in das Werkzeug '{ziel}'"
    if rest[:1] != [TUER]:
        return f"greift an der Tür vorbei in das Modul '{ziel}' (erlaubt: server.{ziel.replace('/', '.')}.{TUER})"
    return None


def pruefe(wurzel: Path) -> list[Befund]:
    befunde: list[Befund] = []
    server = wurzel / "server"
    if not server.is_dir():
        return befunde
    for pfad in dateien(server, {".py"}):
        relativ = pfad.relative_to(wurzel)
        paket = list(relativ.parts[:-1])
        quelle, _ = zerlege(wurzel, paket[1:])
        try:
            baum = ast.parse(pfad.read_text(encoding="utf-8"))
        except SyntaxError as fehler:
            befunde.append(Befund("modulgrenzen", FEHLER, relativ.as_posix(),
                                  f"Datei ist nicht lesbar: {fehler.msg}"))
            continue
        for zeile, name in importziele(baum, paket):
            teile = name.split(".")
            if teile[0] != "server":
                continue
            ziel, rest = zerlege(wurzel, teile[1:])
            grund = verstoss(quelle, ziel, rest)
            if grund:
                befunde.append(Befund("modulgrenzen", FEHLER,
                                      f"{relativ.as_posix()}:{zeile}", grund))
    return befunde
