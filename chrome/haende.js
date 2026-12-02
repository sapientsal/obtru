// Augen und Hände (Entscheidung 046): Obtru sieht die Seite als Bild, sichert sie als PDF und bedient Maus und Tastatur echt.
// Dafür hängt sich die Erweiterung über die Debugger-Schnittstelle von Chrome an den Obtru-Tab, und nur an ihn.
// Chrome zeigt dabei oben einen Balken. Bricht die Person dort ab, gilt das als Stopp. Nach der Aufgabe löst sich Obtru wieder.
const angehaengt = new Set();

chrome.debugger.onDetach.addListener((quelle, grund) => {
  angehaengt.delete(quelle.tabId);
  if (grund === "canceled_by_user") gestopptBis = Date.now() + 15000; // „Abbrechen“ im Balken von Chrome
});

async function haengeAn(nummer) {
  if (angehaengt.has(nummer)) return;
  await chrome.debugger.attach({ tabId: nummer }, "1.3");
  angehaengt.add(nummer);
}

let ruhe = null;

async function befehl(nummer, name, werte) {
  await haengeAn(nummer);
  clearTimeout(ruhe);
  ruhe = setTimeout(() => void loeseHaende(), 45000); // tut Obtru eine Weile nichts, lässt er den Browser von selbst los
  return chrome.debugger.sendCommand({ tabId: nummer }, name, werte || {});
}

/** Löst Obtru von allen Tabs. Der Balken von Chrome verschwindet. */
async function loeseHaende() {
  for (const nummer of [...angehaengt]) await chrome.debugger.detach({ tabId: nummer }).catch(() => undefined);
  angehaengt.clear();
}

/** Das Bild dessen, was die Person gerade sieht, als JPEG in Base64. Höchstens 1100 Punkte breit, damit es klein bleibt. */
async function foto(nummer) {
  const { cssVisualViewport: sicht } = await befehl(nummer, "Page.getLayoutMetrics");
  const mass = Math.min(1, 1100 / Math.max(1, sicht.clientWidth));
  const bild = await befehl(nummer, "Page.captureScreenshot", {
    format: "jpeg", quality: 55, clip: { x: sicht.pageX, y: sicht.pageY, width: sicht.clientWidth, height: sicht.clientHeight, scale: mass },
  });
  return bild.data;
}

/** Die ganze Seite als PDF in Base64, so wie „Drucken, als PDF speichern“. */
async function alsPdf(nummer) {
  const blatt = await befehl(nummer, "Page.printToPDF", { printBackground: true });
  if (blatt.data.length > 15000000) throw new Error("Die Seite ist als PDF zu groß");
  return blatt.data;
}

/** Ein echter Mausklick an einer Stelle des sichtbaren Ausschnitts. */
async function klickeEcht(nummer, x, y) {
  const maus = { x, y, button: "left", clickCount: 1 };
  await befehl(nummer, "Input.dispatchMouseEvent", { type: "mouseMoved", x, y });
  await befehl(nummer, "Input.dispatchMouseEvent", { ...maus, type: "mousePressed" });
  await befehl(nummer, "Input.dispatchMouseEvent", { ...maus, type: "mouseReleased" });
}

/** Text so eingeben, wie ihn die Tastatur eingibt: Die Seite merkt jede Eingabe. */
const tippeEcht = (nummer, text) => befehl(nummer, "Input.insertText", { text });

async function drueckeEnter(nummer) {
  const taste = { key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, nativeVirtualKeyCode: 13 };
  await befehl(nummer, "Input.dispatchKeyEvent", { ...taste, type: "keyDown", text: "\r" });
  await befehl(nummer, "Input.dispatchKeyEvent", { ...taste, type: "keyUp" });
}
