"""Die Tür der Mitteilungen. Bereiche melden Ereignisse über melde(konto, art, titel, text, ziel, kennung)."""

from server.mitteilungen.melden import melde
from server.mitteilungen.wege import router

__all__ = ["melde", "router"]
