// Das kleine Fenster am Symbol der Erweiterung: zeigt, ob dieser Chrome mit Obtru verbunden ist.
const zeile = document.getElementById("stand");
const trennen = document.getElementById("trennen");

function zeige() {
  chrome.runtime.sendMessage({ art: "stand" }, (antwort) => {
    if (!antwort) return;
    document.getElementById("oeffnen").onclick = () => chrome.tabs.create({ url: antwort.app });
    trennen.hidden = !antwort.gekoppelt;
    if (!antwort.gekoppelt) zeile.textContent = "Noch nicht verbunden. Öffne Obtru, geh zu Anbindungen und tipp auf „Chrome verbinden“.";
    else if (antwort.stand === "verbunden") zeile.innerHTML = '<span class="gut">Verbunden.</span> Obtru öffnet Seiten in der Tab-Gruppe „Obtru“.';
    else zeile.textContent = "Gekoppelt, die Verbindung wird gerade aufgebaut …";
  });
}

trennen.onclick = () => chrome.runtime.sendMessage({ art: "trennen" }, zeige);
zeige();
setInterval(zeige, 2000);
