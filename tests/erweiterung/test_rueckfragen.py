import asyncio
from uuid import uuid4

import pytest

from server.erweiterung import rueckfragen


async def test_fragen_und_antworten():
    ich, anderer = {"id": uuid4()}, {"id": uuid4()}
    assert rueckfragen.offene(ich) is None and not rueckfragen.antworte(ich, "ja")
    wartet = asyncio.create_task(rueckfragen.stelle(ich, "ja", "Soll ich  auf „Suchen“ klicken?", "airbnb.de"))
    await asyncio.sleep(0)
    offen = rueckfragen.offene(ich)
    assert offen["text"] == "Soll ich auf „Suchen“ klicken?" and offen["art"] == "ja" and offen["bereich"] == "airbnb.de" and "wartet" not in offen
    assert not rueckfragen.antworte(anderer, "ja") and not rueckfragen.antworte(ich, "ja", "falsche-nummer") and not rueckfragen.antworte(ich, "vielleicht")
    assert rueckfragen.antworte(ich, "ja", offen["id"]) and await wartet == "ja" and rueckfragen.offene(ich) is None
    wartet = asyncio.create_task(rueckfragen.stelle(ich, "text", "Für welches Datum?"))
    await asyncio.sleep(0)
    assert rueckfragen.antworte(ich, "  für den   12. Dezember ") and await wartet == "für den 12. Dezember"


async def test_niemand_antwortet_und_neue_frage_loest_alte_ab():
    ich = {"id": uuid4()}
    assert await rueckfragen.stelle(ich, "ja", "Soll ich?", frist=0.02) is None and rueckfragen.offene(ich) is None
    erste = asyncio.create_task(rueckfragen.stelle(ich, "ja", "Erste?"))
    await asyncio.sleep(0)
    zweite = asyncio.create_task(rueckfragen.stelle(ich, "uebergabe", "Bitte melde dich an."))
    await asyncio.sleep(0)
    assert await erste is None and rueckfragen.offene(ich)["text"] == "Bitte melde dich an."
    assert rueckfragen.antworte(ich, "ja") and await zweite == "ja"
    with pytest.raises(ValueError):
        await rueckfragen.stelle(ich, "quatsch", "x")
