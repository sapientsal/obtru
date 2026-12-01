// Das kleine Fenster am Symbol der Erweiterung: zeigt, ob dieser Chrome mit Obtru verbunden ist.
const zeile = document.getElementById("stand");
const trennen = document.getElementById("trennen");

function zeige() {
  chrome.runtime.sendMessage({ art: "stand" }, (antwort) => {
    if (!antwort) return;
    document.getElementById("oeffnen").onclick = () => chrome.tabs.create({ url: antwort.app });
    trennen.hidden = !antwort.gekoppelt;
    if (!antwort.gekoppelt) zeile.textContent = "Noch nicht verbunden. Öffne Obtru, geh zu Anbindungen und tipp auf „Chrome verbinden“.";
    else if (antwort.stand === "verbunden") zeile.innerHTML = '<span class="gut">Verbunden.</span> Obtru öffnet Seiten in der Tab-Gruppe „Obtru“, liest sie nur mit deiner Erlaubnis und klickt nur, was nichts verändert.';
    else zeile.textContent = "Gekoppelt, die Verbindung wird gerade aufgebaut …";
  });
}

/** Die Websites, die Obtru lesen darf, jede mit einem Knopf zum Zurücknehmen. */
async function zeigeSeiten() {
  const eigene = new URL(chrome.runtime.getManifest().host_permissions[0]).origin;
  const erlaubt = ((await chrome.permissions.getAll()).origins || []).filter((muster) => !muster.startsWith(eigene));
  const liste = document.getElementById("seiten");
  document.getElementById("lesen").hidden = erlaubt.length === 0;
  liste.replaceChildren(...erlaubt.map((muster) => {
    const zeile = document.createElement("li");
    const name = document.createElement("span");
    name.textContent = muster.replace(/^https:\/\/(www\.)?/, "").replace(/\/\*$/, "");
    const weg = document.createElement("button");
    weg.textContent = "entfernen";
    weg.onclick = () => chrome.permissions.remove({ origins: [muster] }).then(zeigeSeiten);
    zeile.append(name, weg);
    return zeile;
  }));
}

trennen.onclick = () => chrome.runtime.sendMessage({ art: "trennen" }, zeige);
zeige();
void zeigeSeiten();
setInterval(zeige, 2000);
