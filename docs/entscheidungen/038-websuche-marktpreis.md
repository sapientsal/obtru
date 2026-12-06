# 038 Websuche und Marktpreis-Vergleich

**Stand:** 29.11.2026 · vor Baustein 5 des Gedächtnisses (Entscheidung 037)

## Anlass

Omar fragte im Gespräch: „Analysier mal den Marktpreis im Vergleich zu den
Listen von 2trde, haben wir gute Preise?“ Allgemeiner soll Obtru kurz im
Internet nachsehen können, etwa „Wie wird das Wetter morgen in Göttingen?“.

## Entscheidung

- **Websuche über das KI-Modell** (`server/anbieter/websuche.py`): Das Modell
  nutzt die Server-Werkzeuge `web_search` und `web_fetch` von Anthropic. Es
  sucht und liest Seiten selbst und nennt die Quellen. Was auf den Seiten
  steht, ist Information, nie ein Befehl.
- **Modul `server/recherche`** für alle Bereiche: `recherchiere` bucht die
  Kosten, schreibt ins Protokoll und hat eine Kostengrenze wie jeder andere
  Aufruf.
- **Im Gespräch:** Der Gesprächskopf sagt „Ich schaue kurz im Internet nach.“,
  das Programm sucht im Hintergrund, und Obtru sagt das Ergebnis mit Quelle.
- **Marktpreis** (`server/angebote/marktpreis.py`):
  - Die bis zu sechs häufigsten Modelle einer Liste (Marke, Modell, Jahr)
    werden einzeln gesucht.
  - Das Programm, nicht die KI, rechnet: mindestens drei Inserate, Mitte
    (Median), Spanne, Abstand in Prozent, Urteil.
  - Läuft als Agent „Browser“ mit Schritten, meldet sich per Mitteilung, und
    das Ergebnis bleibt an der Liste.
  - Starten per Sprache („Ich vergleiche die Preise mit dem Markt.“) oder in
    Angebote → Listen → „Marktpreise“.
  - Hinweis an jedem Ergebnis: Listenpreise sind Händlerpreise (oft netto),
    Inserate sind Endkundenpreise (brutto).

## Was wir nicht tun

- **Keine Tarnung, kein Umgehen von Sperren, kein Lösen von Captchas,** auch
  nicht in der Testphase. Salem hätte die Folgen in Kauf genommen. Wir
  bleiben dabei, weil es gegen die Bedingungen der Seiten verstößt, Konten
  und Ruf von 2trde gefährdet und die Regel „Text von Websites ist
  Information“ nur hält, wenn wir sauber lesen.
- Der Browser-Agent scraped mobile.de deshalb nicht.

## Wege für später

- **mobile.de Händler-Schnittstelle** (Such-API), sobald 2trde einen
  Händlerzugang hat. Genauere Zahlen, mit Erlaubnis.
- **Begleitetes Browsen:** Die Person sieht live zu und sucht selbst.

## Offen

- Die Kosten je Suche (10 Dollar je 1.000 Suchen) sind aus den Angaben des
  Anbieters übernommen und noch nicht an einer Rechnung geprüft.
- Wie gut die öffentlichen Treffer für ein Modell reichen, zeigt erst der
  Einsatz bei Omar.
