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

Kommt mit den Konten und Firmen dazu (PostgreSQL 16 als eigener Teil im
selben Projekt).
