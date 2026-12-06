# 047 – Rückmeldungen aus der Testphase

Stand: 02.12.2026

## Warum

In der Testphase merken die Tester im Gespräch, was falsch läuft: Obtru
redet zu viel, versteht einen Namen falsch, klickt das Falsche. Bisher kam
das nur über Bildschirmfotos bei der Entwicklung an. Die Fälle sollen mit
ihrem Zusammenhang ankommen, damit man sie nachstellen kann.

## Was gilt

- **Nur in der Testphase und je Konto.** Wer in der Testphase ist, legt der
  Admin-Zugang fest (`POST /admin/testphase`). Für alle anderen gibt es das
  nicht.
- **Die Person sagt es Obtru im Gespräch**, etwa „Das war falsch“, „Du
  redest zu viel“, „Ich meinte …“. Das erkennt das Programm an ihren Worten
  (`rueckmeldung/erkennen.py`), nicht die KI. Obtru sagt nur „Notiert.“.
- **Gespeichert wird** der Satz der Person, die letzten acht Sätze des
  Gesprächs und was die Agenten zuletzt taten (Aufgabe, Schritt, Ergebnis).
- **Die Person sieht ihre Rückmeldungen** unter Einstellungen und kann sie
  löschen. Dort steht auch, was daraus wurde.
- **Die Entwicklung liest sie über den Admin-Zugang**
  (`GET /admin/rueckmeldungen`), stellt den Fall nach, hält den Stand fest
  und nimmt ihn in einen Prüfsatz auf.
- **Obtru lernt daraus nichts von selbst.** Erst wird geprüft, dann
  korrigiert. So wirkt auch eine Rückmeldung nicht, die ein Missverständnis
  war.

## Was zu beachten ist

Das ist der einzige Weg, auf dem Gesprächsausschnitte eine Firma verlassen.
Er gilt nur mit Wissen der Tester. Für Kunden bleibt Entscheidung 025:
Gespräche nur mit Zustimmung. Der Admin-Zugang muss ein Passwort haben,
bevor echte Kunden in eine Testphase kommen.

## Nachtrag 03.12.2026: Gespräche nachlesen, breitere Erkennung

- Die Erkennung war zu eng: Sätze wie „du sprichst zu viel“, „du machst nichts“ oder „es passiert nichts“ wurden nicht
  als Rückmeldung gespeichert. Sie zählen jetzt dazu.
- Für Konten in der Testphase, und nur für diese, kann die Entwicklung über die Admin-Seite die Gespräche im Wortlaut
  nachlesen (`GET /admin/testphase/gespraeche`). Jedes Nachlesen steht im Protokoll der Firma (`gespraech_gelesen`).
  Die Web-App sagt das den Testern im Kasten „Testphase“.
- Vor echten Kunden gilt weiter: Admin-Passwort setzen, Testphase je Konto wieder ausschalten.
