# 027 Händler aus dem CRM lesen

**Stand:** 28.11.2026 · Etappe Händler-Angebote, Schritt 1

## Entscheidung

Obtru liest die Händler aus einer gespeicherten Ansicht im CRM, bei Omar
„Buynow - Omar“ in den Deals von HubSpot. Dafür gibt es im Portal-Modul einen
allgemeinen Baustein `lies_tabelle`:

- Er öffnet die Seite und den Reiter mit dem eingetragenen Namen (Groß- und
  Kleinschreibung und Bindestriche egal).
- Er liest die größte Tabelle der Seite und scrollt, bis keine Zeilen mehr
  nachkommen.
- Er blättert unten mit „Weiter“ oder der nächsten Seitenzahl, bis keine Seite
  mehr kommt (höchstens 30 Seiten, 3000 Zeilen).
- Auf Wunsch öffnet er jede Zeile (den Deal) und liest ihren Text, höchstens
  400 Zeilen.

Das Angebote-Modul deutet die Spalten: Name, Marken (Make), höchstens Kilometer
(Max KM), höchstens Jahre (Max Years). Aus dem Text des Deals nimmt es die
E-Mail-Adressen, aber nicht die eigenen, nicht die der eigenen Firma (etwa
Kollegen bei 2trde) und keine von HubSpot. Alle Spalten bleiben zusätzlich so
erhalten, wie sie in der Ansicht stehen.

Die Händler stehen in `angebot_haendler`, je Person. Wer beim nächsten Lesen
nicht mehr in der Ansicht steht, fällt weg. Gelesen wird jeden Morgen ab 5 Uhr
und auf Knopfdruck.

Die BCC-Adresse des CRM (bei 2trde `7986410@bcc.hubspot.com`) ist eine
Einstellung je Person, nicht je Firma: Jede Person sendet aus ihrem eigenen
Gmail, und HubSpot ordnet die Mail über den Absender zu.

## Warum so

- Die Ansicht pflegt Omar ohnehin in HubSpot. Er muss nichts doppelt führen.
- Obtru liest nur. Es klickt nichts an, was in HubSpot etwas verändert.
- Feste Regeln statt KI beim Deuten: nachvollziehbar und ohne Kosten.

## Offen

- Ob HubSpot die Zeilen der Tabelle beim Scrollen austauscht, sehen wir erst
  im echten Lauf. Der Baustein sammelt die Zeilen deshalb bei jedem
  Scroll-Schritt neu ein.
- Die Händlerdaten sind Geschäftskontakte von 2trde. Bevor Mails an sie
  gehen, bekommt Omar ein eigenes Konto mit Passwort (siehe 026).

## Nachtrag: Zuordnen (Schritt 2, 0.36.0)

Listen werden den Händlern mit festen Regeln zugeordnet (`server/angebote/zuordnen.py`):
gleiche Marke (Mercedes-Benz = Mercedes = MB, VW = Volkswagen), höchstens so viele
Kilometer und höchstens so alt wie beim Händler eingetragen; fehlt eine Angabe, zählt
sie nicht. Händler ohne Marken bekommen nichts. Je Händler steht ein Grund dabei, etwa
„Opel · 44 von 76 Stück passen (bis 40.000 km, ab Baujahr 2023)“.

Das passiert von selbst, wenn eine Liste ankommt, und nach jedem Händler-Lesen für die
Listen der letzten Woche. Zuordnungen, aus denen schon ein Entwurf wurde oder die gesendet
sind, bleiben unverändert. So bekommt niemand dieselbe Liste zweimal.
