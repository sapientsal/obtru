"""Was das Programm selbst aus dem Gehörten schließt, bevor der Gesprächskopf antwortet.

Zwei Dinge haben in echten Gesprächen gestört (Auswertung vom 02.12.2026):
- „Stopp“ sollte heißen: hör auf zu reden. Der Gesprächskopf machte daraus „Ich halte die Agenten an.“
- Halbe Sätze („Ich“, „Und in der Regel,“) wurden beantwortet, obwohl die Person noch sprach.
Beides entscheidet jetzt das Programm: Ein bloßes Stopp macht still, und nach einem halben Satz wartet Obtru kurz.
"""

import re

GEDULD_SEKUNDEN = 1.6             # so lange wartet Obtru nach einem halben Satz, ob noch etwas kommt
RUHE = re.compile(r"^\W*(?:(?:okay|ok|ja|nein|bitte|danke|jetzt|mal|obtru)\W+)*(?:stop+|stopp+|halt|ruhe|sei still|sei ruhig|genug|es reicht|reicht|"
                  r"hör auf|aufhören|schon gut|lass gut sein)(?:\W+(?:bitte|jetzt|mal|danke|obtru))*\W*$", re.IGNORECASE)
# Einzelne Wörter, die für sich schon eine Antwort sind.
GANZ = {"ja", "nein", "nee", "doch", "okay", "ok", "danke", "bitte", "hallo", "moin", "hi", "hey", "genau", "richtig", "stimmt", "weiter", "gerne", "gern",
        "klar", "passt", "tschüss", "ciao", "servus", "nochmal", "wiederholen", "morgen", "heute", "später", "abbrechen", "egal", "nichts", "alles",
        "eins", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht", "neun", "zehn", "schnell", "gründlich", "beides", "keins"}
# Wörter, nach denen ein Satz nicht zu Ende ist.
OFFEN = {"und", "oder", "aber", "dass", "weil", "wenn", "ob", "also", "denn", "sondern", "ich", "du", "wir", "kannst", "kann", "könntest", "würde",
         "wäre", "ist", "sind", "hat", "habe", "der", "die", "das", "den", "dem", "ein", "eine", "einen", "mit", "für", "von", "zu", "zum", "zur",
         "in", "im", "an", "am", "auf", "bei", "nach", "über", "um", "mein", "meine", "meinen", "dein", "deine", "wie", "was", "wo", "wann", "warum",
         "regel", "noch", "auch", "mal", "eigentlich"}
_WORT = re.compile(r"[A-Za-zÄÖÜäöüß0-9]+")


def ist_ruhe(text: str) -> bool:
    """Ob die Person nur will, dass Obtru aufhört zu reden („Stopp“, „Halt“, „Okay, reicht“)."""
    return bool(RUHE.match(text.strip())) and len(_WORT.findall(text)) <= 5


def unvollstaendig(text: str) -> bool:
    """Ob das Gehörte wie ein angefangener Satz aussieht: ein einzelnes Wort, das keine Antwort ist, ein Komma am Ende,
    oder ein letztes Wort, nach dem ein Satz weitergeht. Eine Frage oder ein Satz mit Punkt gilt als fertig."""
    text = text.strip()
    woerter = [wort.lower() for wort in _WORT.findall(text)]
    if not woerter or ist_ruhe(text) or text.endswith(("?", "!")):
        return False
    if text.endswith((",", "…", "-", "–")):
        return True
    if len(woerter) == 1:
        return woerter[0] not in GANZ and not woerter[0].isdigit()
    return len(woerter) <= 6 and woerter[-1] in OFFEN and not text.endswith(".")
