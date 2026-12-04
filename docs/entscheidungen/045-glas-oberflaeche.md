# 045 – Neue Oberfläche: dunkles Glas, Blau statt Gold

Stand: 02.12.2026

## Warum

Die Oberfläche war eine lange Liste, alles gleich laut, Gold überall. Salem
arbeitet selbst täglich damit, vor allem am Mac, und Kunden sollen ein
modernes Produkt sehen. Im Gespräch sah man nur den Kern, nicht die Agenten.

## Was gilt

- **Farbe.** Dunkler Grund mit weichem Licht dahinter. Akzent ist Blau mit
  wenig Violett. Gold gibt es nicht mehr. Der Akzent bleibt dem vorbehalten,
  was die Person braucht (Hauptknopf, Zähler, „Braucht dein Ja“).
- **Glas.** Karten, Seitenleiste und Gesprächsfenster sind halb durchsichtige
  Flächen mit Unschärfe, runden Ecken und feinem Rand. Alles steht in
  `web/src/glas.css` und den Farbwerten in `web/src/stil.css`.
- **Mac zuerst.** Die Übersicht ist am Mac ein Raster aus Kacheln, kein
  langes Blatt. Das Handy bleibt eine kurze Spalte.
- **Leeres zeigt sich nicht.** Ein Block ohne Inhalt erscheint nicht.
- **Im Gespräch sieht man die Agenten.** Wer arbeitet, leuchtet; das Ergebnis
  (etwa ein Mail-Entwurf) erscheint im Gespräch.

Vorlagen von außen (Glas-Dashboards) sind nur Anregung für den Stil. Namen
und Aufbau bleiben die von Obtru.

Die Klassennamen `.gold` im Code heißen vorerst weiter so; sie zeigen jetzt
den blauen Akzent. Umbenennen folgt beim Umzug der einzelnen Seiten.

## Nachtrag vom 02.12.2026: hell und warm, Figuren, Arbeitsplatz

Das dunkle Blau mit Glas sah aus wie jedes KI-Produkt. Drei umgefärbte
Entwürfe haben Salem auch nicht überzeugt: Es fehlten Leben und ein
eigener Aufbau. Deshalb gilt jetzt:

- **Hell und warm ist der Standard**, Tannengrün die Hausfarbe, Koralle
  nur für das, was ein Ja braucht. Dunkel gibt es über einen Schalter
  (Seitenleiste und Einstellungen), ebenfalls warm, nicht blau.
- **Obtru ist eine Figur**, kein leuchtender Kreis: ein grünes Wesen mit
  Blatt, das zuhört, nachdenkt, spricht und sich freut. Die vier Agenten
  sind kleine Figuren mit eigener Form und Farbe. `web/src/Figur.tsx`.
- **Der Mac zeigt einen Arbeitsplatz statt einer Liste:** in der Mitte
  Obtru mit dem Gespräch, rechts der Ja-Stapel (eine Karte oben), unten
  die Agenten an ihren Plätzen. Nichts rollt außer dem Stapel.
  `Arbeitsplatz.tsx`, `Stapel.tsx`, `Zentrale.tsx` (Begrüßung), `platz.css`.
- **Post und Meetings haben eigene Seiten** in der Seitenleiste; auf der
  Startseite stehen sie nicht mehr.
- Überschriften in Fraunces, damit Obtru nicht wie jede App klingt.

Die Figuren sind selbst gezeichnete, einfache Formen. Gefällt die
Richtung, kann eine Illustratorin sie später verfeinern.

## Nachtrag: Richtung für das Logo

Aus neun Skizzen, die mit dem Wort „Obtru“ spielen, gefallen Salem zwei:

- **Nummer 6:** Das O ist ein grüner Ring mit zwei Augen und einem Blatt,
  dahinter „btru“ in schlichter Schrift. Verbindet Figur und Schriftzug.
- **Nummer 7:** Kleinbuchstaben, das o ist eine gefüllte Frucht mit Blatt,
  helle Schrift auf Tannengrün.

Beide sind festgehalten, noch nicht ausgearbeitet und noch nicht in der App.
Bei Nummer 7 vor der Verwendung prüfen, ob sie zu sehr an einen Apfel
(Apple) erinnert.
