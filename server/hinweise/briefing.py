"""Der Teil der Hinweise im Briefing: was Obtru heute aufgefallen ist."""

from server.briefing.tuer import Teil
from server.hinweise.ablage import liste


def briefing(konto: dict) -> Teil | None:
    hinweise = liste(konto)
    if not hinweise:
        return None
    return Teil([f"Mir ist aufgefallen: {h['text']}" for h in hinweise[:2]], {"aufgefallen": [{"titel": h["titel"], "text": h["text"]} for h in hinweise]})
