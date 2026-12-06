# 040 Agenten anhalten

**Stand:** 30.11.2026

## Anlass

Omar hatte 26 Mails an Händler freigegeben. Während sie rausgingen, sollte der
Versand sofort aufhören, und es gab dafür keinen Knopf. Als Notlösung
(0.62.2) setzt jeder Neustart des Servers freigegebene, noch nicht gesendete
Mails auf „Entwurf“ zurück. Das bleibt so.

## Entscheidung

- Jeder Lauf eines Agenten lässt sich anhalten:
  - in der App mit „Stoppen“ auf der Karte des Agenten,
  - in der Seitenleiste mit „Stoppen“ bzw. „Alle stoppen“,
  - im Gespräch: Der Gesprächskopf sagt „Ich halte die Agenten an.“, das
    Programm hält alle eigenen Läufe an.
- Gestoppt wird im Programm (`server/agenten/stopp.py`), nicht von der KI. Das
  Anhalten ist immer erlaubt und braucht kein Ja.
- **Senden hält sanft an:** Die Mail, die gerade rausgeht, wird fertig
  gesendet, danach geht keine weitere raus. Der Rest geht zurück auf
  „Entwurf“ und braucht ein neues Ja.
- Alle anderen Läufe werden sofort abgebrochen. Der Marktpreis-Vergleich
  behält, was er schon hat.
- Ein gestoppter Lauf steht als „gestoppt“ im Verlauf. Das ist kein Fehler und
  meldet sich nicht aufs Handy.
- Jede Person kann nur ihre eigenen Läufe stoppen. Jedes Stoppen steht im
  Protokoll.
