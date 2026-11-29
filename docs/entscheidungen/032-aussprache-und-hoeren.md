# 032 Aussprache und Hören

**Stand:** 29.11.2026 · Schritt 1 aus Entscheidung 031

## Teil 1: Text sprechbar machen (0.45.0)

Unsere Stimme (ElevenLabs Flash v2.5) schreibt Zahlen nicht selbst aus; ElevenLabs
empfiehlt, das bei schnellen Anwendungen vorher selbst zu tun, und warnt, dass
halbe Sätze die Aussprache deutlich verschlechtern. Bisher ging der Text Wort
für Wort zur Stimme, eine Zahl wie „27.800“ konnte in zwei Stücke zerfallen.

- `server/sprache/sprechbar.py`: Zur Stimme gehen nur ganze Stücke (Satzende,
  beim ersten Stück ein Satzteil ab 24 Zeichen), nie eine halbe Zahl.
- Ausgeschrieben werden Beträge (27.800 € → siebenundzwanzigtausendachthundert
  Euro, 19,90 € → neunzehn Euro neunzig), Spannen (2023–2025 → … bis …),
  Daten (am 29.11. → am neunundzwanzigsten November), Uhrzeiten, Telefonnummern
  (Ziffer für Ziffer), Einheiten (km, kW, %), Abkürzungen (z. B., KW, EZ) und
  „1 Liste“ → „eine Liste“. Zahlwörter in `zahlwort.py`, ohne fremde Bibliothek.
- Angezeigt wird weiter der ursprüngliche Text. Eine Karte rechnet die Stelle,
  bis zu der die Stimme spricht, in die Stelle im angezeigten Text zurück.
- Preis: Der erste Ton kommt einen Augenblick später, weil Obtru auf den ersten
  Satzteil wartet.

## Weiter

Aussprache-Gedächtnis (Wörter wie BYD lernt Obtru selbst und prüft sie durch
Zurückhören), Schlüsselwörter fürs Hören, Korrektur per Sprache, Hörtest.
