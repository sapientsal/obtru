// Was in der Seite selbst läuft (Entscheidung 043, Scheiben 2 und 3): den sichtbaren Text lesen, die Stellen aufzählen,
// die Obtru anklicken darf, und eine davon anklicken. Welche Stellen erlaubt sind, entscheidet dieses Programm, nicht die KI:
// nur was ansehen lässt (Links, Reiter, „mehr anzeigen“), nie was etwas verändert (senden, kaufen, löschen, anmelden).
// Die Funktion wird in die Seite geschickt und darf deshalb nichts von außerhalb benutzen.
function seitenarbeit(auftrag) {
  const GESPERRT = /abmelden|ausloggen|log ?out|sign ?out|löschen|delete|entfernen|remove|kündigen|stornier|cancel|kaufen|bestell|buchen|bezahl|kasse|checkout|buy|order|pay|warenkorb|cart|senden|send|submit|speichern|save|anmelden|einloggen|log ?in|sign ?in|registrier|sign ?up|abonnier|subscribe|abbestell|akzeptier|zustimm|accept|agree|bestätig|confirm|teilen|share|gefällt|like|folgen|follow|download|herunterladen|installier|upload|hochladen/i;
  const ANSEHEN = /mehr|weiter|nächste|vorherige|zurück|details|anzeigen|einblenden|aufklappen|more|next|prev|show|expand|schließen|close|^seite \d+$|^\d+$/i;
  const COOKIES_NEIN = /^(alle )?ablehnen$|nur (technisch )?(notwendige|erforderliche|essenzielle)|^reject( all)?$|^decline$|necessary only/i;
  const hinweis = document.getElementById("obtru-hinweis");
  const eltern = hinweis ? hinweis.parentNode : null;
  if (hinweis) hinweis.remove(); // Obtrus eigenes Schild gehört nicht zum Text der Seite

  const sichtbar = (stelle) => {
    const kasten = stelle.getBoundingClientRect();
    const stil = getComputedStyle(stelle);
    return kasten.width > 3 && kasten.height > 3 && stil.visibility !== "hidden" && stil.display !== "none";
  };
  const beschriftung = (stelle) => (stelle.innerText || stelle.getAttribute("aria-label") || stelle.title || "").replace(/\s+/g, " ").trim().slice(0, 80);

  /** link (führt auf eine andere Seite), knopf (klappt etwas auf) oder null (darf Obtru nicht anklicken). */
  function ordne(stelle, text) {
    if (COOKIES_NEIN.test(text)) return "knopf";
    if (GESPERRT.test(text)) return null;
    if (stelle.tagName === "A" && stelle.href && stelle.href.startsWith("https://")) {
      const ziel = new URL(stelle.href);
      if (GESPERRT.test(ziel.pathname)) return null;
      if (ziel.origin + ziel.pathname + ziel.search !== location.origin + location.pathname + location.search) return "link";
    }
    if (stelle.closest("form") || stelle.disabled) return null; // in Formularen klickt Obtru nichts
    const klappt = stelle.tagName === "SUMMARY" || stelle.getAttribute("role") === "tab" || stelle.hasAttribute("aria-expanded") || stelle.hasAttribute("aria-controls");
    return klappt || ANSEHEN.test(text) ? "knopf" : null;
  }

  function stellen() {
    const liste = [];
    const gesehen = new Set();
    for (const stelle of document.querySelectorAll("a[href], button, summary, [role=tab], [role=button], [aria-expanded]")) {
      if (liste.length >= 120) break;
      if (!sichtbar(stelle)) continue;
      const text = beschriftung(stelle);
      const art = text ? ordne(stelle, text) : null;
      if (!art) continue;
      const ziel = art === "link" ? stelle.href.split("#")[0].slice(0, 400) : "";
      if (gesehen.has(art + text + ziel)) continue;
      gesehen.add(art + text + ziel);
      liste.push({ nr: liste.length + 1, art, text, ziel, stelle });
    }
    return liste;
  }

  let ergebnis;
  if (auftrag.art === "klicke") {
    const gemeint = stellen().find((eintrag) => eintrag.nr === auftrag.stelle);
    if (!gemeint || gemeint.art !== "knopf" || gemeint.text !== auftrag.text) ergebnis = { fehler: "Die Seite hat sich geändert" };
    else {
      gemeint.stelle.scrollIntoView({ block: "center" });
      gemeint.stelle.click();
      ergebnis = {};
    }
  } else if (auftrag.art === "blaettere") {
    window.scrollBy({ top: Math.round(window.innerHeight * 0.9), behavior: "smooth" });
    ergebnis = {};
  } else {
    ergebnis = { adresse: location.href, titel: document.title, text: (document.body ? document.body.innerText : "").slice(0, 40000) };
    if (auftrag.stellen) ergebnis.stellen = stellen().map(({ nr, art, text, ziel }) => ({ nr, art, text, ziel }));
  }
  if (hinweis && eltern) eltern.appendChild(hinweis);
  return ergebnis;
}

/** Das kleine Schild unten rechts: zeigt, dass Obtru hier gerade arbeitet, mit einem Knopf zum Anhalten. */
function zeigeHinweis(text) {
  document.getElementById("obtru-hinweis")?.remove();
  const schild = document.createElement("div");
  schild.id = "obtru-hinweis";
  schild.style.cssText = "position:fixed;right:16px;bottom:16px;z-index:2147483647;display:flex;gap:10px;align-items:center;padding:10px 14px;" +
    "border-radius:12px;background:#0d0f13;color:#e9ebee;font:14px/1.3 system-ui,sans-serif;box-shadow:0 4px 18px rgba(0,0,0,.35);border:1px solid #f2b544";
  const wort = document.createElement("span");
  wort.textContent = text;
  const stopp = document.createElement("button");
  stopp.textContent = "Stopp";
  stopp.style.cssText = "padding:4px 10px;border-radius:8px;border:none;background:#f2b544;color:#1a1300;font:inherit;font-weight:600;cursor:pointer";
  stopp.onclick = () => {
    chrome.runtime.sendMessage({ art: "stopp" });
    wort.textContent = "Obtru hält an.";
    stopp.remove();
  };
  schild.append(wort, stopp);
  document.documentElement.appendChild(schild);
  setTimeout(() => schild.remove(), 8000);
}
