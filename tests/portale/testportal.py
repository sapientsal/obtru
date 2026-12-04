"""Ein nachgebautes Portal für die Tests: Login, Übersicht, Statistik. Es kann sich „verändern“ wie ein echtes nach einem Update."""

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

# Das Kästchen liegt fest bei x 100 bis 120, y 300 bis 320 im Fenster (1280 x 900), der Knopf darunter.
PRUEFUNG = ('<html><body style="margin:0"><form method="post" action="/login"><input type="email" name="email">'
            '<input type="password" name="passwort"><div class="cf-turnstile" style="position:absolute;left:100px;top:300px">'
            '<input type="checkbox" name="mensch" style="width:20px;height:20px;margin:0"></div>'
            '<button type="submit" style="position:absolute;left:100px;top:400px">Anmelden</button></form></body></html>')
# Eine Web-App wie das CRM von unfold sales: kein Seitentitel, links eine Leiste aus anklickbaren Flächen ohne Links und
# ohne Menü-Kennzeichnung (das Klicken hängt per JavaScript dran), Umsatz mit Reitern Heute, Gestern, Woche, Monat.
WEBAPP = r"""<html><head><title></title><style>.k{cursor:pointer;padding:4px}</style></head><body>
<div style="display:flex"><div style="width:200px" id="leiste"></div><div id="haupt" style="flex:1"></div></div>
<script>
const ansichten = {
  "/app": () => "<h1>Dashboard</h1><p>Heute: 2 Verträge im Team</p>",
  "/app/vertraege": () => "<h1>Verträge</h1><p>Liste der Verträge</p>",
  "/app/gebiete": () => "<h1>Gebiete</h1><p>Freie Gebiete: 7</p>",
  "/app/umsatz": () => "<h1>Umsatz</h1><div id='reiter' style='display:flex'>" + ["Heute", "Gestern", "Woche", "Monat"].map(
      (r) => "<div class='k' data-r='" + r + "'>" + r + "</div>").join("") + "</div><div id='zahl'>Verträge: 2</div>",
};
const zahlen = {Heute: 2, Gestern: 15, Woche: 67, Monat: 260};
function zeige() {
  document.getElementById("haupt").innerHTML = (ansichten[location.pathname] || ansichten["/app"])();
  document.querySelectorAll("[data-r]").forEach((el) => el.addEventListener("click", () => {
    document.getElementById("zahl").innerText = "Verträge " + el.dataset.r + ": " + zahlen[el.dataset.r]; }));
}
const punkte = [["Dashboard", "/app"], ["Verträge", "/app/vertraege"], ["Gebiete", "/app/gebiete"], ["Umsatz", "/app/umsatz"],
                ["Neuer Vertrag", "/gefahr"], ["Abmelden", "/gefahr"]];
for (const [name, ziel] of punkte) {
  const el = document.createElement("div"); el.className = "k"; el.innerText = name;
  el.addEventListener("click", () => { if (ziel === "/gefahr") { location.href = ziel; } else { history.pushState({}, "", ziel); zeige(); } });
  document.getElementById("leiste").appendChild(el);
}
zeige();
</script></body></html>"""


def pin_seite(art):
    """Unten auf der Seite die Test-Zugänge. Ein Name öffnet die PIN-Eingabe: ein Feld oder Ziffernknöpfe."""
    eingabe = ('<input type="password" name="pin" inputmode="numeric">' if art == "feld" else
               '<input type="hidden" name="pin" id="pin">' + "".join(
                   f'<button type="button" onclick="var p=document.getElementById(\'pin\');p.value+=\'{z}\';'
                   f'if(p.value.length==4)document.getElementById(\'f\').submit()">{z}</button>' for z in "1234567890"))
    namen = "".join(f'<button type="button" onclick="document.getElementById(\'name\').value=this.innerText;'
                    f'document.getElementById(\'f\').style.display=\'block\'">{n}</button>' for n in ("Max Muster", "Salem Rmeihi"))
    return ('<html><title>CRM</title><body><h1>Anmelden</h1><div style="height:2500px">Bitte anmelden</div><h2>Test-Zugänge</h2>'
            f'{namen}<form id="f" method="post" action="/pin" style="display:none"><input type="hidden" name="name" id="name">{eingabe}</form>'
            '</body></html>')


