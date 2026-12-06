"""Die Tür des Sprach-Dienstes."""

from server.sprache.anweisung import baue as baue_anweisung
from server.sprache.aussprache import lerne as lerne_aussprache
from server.sprache.wege import router
from server.sprache.wege_saetze import router as saetze_router

router.include_router(saetze_router)

__all__ = ["baue_anweisung", "lerne_aussprache", "router"]
