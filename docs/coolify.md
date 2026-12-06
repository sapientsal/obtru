# Obtru in Coolify einrichten (Test-Umgebung)

Obtru bekommt ein eigenes Projekt in Coolify. Es teilt nichts mit unfovia
oder dem CRM. Wichtig: Bei keinem Teil unter „Ports Mappings“ etwas
eintragen, dann kann Obtru keinem anderen Programm einen Anschluss wegnehmen.

## 1. Projekt anlegen

Projects → **+ Add** → Name `Obtru`. Die Umgebung darin heißt `production`,
das kann so bleiben oder in `test` umbenannt werden.

## 2. Server

Im Projekt: **+ New** → Resource → **Private Repository (with GitHub App)**
(bei öffentlichem Repo: Public Repository).

| Feld | Wert |
|---|---|
| Repository | `sapientsal/obtru` |
| Branch | `claude/serene-volta-snw9q8` |
| Build Pack | `Dockerfile` |
| Base Directory | `/` |
| Dockerfile Location | `/server/Dockerfile` |
| Ports Exposes | `8000` |
| Domains | `https://obtru-api.unfovia.com` |

Dann **Deploy**. Prüfung: `https://obtru-api.unfovia.com/gesund` zeigt
`{"status":"ok",...}`.

## 3. Web-App

Noch einmal **+ New**, gleiche Quelle.

| Feld | Wert |
|---|---|
| Branch | `claude/serene-volta-snw9q8` |
| Build Pack | `Dockerfile` |
| Base Directory | `/web` |
| Dockerfile Location | `/Dockerfile` |
| Ports Exposes | `80` |
| Domains | `https://obtru.unfovia.com` |

Dann **Deploy**. Prüfung: `https://obtru.unfovia.com` zeigt den goldenen
Kern und oben links „ONLINE“.

## 4. Datenbank

Im Projekt: **+ New** → Databases → **PostgreSQL** (Version 16).

- Name: `obtru-db`. Alles andere so lassen.
- „Make it publicly available“ bleibt **aus**. Die Datenbank ist dann nur
  innerhalb von Coolify erreichbar, nicht aus dem Internet.
- **Start** drücken.
- Die Adresse unter **Postgres URL (internal)** kopieren. Sie beginnt mit
  `postgres://postgres:...`.

Empfohlen: unter **Backups** eine tägliche Sicherung einschalten.

## 5. Server mit der Datenbank verbinden

Beim Server unter **Environment Variables** zwei Einträge anlegen:

| Name | Wert |
|---|---|
| `DATABASE_URL` | die kopierte interne Adresse |
| `DEMO_ANMELDUNG` | `1` (nur in der Test-Umgebung, nie in der echten) |
| `OBTRU_ADMIN_PASSWORT` | ein eigenes, langes Passwort für die Admin-Seite (mindestens 12 Zeichen) |

Das Admin-Passwort denkst du dir selbst aus oder lässt es von einem
Passwort-Manager erzeugen. Es gehört nur in Coolify, nie in den Chat, ins Repo
oder auf einen Screenshot. Sobald es gesetzt ist, kommt man nur noch damit auf
die Admin-Seite (auf der Anmeldeseite unten „ADMIN“).

Dann den Server **Redeploy**. Prüfung:
`https://obtru-api.unfovia.com/gesund` zeigt `"datenbank":"verbunden"`, und
auf `https://obtru.unfovia.com` erscheinen unter der Anmeldung die
Testkonten.

Der Server legt seine Tabellen beim Start selbst an.
