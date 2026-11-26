"""Regel 1: Ab 300 Zeilen Hinweis, ab 600 Ablehnung. Testdateien ausgenommen."""

from pathlib import Path

from pruefung.befund import FEHLER, HINWEIS, Befund, dateien

RICHTWERT = 300
OBERGRENZE = 600
ENDUNGEN = {".py", ".ts", ".tsx", ".js", ".jsx", ".css", ".sql", ".html", ".sh"}


def ist_testdatei(relativ: Path) -> bool:
    name = relativ.name
    return (
        relativ.parts[0] == "tests"
        or name.startswith("test_")
        or ".test." in name
        or ".spec." in name
    )


def pruefe(wurzel: Path, ausnahmen: dict[str, str]) -> list[Befund]:
    befunde: list[Befund] = []
    for pfad in dateien(wurzel, ENDUNGEN):
        relativ = pfad.relative_to(wurzel)
        if ist_testdatei(relativ):
            continue
        zeilen = len(pfad.read_text(encoding="utf-8", errors="replace").splitlines())
        ort = relativ.as_posix()
        if zeilen >= OBERGRENZE and ort not in ausnahmen:
            befunde.append(Befund("dateilaenge", FEHLER, ort,
                                  f"{zeilen} Zeilen, Obergrenze ist {OBERGRENZE}. Datei teilen."))
        elif zeilen >= RICHTWERT:
            zusatz = " (Ausnahme eingetragen)" if ort in ausnahmen else ""
            befunde.append(Befund("dateilaenge", HINWEIS, ort,
                                  f"{zeilen} Zeilen, Richtwert ist {RICHTWERT}{zusatz}"))
    return befunde
