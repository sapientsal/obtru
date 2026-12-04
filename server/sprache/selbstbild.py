"""Das Selbstbild: was Obtru für diese Person gerade wirklich kann und was nicht.

In echten Gesprächen hat Obtru über sich selbst geraten („ich laufe lokal im Code“, „dafür müsste der Code erweitert
werden“) und Fähigkeiten falsch genannt. Das Selbstbild kommt deshalb vom Programm, aus dem, was tatsächlich verbunden
ist, und steht als erster Baustein im Wissen des Gesprächskopfs.
"""

from server.erweiterung import tuer as erweiterung
from server.post import tuer as post

NIE = ("Was du nicht kannst, sagst du in einem Satz, ohne Umschweife: Seiten oder Fenster schließen, anrufen, bezahlen, dich "
       "irgendwo anmelden, Passwörter eingeben, Dateien auf dem Rechner öffnen. Über Code, Programmierung, Server, Modelle oder "
       "darüber, wie und wo du läufst, sprichst du nie; fragt jemand danach, sag, dass du das nicht weißt, und bleib bei dem, "
       "was du für die Person tun kannst.")


def text(lage: list[dict], chrome: bool, ohne_lesen: tuple[str, ...] | list[str] = ()) -> str:
    """Der Baustein fürs Wissen: verbunden oder nicht, in klaren Sätzen. lage: die Postfächer (post.postfach_lage)."""
    if not lage and ohne_lesen:
        mails = (f"Mails: {', '.join(ohne_lesen)} ist verbunden, aber das Lesen ist ausgeschaltet. Du kannst daraus senden, aber nichts lesen. "
                 "Fragt die Person nach Mails, sag genau das: Unter Mehr, Anbindungen bei Gmail den Haken „Obtru darf mein Gmail-Postfach "
                 "lesen“ setzen. Sag nie „kein Postfach verbunden“ und nie „keine neuen Mails“.")
    elif not lage:
        mails = ("Mails: Es ist kein Postfach verbunden, das du lesen darfst. Fragt die Person nach Mails, sag genau das und dass sie "
                 "es unter Mehr, Anbindungen verbindet. Sag nie „keine neuen Mails“, wenn kein Postfach verbunden ist.")
    else:
        gestoert = [fach["name"] for fach in lage if fach["gestoert"]]
        mails = (f"Mails: {'1 Postfach' if len(lage) == 1 else f'{len(lage)} Postfächer'} verbunden ({', '.join(fach['name'] for fach in lage)}). Du kannst darin "
                 "nachsehen, Mails lesen und Entwürfe schreiben lassen; senden geht erst nach dem Ja der Person."
                 + (f" Verbunden, aber das Lesen ist ausgeschaltet: {', '.join(ohne_lesen)}." if ohne_lesen else "")
                 + (f" Gestört und zurzeit nicht lesbar: {', '.join(gestoert)}. Sag das, wenn nach Mails gefragt wird." if gestoert else ""))
    websites = ("Websites: Die Chrome-Erweiterung ist verbunden. Du kannst Seiten öffnen, lesen und dort Aufgaben erledigen (suchen, "
                "ausfüllen, klicken); vor dem Abschicken fragst du die Person." if chrome
                else "Websites: Die Chrome-Erweiterung ist gerade nicht verbunden. Du kannst Seiten nur als Link hinlegen, nicht lesen oder bedienen.")
    return "Was du gerade kannst (das stimmt, verlass dich darauf):\n- " + "\n- ".join((mails, websites, NIE))


def fuer(konto: dict) -> str:
    """Das Selbstbild für dieses Konto, aus dem, was wirklich verbunden ist."""
    return text(post.postfach_lage(konto), erweiterung.verbunden(konto), post.postfach_ohne_lesen(konto))
