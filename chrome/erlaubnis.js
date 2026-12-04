// Das kleine Fenster, in dem die Person das Lesen einer Website erlaubt. Danach fragt Chrome selbst noch einmal.
const herkunft = new URLSearchParams(location.search).get("seite") || "";
let rechner = "";
try {
  const adresse = new URL(herkunft);
  if (adresse.protocol === "https:") rechner = adresse.hostname;
} catch {
  rechner = "";
}
document.getElementById("seite").textContent = rechner.replace(/^www\./, "") || "dieser Website";
document.getElementById("nein").onclick = () => window.close();
document.getElementById("ja").onclick = () => {
  if (!rechner) return window.close();
  chrome.permissions.request({ origins: ["https://" + rechner + "/*"] }).then(() => window.close(), () => window.close());
};
