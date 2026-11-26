from pathlib import Path


def schreibe(wurzel: Path, pfad: str, inhalt: str = "") -> Path:
    datei = wurzel / pfad
    datei.parent.mkdir(parents=True, exist_ok=True)
    datei.write_text(inhalt, encoding="utf-8")
    return datei


def texte(befunde) -> str:
    return "\n".join(befund.zeile() for befund in befunde)