# Wie HubSpot: nach der E-Mail mehrere Wege, darüber ein Cookie-Hinweis, der alles verdeckt, bis man ihn wegklickt.
WAHL = ('<html><body><div id="keks" style="position:fixed;inset:0;background:#fff;z-index:9">Wir nutzen Cookies'
        '<button onclick="document.getElementById(\'keks\').remove()">Alle akzeptieren</button>'
        '<button onclick="document.getElementById(\'keks\').remove()">Alle ablehnen</button></div>'
        '<form method="post" action="/login"><input type="hidden" name="email" value="{email}">'
        '<button type="button">Mit Passkey anmelden</button><a href="/vergessen">Passwort vergessen?</a>'
        '<button type="button" onclick="document.getElementById(\'pw\').style.display=\'block\'">Mit Passwort anmelden</button>'
        '<div id="pw" style="display:none"><input type="password" name="passwort"><button type="submit">Anmelden</button></div>'
        '</form></body></html>')

# Wie die Deals in HubSpot: Reiter für gespeicherte Ansichten, eine Tabelle über drei Seiten (3 Zeilen je Seite), unten
# „Zurück“, Seitenzahlen und „Weiter“. Das Blättern läuft per JavaScript, die Adresse bleibt gleich.
HAENDLER = [("Autocenter König & Partner", "Volvo, Hyundai, Ford", "--", "--"), ("Günter Schorn GmbH", "Ford", "50.000", "3"),
            ("Autohaus Schläfer GmbH", "Hyundai", "50000", "3"), ("Auto Freydank GmbH", "Hyundai, Mazda", "70000", "--"),
            ("Autohaus Ausber GmbH", "Kia, Nissan", "80000", "--"), ("TCB Automobile GmbH", "Toyota, Lexus", "--", "4"),
            ("W. + K. Automobil Handel", "Peugeot, Opel", "60000", "3")]
DEALS = r"""<html><head><title>Deals</title></head><body><h1>Deals</h1>
<div role="tablist"><a role="tab" href="?ansicht=alle">Alle Deals</a><button role="tab" id="buy">Buynow - Omar</button></div>
<div id="tabelle"><p>Bitte eine Ansicht wählen</p></div>
<script>
const haendler = HAENDLER;
let seite = 1;
function zeige() {
  const zeilen = haendler.slice((seite - 1) * 3, seite * 3).map((h, i) => "<tr><td><input type=checkbox></td><td><a href='/firma/123456/deal/"
    + ((seite - 1) * 3 + i) + "'>" + h[0] + "</a></td><td>" + h[1] + "</td><td>" + h[2] + "</td><td>" + h[3] + "</td></tr>").join("");
  const zahlen = [1, 2, 3].map((n) => "<button onclick='seite=" + n + ";zeige()'>" + n + "</button>").join("");
  document.getElementById("tabelle").innerHTML = "<table><thead><tr><th></th><th>Deal-Name</th><th>BuyNow Meta Filter - Make</th>"
    + "<th>BuyNow Meta Filter - Max KM</th><th>BuyNow Meta Filter - Max Years</th></tr></thead><tbody>" + zeilen + "</tbody></table>"
    + "<button onclick='seite--;zeige()'" + (seite == 1 ? " disabled" : "") + ">Zurück</button>" + zahlen
    + "<button onclick='seite++;zeige()'" + (seite == 3 ? " disabled" : "") + ">Weiter</button>";
}
document.getElementById("buy").addEventListener("click", () => { seite = 1; zeige(); });
</script></body></html>"""

SEITE = "<html><head><title>{titel}</title></head><body><nav>{menue}</nav><main id=\"inhalt\"><h1>{titel}</h1>{inhalt}</main></body></html>"


