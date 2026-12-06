"""Die Tür des Bereichs Vertrieb."""

from server.vertrieb.erfassen import erfasse
from server.vertrieb.wege import router

__all__ = ["erfasse", "router"]
