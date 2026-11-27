"""Ein nachgebautes Portal für die Tests: Login, Übersicht, Statistik. Es kann sich „verändern“ wie ein echtes nach einem Update."""

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

SEITE = "<html><head><title>{titel}</title></head><body><nav>{menue}</nav><h1>{titel}</h1>{inhalt}</body></html>"


class Portal:
    def __init__(self):
        self.version = 1
        self.zweistufig = False
        self.mit_knopf = False          # wie moderne Login-Seiten: Enter tut nichts, nur der Knopf schickt ab
        self.mit_code = False
        self.angemeldet_mit: list[tuple[str, str]] = []
        self.besucht: list[str] = []
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        self.adresse = f"http://localhost:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def schliesse(self):
        self.server.shutdown()

    def menue(self):
        statistik = '<a href="/statistik">Statistik</a>' if self.version == 1 else '<a href="/auswertung/vertraege">Auswertungen</a>'
        return f'<a href="/start">Übersicht</a> <a href="/kunden">Kunden</a> {statistik} <a href="/abmelden">Abmelden</a> <a href="https://example.org/hilfe">Hilfe</a>'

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
                if pfad == "/login" and portal.mit_knopf:
                    return self._antwort(200, '<html><title>Anmelden</title><form method="post" action="/login" onsubmit="return false" id="f">'
                                         '<input type="email" name="email"><input type="password" name="passwort"></form>'
                                         '<button onclick="document.getElementById(\'f\').onsubmit=null;document.getElementById(\'f\').submit()">'
                                         'Anmelden</button></html>')
                if pfad == "/login":
                    felder = '<input type="email" name="email">' if portal.zweistufig else (
                        '<input type="email" name="email"><input type="password" name="passwort">')
                    return self._antwort(200, f'<html><title>Anmelden</title><form method="post" action="/login">{felder}<button>Anmelden</button></form></html>')
                if pfad == "/code":
                    return self._antwort(200, '<html><form method="post" action="/code"><input name="code" autocomplete="one-time-code"></form></html>')
                if not angemeldet:
                    return self._antwort(302, kopf={"Location": "/login"})
                if pfad == "/start":
                    return self._seite("Übersicht", "<p>Willkommen zurück.</p>")
                if pfad == "/kunden":
                    return self._seite("Kunden", "<p>412 Kunden</p>")
                if pfad == "/statistik" and portal.version == 1:
                    return self._seite("Statistik", "<p>Verträge gestern: 12</p><p>Verträge diese Woche: 41</p>")
                if pfad == "/auswertung/vertraege" and portal.version == 2:
                    return self._seite("Auswertungen", "<table><tr><td>Abschlüsse gestern</td><td>12</td></tr></table>")
                if pfad == "/abmelden":
                    return self._antwort(302, kopf={"Location": "/login", "Set-Cookie": "sitzung=; Max-Age=0"})
                return self._antwort(302, kopf={"Location": "/start"})

            def do_POST(self):
                laenge = int(self.headers.get("Content-Length") or 0)
                werte = {k: v[0] for k, v in parse_qs(self.rfile.read(laenge).decode()).items()}
                if self.path == "/login" and "passwort" not in werte:          # zweistufig: jetzt das Passwort
                    return self._antwort(200, '<html><form method="post" action="/login"><input type="hidden" name="email" value="'
                                         + werte.get("email", "") + '"><input type="password" name="passwort"></form></html>')
                if self.path == "/login":
                    portal.angemeldet_mit.append((werte.get("email", ""), werte.get("passwort", "")))
                    if werte.get("passwort") != "richtig":
                        return self._antwort(200, '<html><form method="post" action="/login"><p role="alert">Falsches Passwort</p>'
                                             '<input type="email" name="email"><input type="password" name="passwort"></form></html>')
                    ziel = "/code" if portal.mit_code else "/start"
                    return self._antwort(302, kopf={"Location": ziel, "Set-Cookie": "sitzung=ok; Path=/; Max-Age=86400"})
                return self._antwort(404)

        return Handler
