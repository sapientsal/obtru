# Anbindungen

Hier steht, was sich an Obtru anhängen lässt und was eine Firma davon
eingeschaltet hat.

**Einen neuen Adapter anhängen:**
1. Eintrag in `verzeichnis.py` (Kennung, Bereich, Name, Beschreibung,
   Standard). Solange er nicht fertig ist: `gebaut=False`.
2. Der Adapter selbst entsteht dort, wo er hingehört. Eine neue
   Meeting-Quelle zum Beispiel in `server/meetings/quellen.py`, ein fremder
   Dienst hinter `server/anbieter`.
3. Das Modul, das ihn benutzt, fragt vor jedem Einsatz
   `anbindungen.tuer.ist_an(firma_id, kennung)`.

Schalten darf nur die Leitung (Entscheidung 015). Zugangsdaten gehören nie
in diese Tabelle, sondern in die Umgebung des Servers.
