# Bauordner ist das Repo-Hauptverzeichnis.
FROM python:3.13-slim
WORKDIR /app
COPY server/requirements.txt server/requirements.txt
RUN pip install --no-cache-dir -r server/requirements.txt
# Der Browser für die Portale (Etappe 5): nur die schlanke Variante ohne Fenster, mit ihren Systembibliotheken.
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
RUN python -m playwright install --with-deps --only-shell chromium && chmod -R a+rX /ms-playwright
COPY server server
RUN useradd --system obtru
USER obtru
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/gesund')"
CMD ["uvicorn", "server.app:app", "--host", "0.0.0.0", "--port", "8000"]
