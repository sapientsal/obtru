"""Die Arten von Einträgen im Gedächtnis und die Themen des Kennenlernens."""

# Persönliches Gedächtnis: Art -> Überschrift auf der Seite
ICH = {
    "person": "Wer du bist",
    "stil": "So schreibst und sprichst du",
    "arbeitsweise": "So arbeitest du",
    "entscheiden": "So entscheidest du",
    "ziele": "Deine Ziele",
    "vorhaben": "Woran du arbeitest",
    "ideen": "Ideen, noch nicht entschieden",
    "pausiert": "Zurückgestellt, und warum",
    "lektion": "Aus deinen Korrekturen gelernt",
    "sonstiges": "Sonstiges",
}
# Firmengedächtnis
FIRMA = {
    "firma": "Über die Firma",
    "regel": "Regeln",
    "entscheidung": "Entscheidungen",
    "sonstiges": "Sonstiges",
}
ARTEN = {"ich": ICH, "firma": FIRMA}
HERKUNFT = ("kennenlernen", "nebenbei", "gesagt", "uebernommen", "getippt", "meeting", "korrektur")
LEITUNG = ("inhaber", "fuehrungskraft")

# Das Kennenlernen: Thema (= Art im persönlichen Gedächtnis) und die Frage, mit der Obtru einsteigt.
THEMEN = (
    ("person", "Wer du bist und was deine Firma macht"),
    ("stil", "Wie du schreibst und sprichst"),
    ("arbeitsweise", "Wie du arbeitest"),
    ("entscheiden", "Wie du entscheidest und was ich allein erledigen darf"),
    ("ziele", "Was deine Ziele sind"),
    ("vorhaben", "Woran du gerade arbeitest und was du zurückgestellt hast"),
)


def gueltig(bereich: str, art: str) -> bool:
    return art in ARTEN.get(bereich, {})
