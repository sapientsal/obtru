async def sammle(strom) -> list:
    return [stueck async for stueck in strom]
