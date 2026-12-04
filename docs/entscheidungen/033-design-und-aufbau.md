# 033 Design und Aufbau neu

**Stand:** 29.11.2026 · Schritt 2 aus Entscheidung 031 · 0.47.0 bis 0.51.0

## Warum

Bisher sah Obtru am Mac genauso aus wie am Handy: eine schmale Spalte in der
Mitte, alle Beschriftungen in Schreibmaschinenschrift, die Händler-Angebote als
eigene Seite ohne Rückweg. Der Entwurf (Design-Artifact, privat) zeigt den
neuen Aufbau. Salem hat entschieden: dunkel wie bisher, aber modern; die
Agentennamen bleiben; die Händler-Angebote sind nur ein Bereich unter vielen.

## Was gilt

- **Farben und Schrift** stehen in `web/src/stil.css` unter `:root`: Grund
  `#0b0d11`, Seitenleiste `#0e1116`, Karten `#12151b`, Rand `#1f242d`. Gold
  nur für das, was dich braucht. Grün für das, was läuft. Beschriftungen in
  Inter, Überschriften und Zahlen in Space Grotesk.
- **Gerüst ab 1024 px Breite** (`Rahmen.tsx`, `rahmen.css`): links eine
  Seitenleiste mit Übersicht, Aufgaben, Agenten, den Bereichen der Firma,
  „Agenten jetzt“ und unten Gedächtnis, Anbindungen, Einstellungen. Die Seiten
  stehen links ausgerichtet daneben. Darunter bleibt die Leiste unten wie
  bisher am Handy.
- **Das Gespräch** liegt am Mac rechts als Seitenfenster und bleibt offen,
  während man links weiterklickt. Am Handy füllt es wie bisher den Bildschirm.
- **Übersicht** (`Heute.tsx`, `Uebersicht.tsx`): Begrüßung mit Kurzlage,
  Kacheln eines Bereichs, links was dein Ja braucht und was fällig ist, rechts
  die Agenten und die Antworten der Händler. Am Handy eine Spalte, das
  Wichtige zuerst.
- **Bereiche** wie die Händler-Angebote haben einen Titel mit einem Satz,
  Reiter und am Mac eine Liste links mit der gewählten Sache rechts. Neue
  Bereiche (andere Branchen) bekommen denselben Aufbau und einen Eintrag in
  der Seitenleiste.
- **Kacheln** zeigen nur echte Zahlen aus den eigenen Tabellen
  (`GET /angebote/kennzahlen`, `GET /agenten` mit Tageszahlen je Agent).
- **Einstellungen** (am Handy „Mehr“): Konto, Wegweiser, Konten, Protokoll mit
  verständlichen Namen; Entwicklerwerkzeuge nur im Demo-Modus und eingeklappt.

## Noch nicht

- Vertrieb und Meetings als eigene Bereiche in der Seitenleiste: kommen, wenn
  sie eine eigene Seite haben.
- Suche und Glocke aus dem Entwurf: mit Schritt 4 (Push-Benachrichtigungen).
