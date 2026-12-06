"""Regel 4: Jede Python-Datei unter server/ und pruefung/ hat einen Test.

server/kern/konten.py  ->  tests/kern/test_konten.py
pruefung/befund.py     ->  tests/pruefung/test_befund.py
"""

import ast
from pathlib import Path

from pruefung.befund import FEHLER, Befund, dateien

GEPRUEFTE_ORDNER = ("server", "pruefung")


def ist_leer(pfad: Path) -> bool:
    """Wahr, wenn die Datei höchstens Kommentare und einen Beschreibungstext hat."""
    baum = ast.parse(pfad.read_text(encoding="utf-8"))
    return all(
        isinstance(knoten, ast.Expr) and isinstance(knoten.value, ast.Constant)
        for knoten in baum.body
    )


def testpfad(wurzel: Path, relativ: Path) -> Path:
    teile = relativ.parts
    unterordner = teile[1:-1] if teile[0] == "server" else teile[:-1]
    return wurzel.joinpath("tests", *unterordner, f"test_{relativ.name}")


def pruefe(wurzel: Path) -> list[Befund]:
    befunde: list[Befund] = []
    for ordner in GEPRUEFTE_ORDNER:
        if not (wurzel / ordner).is_dir():
            continue
        for pfad in dateien(wurzel / ordner, {".py"}):
            relativ = pfad.relative_to(wurzel)
            try:
                if pfad.name == "__init__.py" and ist_leer(pfad):
                    continue
            except SyntaxError:
                continue
            test = testpfad(wurzel, relativ)
            ort = relativ.as_posix()
            erwartet = test.relative_to(wurzel).as_posix()
            if not test.exists():
                befunde.append(Befund("tests", FEHLER, ort, f"Test fehlt, erwartet: {erwartet}"))
            elif "def test_" not in test.read_text(encoding="utf-8"):
                befunde.append(Befund("tests", FEHLER, ort, f"{erwartet} enthält keinen Test"))
    return befunde
