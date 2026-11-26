"""Nachgebaute Anbieter für die Tests des Gesprächsablaufs."""

import asyncio

from server.anbieter.tuer import Zuhoerereignis


class Uhr:
    def __init__(self):
        self.zeit = 100.0

    def __call__(self):
        return self.zeit


class FalscherZuhoerer:
    def __init__(self):
        self.schlange: asyncio.Queue = asyncio.Queue()
        self.ton = []
        self.verbunden = self.geschlossen = False

    async def verbinde(self):
        self.verbunden = True

    async def sende(self, ton):
        self.ton.append(ton)

    async def ereignisse(self):
        while (ereignis := await self.schlange.get()) is not None:
            yield ereignis

    async def schliesse(self):
        self.geschlossen = True
        self.schlange.put_nowait(None)

    def sag(self, art, text=""):
        self.schlange.put_nowait(Zuhoerereignis(art, text))


class FalscherDenker:
    name = "probe"

    def __init__(self, stuecke=("Guten Morgen. ", "Heute ist viel los."), uhr=None, dauer=0.0, fehler=None):
        self.stuecke, self.uhr, self.dauer, self.fehler = stuecke, uhr, dauer, fehler
        self.aufrufe = []
        self.gewaermt = 0

    async def waerme(self):
        self.gewaermt += 1

    async def antworte(self, anweisung, verlauf):
        self.aufrufe.append((anweisung, list(verlauf)))
        if self.fehler:
            raise self.fehler
        for stueck in self.stuecke:
            if self.uhr:
                self.uhr.zeit += self.dauer
            await asyncio.sleep(0)
            yield stueck


class FalscherSprecher:
    name = "probe"
    abtastrate = 24000

    def __init__(self, uhr=None, dauer=0.0, haengt=None):
        self.uhr, self.dauer, self.haengt = uhr, dauer, haengt
        self.saetze = []

    async def sprich(self, stuecke):
        from server.anbieter.saetze import in_saetze

        async for text in in_saetze(stuecke):
            self.saetze.append(text)
            if self.uhr:
                self.uhr.zeit += self.dauer
            yield f"<{text}>".encode()
            if self.haengt is not None:
                await self.haengt.wait()