class Portal:
    def __init__(self):
        self.version = 1
        self.zweistufig = False
        self.mit_knopf = False
        self.mit_pruefung = False       # wie Cloudflare: erst ein Mensch-Kästchen anklicken
        self.pin_art = None             # Test-Zugänge mit Namensliste und PIN: "feld" oder "knoepfe"          # wie moderne Login-Seiten: Enter tut nichts, nur der Knopf schickt ab
        self.mit_code = False
        self.mit_wahl = False           # wie HubSpot: Cookie-Hinweis, dann „Mit Passwort anmelden“ wählen
        self.mit_sso = False            # wie das 2trde-Konto in HubSpot: zusätzlich beim Identitätsanbieter anmelden
        self.mit_link = False           # wie HubSpot bei neuem Gerät: Anmeldelink per Mail
        self.ohne_passwort = False      # kein Passwort-Weg zu finden: nur „Link per Mail“
        self.angemeldet_mit: list[tuple[str, str]] = []
        self.besucht: list[str] = []
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        self.adresse = f"http://localhost:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def schliesse(self):
        self.server.shutdown()

    def menue(self):
        statistik = '<a href="/statistik">Statistik</a>' if self.version == 1 else '<a href="/auswertung/vertraege">Auswertungen</a>'
        knoepfe = ('<button onclick="document.getElementById(\'inhalt\').innerHTML=\'<h2>Gebiete</h2><p>Freie Gebiete: 7</p>\'">Gebiete</button>'
                   '<button onclick="location.href=\'/gefahr\'">Neuer Vertrag</button><button onclick="location.href=\'/gefahr\'">Löschen</button>')
        return (f'<a href="/start">Übersicht</a> <a href="/kunden">Kunden</a> {statistik} <a href="/abmelden">Abmelden</a> '
                f'<a href="https://example.org/hilfe">Hilfe</a> {knoepfe}')

    def _handler(self):
        portal = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _antwort(self, status, html="", kopf=None):
                self.send_response(status)
                for name, wert in (kopf or {}).items():
                    self.send_header(name, wert)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(html.encode())

            def _seite(self, titel, inhalt):
                self._antwort(200, SEITE.format(titel=titel, menue=portal.menue(), inhalt=inhalt))

            def do_GET(self):
                pfad = urlsplit(self.path).path
                portal.besucht.append(pfad)
                angemeldet = "sitzung=ok" in (self.headers.get("Cookie") or "")
                if pfad == "/login" and portal.pin_art:
                    return self._antwort(200, pin_seite(portal.pin_art))
                if pfad == "/login" and portal.mit_pruefung:
                    return self._antwort(200, PRUEFUNG)
                if pfad == "/login" and portal.mit_knopf:
                    return self._antwort(200, '<html><title>Anmelden</title><form method="post" action="/login" onsubmit="return false" id="f">'
                                         '<input type="email" name="email"><input type="password" name="passwort"></form>'
                                         '<button onclick="document.getElementById(\'f\').onsubmit=null;document.getElementById(\'f\').submit()">'
                                         'Anmelden</button></html>')
                if pfad == "/login":
                    felder = '<input type="email" name="email">' if portal.zweistufig else (
                        '<input type="email" name="email"><input type="password" name="passwort">')
                    return self._antwort(200, f'<html><title>Anmelden</title><form method="post" action="/login">{felder}<button>Anmelden</button></form></html>')
                if pfad == "/login/pruefen":
                    return self._antwort(200, '<html><p>Bitte überprüfen Sie Ihre E-Mails</p></html>')
                if pfad == "/magisch" and "t=einmalig" in self.path:
                    return self._antwort(302, kopf={"Location": "/start", "Set-Cookie": "sitzung=ok; Path=/; Max-Age=86400"})
                if pfad == "/code":
                    return self._antwort(200, '<html><form method="post" action="/code"><input name="code" autocomplete="one-time-code"></form></html>')
                if not angemeldet:
                    return self._antwort(302, kopf={"Location": "/login"})
                if pfad == "/idp":
                    return self._antwort(200, '<html><title>Identitätsanbieter</title><form method="post" action="/idp">'
                                         '<input name="wer" autofocus><button>Weiter</button></form></html>')
                if pfad.startswith("/konto/7/"):
                    if portal.mit_sso and "sso=ok" not in (self.headers.get("Cookie") or ""):
                        return self._antwort(302, kopf={"Location": "/idp"})
                    return self._seite("Deals", "<p>Ansicht buyown Omar: Autohaus Beispiel, kauft Kombis</p>")
                if pfad == "/app" or pfad.startswith("/app/"):
                    return self._antwort(200, WEBAPP)
                if pfad == "/start":
                    return self._seite("Übersicht", "<p>Willkommen zurück.</p>")
                if pfad == "/kunden":
                    return self._seite("Kunden", "<p>412 Kunden</p>" + "".join(f'<a href="/kunden/{n}">Kunde {n}</a> ' for n in range(30)))
                if pfad == "/statistik" and portal.version == 1:
                    return self._seite("Statistik", "<p>Verträge gestern: 12</p><p>Verträge diese Woche: 41</p>")
                if pfad == "/auswertung/vertraege" and portal.version == 2:
                    return self._seite("Auswertungen", "<table><tr><td>Abschlüsse gestern</td><td>12</td></tr></table>")
                if pfad == "/firma/123456/start":               # wie HubSpot: die Kontonummer steht in der Adresse
                    return self._seite("Dashboard", "<p>Berichte</p>")
                if pfad == "/firma/123456/deals":
                    import json
                    return self._antwort(200, DEALS.replace("HAENDLER", json.dumps(HAENDLER)))
                if pfad.startswith("/firma/123456/deal/"):
                    nr = int(pfad.rsplit("/", 1)[1])
                    return self._seite(HAENDLER[nr][0], f"<p>Deal-Inhaber: Omar Sadek omar@2trde.test</p><h2>Kontakte (1)</h2>"
                                                        f"<p>Herr Händler{nr} · haendler{nr}@autohaus{nr}.test</p>")
                if pfad == "/abmelden":
                    return self._antwort(302, kopf={"Location": "/login", "Set-Cookie": "sitzung=; Max-Age=0"})
                return self._antwort(302, kopf={"Location": "/start"})

            def do_POST(self):
                laenge = int(self.headers.get("Content-Length") or 0)
                werte = {k: v[0] for k, v in parse_qs(self.rfile.read(laenge).decode()).items()}
                if self.path == "/login" and "passwort" not in werte and portal.ohne_passwort:
                    return self._antwort(200, '<html><form method="post" action="/login"><button type="button">Link per Mail</button></form></html>')
                if self.path == "/login" and "passwort" not in werte and portal.mit_wahl:
                    return self._antwort(200, WAHL.format(email=werte.get("email", "")))
                if self.path == "/login" and "passwort" not in werte:          # zweistufig: jetzt das Passwort
                    return self._antwort(200, '<html><form method="post" action="/login"><input type="hidden" name="email" value="'
                                         + werte.get("email", "") + '"><input type="password" name="passwort"></form></html>')
                if self.path == "/idp":
                    portal.angemeldet_mit.append(("idp", werte.get("wer", "")))
                    return self._antwort(302, kopf={"Location": "/konto/7/deals", "Set-Cookie": "sso=ok; Path=/"})
                if self.path == "/pin":
                    portal.angemeldet_mit.append((werte.get("name", ""), werte.get("pin", "")))
                    if (werte.get("name"), werte.get("pin")) != ("Salem Rmeihi", "4711"):
                        return self._antwort(200, pin_seite(portal.pin_art))
                    return self._antwort(302, kopf={"Location": "/start", "Set-Cookie": "sitzung=ok; Path=/; Max-Age=86400"})
                if self.path == "/login" and portal.mit_pruefung and werte.get("mensch") != "on":
                    return self._antwort(200, PRUEFUNG)
                if self.path == "/login":
                    portal.angemeldet_mit.append((werte.get("email", ""), werte.get("passwort", "")))
                    if werte.get("passwort") != "richtig":
                        return self._antwort(200, '<html><form method="post" action="/login"><p role="alert">Falsches Passwort</p>'
                                             '<input type="email" name="email"><input type="password" name="passwort"></form></html>')
                    if portal.mit_link:
                        return self._antwort(302, kopf={"Location": "/login/pruefen"})
                    if portal.mit_code:                     # erst nach dem richtigen Code angemeldet
                        return self._antwort(302, kopf={"Location": "/code"})
                    return self._antwort(302, kopf={"Location": "/start", "Set-Cookie": "sitzung=ok; Path=/; Max-Age=86400"})
                if self.path == "/code":
                    if werte.get("code") != "123456":
                        return self._antwort(200, '<html><form method="post" action="/code"><p role="alert">Falscher Code</p>'
                                             '<input name="code" autocomplete="one-time-code"></form></html>')
                    return self._antwort(302, kopf={"Location": "/start", "Set-Cookie": "sitzung=ok; Path=/; Max-Age=86400"})
                return self._antwort(404)

        return Handler
