"""Die Tür des Sprach-Dienstes."""

from server.sprache.wege import router
from server.sprache.wege_saetze import router as saetze_router

router.include_router(saetze_router)

__all__ = ["router"]
