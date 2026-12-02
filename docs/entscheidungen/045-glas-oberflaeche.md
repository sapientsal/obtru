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
