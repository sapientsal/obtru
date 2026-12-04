# 002 Aufbau in Coolify

**Entschieden:** Obtru läuft in Coolify als eigenes Projekt mit drei
getrennten Teilen: Datenbank (PostgreSQL), Server, Web-App. Die
Test-Umgebung baut aus dem Zweig `claude/serene-volta-snw9q8`, die echte
Umgebung später aus `main`.

**Warum:** Jeder Teil ist einzeln sichtbar und neu startbar, die Datenbank
bekommt Coolifys Sicherungen. unfovia und das CRM auf demselben Server
bleiben unberührt, weil Obtru nichts mit ihnen teilt.

**Was seitdem gilt:** Server: `server/Dockerfile` (Bauordner ist das
Repo-Hauptverzeichnis). Web-App: `web/Dockerfile` (Bauordner `web`).
