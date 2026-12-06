// Läuft nur auf der Obtru-App. Reicht den Koppel-Code der angemeldeten App an die Erweiterung weiter und sagt der App,
// dass die Erweiterung da ist. Liest nichts von der Seite und läuft auf keiner anderen Website.
(() => {
  const anApp = (meldung) => window.postMessage({ quelle: "obtru-erweiterung", ...meldung }, window.location.origin);
  const melde = () => anApp({ art: "da", version: chrome.runtime.getManifest().version });

  window.addEventListener("message", (ereignis) => {
    if (ereignis.source !== window || ereignis.origin !== window.location.origin) return;
    const daten = ereignis.data;
    if (!daten || daten.quelle !== "obtru-app") return;
    if (daten.art === "da?") melde();
    if (daten.art === "koppeln" && typeof daten.code === "string") {
      chrome.runtime.sendMessage({ art: "koppeln", code: daten.code }, (antwort) => {
        const fehler = chrome.runtime.lastError ? "Die Erweiterung antwortet nicht. Lade die Seite neu." : antwort && antwort.fehler;
        anApp(fehler ? { art: "fehler", text: fehler } : { art: "gekoppelt" });
      });
    }
  });
  melde();
})();
