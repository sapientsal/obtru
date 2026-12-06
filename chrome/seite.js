// Was in der Seite selbst läuft (Entscheidung 043, Scheiben 2 bis 4): den sichtbaren Text lesen, die Stellen aufzählen,
// eine anklicken, ein Feld ausfüllen. Jede Stelle bekommt hier ihre Art, nicht von der KI: link und knopf lassen nur
// ansehen; feld ist ein Feld zum Ausfüllen; aktion schickt ab oder verändert etwas und läuft nur mit dem Ja der Person
// (das prüft der Server). Passwort- und Kartenfelder liest und füllt Obtru nie.
// Die Funktion wird in die Seite geschickt und darf deshalb nichts von außerhalb benutzen.
function seitenarbeit(auftrag) {
  const GESPERRT = /abmelden|ausloggen|log ?out|sign ?out|löschen|delete|entfernen|remove|kündigen|stornier|cancel|kaufen|bestell|buchen|bezahl|kasse|checkout|buy|order|pay|warenkorb|cart|senden|send|submit|speichern|save|anmelden|einloggen|log ?in|sign ?in|registrier|sign ?up|abonnier|subscribe|abbestell|akzeptier|zustimm|accept|agree|bestätig|confirm|teilen|share|gefällt|like|folgen|follow|download|herunterladen|installier|upload|hochladen/i;
  const ANSEHEN = /mehr|weiter|nächste|vorherige|zurück|details|anzeigen|einblenden|aufklappen|more|next|prev|show|expand|schließen|close|^seite \d+$|^\d+$/i;
  const COOKIES_NEIN = /^(alle )?ablehnen$|nur (technisch )?(notwendige|erforderliche|essenzielle)|^reject( all)?$|^decline$|necessary only/i;
  const GEHEIM = /pass|pwd|kennwort|card|karte|cvv|cvc|iban|\btan\b|\bpin\b|one-time|otp|sicherheitscode/i; // solche Felder liest und füllt Obtru nie
  const TEXTFELDER = ["text", "search", "email", "tel", "url", "number", "date", "time", "datetime-local", "month", "week"];
  const hinweis = document.getElementById("obtru-hinweis");
  const eltern = hinweis ? hinweis.parentNode : null;
  if (hinweis) hinweis.remove(); // Obtrus eigenes Schild gehört nicht zum Text der Seite

  const kurz = (text, laenge) => String(text || "").replace(/\s+/g, " ").trim().slice(0, laenge);
  const sichtbar = (stelle) => {
    const kasten = stelle.getBoundingClientRect();
    const stil = getComputedStyle(stelle);
    return kasten.width > 3 && kasten.height > 3 && stil.visibility !== "hidden" && stil.display !== "none";
  };
  const bild = (stelle) => stelle.querySelector && stelle.querySelector("img[alt], svg title");
  const beschriftung = (stelle) => kurz(stelle.innerText || stelle.getAttribute("aria-label") || stelle.title || (bild(stelle) && (bild(stelle).alt || bild(stelle).textContent)) || stelle.value, 80);

  /** Was für ein Feld das ist: text, auswahl, haken. null: kein Feld, das Obtru ausfüllt (Passwort, Karte, Datei, versteckt). */
  function feldsorte(stelle) {
    const kennung = [stelle.name, stelle.id, stelle.autocomplete, stelle.getAttribute("aria-label"), stelle.placeholder].join(" ");
    if (stelle.disabled || stelle.readOnly || stelle.getAttribute("aria-disabled") === "true" || GEHEIM.test(kennung) || /^cc-/.test(stelle.autocomplete || "")) return null;
    if (stelle.tagName === "TEXTAREA" || frei(stelle)) return "text";
    if (stelle.tagName === "SELECT") return "auswahl";
    if (stelle.tagName !== "INPUT") return null;
    if (stelle.type === "checkbox" || stelle.type === "radio") return "haken";
    return TEXTFELDER.includes(stelle.type) ? "text" : null;
  }
  const schild = (stelle) => {
    const etikett = stelle.labels && stelle.labels[0];
    if (!etikett) return "";
    const eigen = [...etikett.childNodes].filter((knoten) => knoten.nodeType === 3).map((knoten) => knoten.textContent).join(" ").trim();
    return eigen || etikett.innerText; // nur die Worte des Etiketts, nicht die Auswahl darin
  };
  const frei = (stelle) => stelle.isContentEditable || stelle.getAttribute("role") === "textbox"; // ein eigenes Textfeld der Seite, kein <input>
  /** Der Name eines Felds ohne eigenes Etikett: worauf es per aria-labelledby zeigt, sonst der Text direkt davor. */
  function umfeld(stelle) {
    const zeigtAuf = (stelle.getAttribute("aria-labelledby") || "").split(/\s+/).map((kennung) => document.getElementById(kennung)).filter(Boolean);
    if (zeigtAuf.length) return zeigtAuf.map((eins) => eins.innerText).join(" ");
    for (let eltern = stelle.parentElement, runde = 0; eltern && runde < 3; eltern = eltern.parentElement, runde += 1) {
      const etikett = eltern.querySelector("label, legend, [class*=label i]");
      if (etikett && !etikett.contains(stelle) && etikett.innerText.trim()) return etikett.innerText;
    }
    return "";
  }
  const feldname = (stelle) => kurz(stelle.getAttribute("aria-label") || schild(stelle) || stelle.placeholder || stelle.getAttribute("data-placeholder") || stelle.title || umfeld(stelle) || stelle.name, 80);

  /** link (führt auf eine andere Seite), knopf (klappt etwas auf), aktion (schickt ab oder verändert: nur mit Ja) oder null. */
  function ordne(stelle, text) {
    if (COOKIES_NEIN.test(text)) return "knopf";
    const istLink = stelle.tagName === "A" && stelle.href && stelle.href.startsWith("https://");
    if (istLink && !GESPERRT.test(text) && !GESPERRT.test(new URL(stelle.href).pathname)) {
      const ziel = new URL(stelle.href);
      if (ziel.origin + ziel.pathname + ziel.search !== location.origin + location.pathname + location.search) return "link";
    }
    if (stelle.disabled) return null;
    // Ein Eintrag in einem aufgeklappten Menü führt nur weiter (etwa „Buchungen & Reisen“ im Kontomenü); Abmelden, Löschen und Kaufen bleiben gesperrt.
    const imMenue = ["menuitem", "option"].includes(stelle.getAttribute("role")) || Boolean(stelle.closest("[role=menu], [role=listbox]"));
    const klappt = imMenue || stelle.tagName === "SUMMARY" || stelle.getAttribute("role") === "tab" || stelle.hasAttribute("aria-expanded") || stelle.hasAttribute("aria-controls");
    if (!GESPERRT.test(text) && !stelle.closest("form") && !istLink && (klappt || ANSEHEN.test(text))) return "knopf";
    return "aktion";
  }

  const ueberschriften = [...document.querySelectorAll("h1, h2, h3, h4, legend")].filter(sichtbar);
  /** Wo auf der Seite eine Stelle sitzt, damit Obtru den Aufbau versteht, ohne die Seite zu sehen. */
  function wo(stelle) {
    if (stelle.closest("dialog, [role=dialog], [aria-modal=true]")) return "Fenster im Vordergrund";
    if (stelle.closest("[role=menu], [role=listbox], [popover]:popover-open")) return "aufgeklapptes Menü";
    if (stelle.closest("nav, [role=navigation]")) return "Navigation";
    if (stelle.closest("header")) return "Kopf";
    if (stelle.closest("footer")) return "Fuß";
    let unter = "";
    for (const kopf of ueberschriften) {
      if (kopf.compareDocumentPosition(stelle) & Node.DOCUMENT_POSITION_FOLLOWING) unter = kurz(kopf.innerText, 40);
      else break;
    }
    return (stelle.closest("form") ? "Formular" : "Inhalt") + (unter ? " unter „" + unter + "“" : "");
  }

  function stellen() {
    const liste = [];
    const gesehen = new Set();
    // Was gerade aufgeklappt im Vordergrund liegt (Menü, Fenster), zuerst: Viele Seiten hängen es ganz ans Ende, hinter hunderte andere Stellen.
    const VORN = "dialog[open], [role=dialog], [aria-modal=true], [role=menu], [role=listbox], [popover]:popover-open";
    const alle = [...document.querySelectorAll("a[href], button, summary, input, textarea, select, [role=tab], [role=button], [role=menuitem], [role=option], [role=link], [role=textbox], [contenteditable=true], [contenteditable=''], [aria-expanded]")];
    const vorn = alle.filter((stelle) => stelle.closest(VORN));
    for (const stelle of [...vorn, ...alle.filter((eine) => !vorn.includes(eine))]) {
      if (liste.length >= 220) break;
      if (!sichtbar(stelle)) continue;
      const istFeld = frei(stelle) || (["INPUT", "TEXTAREA", "SELECT"].includes(stelle.tagName) && !["submit", "button", "image", "reset"].includes(stelle.type));
      const eintrag = { art: null, text: "", ziel: "", stelle };
      if (istFeld) {
        eintrag.sorte = feldsorte(stelle);
        eintrag.text = feldname(stelle);
        if (!eintrag.sorte || !eintrag.text) continue;
        eintrag.art = "feld";
        eintrag.suche = stelle.type === "search" || stelle.getAttribute("role") === "searchbox" || Boolean(stelle.closest("[role=search]")) || /^(q|s|search|suche|query)$/i.test(stelle.name || "");
        if (eintrag.sorte === "haken") eintrag.wert = stelle.checked ? "an" : "aus";
        else if (eintrag.sorte === "auswahl") {
          eintrag.wert = kurz(stelle.selectedOptions[0] && stelle.selectedOptions[0].text, 80);
          eintrag.optionen = [...stelle.options].slice(0, 25).map((wahl) => kurz(wahl.text, 60));
        } else eintrag.wert = kurz(frei(stelle) ? stelle.innerText : stelle.value, 120);
        if (stelle.getAttribute("role") === "combobox" || stelle.getAttribute("aria-autocomplete")) eintrag.vorschlaege = true; // beim Tippen klappt eine Liste auf
      } else {
        eintrag.text = beschriftung(stelle);
        eintrag.art = eintrag.text ? ordne(stelle, eintrag.text) : null;
        if (!eintrag.art) continue;
        if (eintrag.art === "link") eintrag.ziel = stelle.href.split("#")[0].slice(0, 400);
        // Schickt diese Stelle etwas ab? In einem Formular oder als Absende-Knopf ja; eine Karte oder ein Knopf im Inhalt nicht.
        if (eintrag.art === "aktion") eintrag.sendet = Boolean(stelle.closest("form")) || stelle.type === "submit" || stelle.getAttribute("role") === "switch";
        // Der Knopf einer reinen Suche (Suchleiste mit einem einzigen Feld): Suchen ist Ansehen und braucht kein Ja.
        if (eintrag.art === "aktion" && eintrag.sendet) {
          const rahmen = stelle.closest("[role=search], form");
          const felder = rahmen ? rahmen.querySelectorAll("input:not([type=hidden]):not([type=submit]):not([type=button]), textarea, select") : [];
          eintrag.suche = felder.length === 1 && (Boolean(stelle.closest("[role=search]")) || felder[0].type === "search"
            || felder[0].getAttribute("role") === "searchbox" || /^(q|s|search|suche|query)$/i.test(felder[0].name || ""));
        }
      }
      const schluessel = eintrag.art + eintrag.text + eintrag.ziel + (istFeld ? liste.length : "");
      if (gesehen.has(schluessel)) continue;
      gesehen.add(schluessel);
      liste.push({ nr: liste.length + 1, wo: wo(stelle), ...eintrag });
    }
    return liste;
  }

  /** Trägt einen Wert so ein, dass auch Seiten es merken, die jede Eingabe selbst verfolgen. */
  function trageEin(gemeint, wert) {
    const feld = gemeint.stelle;
    feld.scrollIntoView({ block: "center" });
    feld.focus();
    if (gemeint.sorte === "haken") {
      if (feld.checked !== (wert === "an")) feld.click();
      return null;
    }
    if (gemeint.sorte === "auswahl") {
      const wahl = [...feld.options].find((eine) => kurz(eine.text, 60).toLowerCase() === wert.toLowerCase() || eine.value === wert);
      if (!wahl) return "Diese Auswahl gibt es nicht";
      feld.value = wahl.value;
    } else if (frei(feld)) {
      feld.textContent = wert;
    } else {
      const vorlage = feld.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
      Object.getOwnPropertyDescriptor(vorlage, "value").set.call(feld, wert);
    }
    feld.dispatchEvent(new Event("input", { bubbles: true }));
    feld.dispatchEvent(new Event("change", { bubbles: true }));
    return null;
  }

  /** Die gemeinte Stelle: nach Nummer und Text. Hat sich die Zählung verschoben (etwa weil eine Liste aufklappte), die eine Stelle mit diesem Text. */
  function finde(nummer, text, feld) {
    const liste = stellen();
    const nachNummer = liste.find((eintrag) => eintrag.nr === nummer);
    if (nachNummer && nachNummer.text === text) return nachNummer;
    const gleiche = liste.filter((eintrag) => eintrag.text === text && (eintrag.art === "feld") === feld);
    return gleiche.length === 1 ? gleiche[0] : null;
  }

  let ergebnis;
  if (auftrag.art === "markiere") {
    // Für das Bildschirmfoto: an jede sichtbare Stelle ihre Nummer schreiben, damit Bild und Liste zusammenpassen.
    const marken = document.createElement("div");
    marken.id = "obtru-marken";
    marken.style.cssText = "position:fixed;inset:0;z-index:2147483646;pointer-events:none";
    const erlaubt = auftrag.handeln ? ["link", "knopf", "feld", "aktion"] : ["link", "knopf"];
    for (const eintrag of stellen().filter((eine) => erlaubt.includes(eine.art))) {
      const kasten = eintrag.stelle.getBoundingClientRect();
      if (kasten.bottom < 0 || kasten.top > innerHeight || kasten.right < 0 || kasten.left > innerWidth || marken.childElementCount >= 80) continue;
      const marke = document.createElement("span");
      const nummer = auftrag.nummern ? auftrag.nummern[eintrag.nr] : eintrag.nr; // in eingebetteten Fenstern: die Nummer auf der ganzen Seite
      if (!nummer) continue;
      marke.textContent = nummer;
      marke.style.cssText = "position:absolute;left:" + Math.max(0, kasten.left - 2) + "px;top:" + Math.max(0, kasten.top - 2) + "px;padding:0 3px;border-radius:4px;" +
        "background:#1f5c45;color:#fff;font:700 11px/14px system-ui,sans-serif;box-shadow:0 0 0 1px #fff";
      marken.appendChild(marke);
    }
    document.documentElement.appendChild(marken);
    ergebnis = {};
  } else if (auftrag.art === "entmarkiere") {
    document.getElementById("obtru-marken")?.remove();
    ergebnis = {};
  } else if (auftrag.art === "ort" || auftrag.art === "stimmt") {
    // Für echte Maus und Tastatur: wo die Stelle liegt, ob nichts sie verdeckt, und danach, ob der Wert angekommen ist.
    const gemeint = finde(auftrag.stelle, auftrag.text, auftrag.art === "stimmt" || Boolean(auftrag.leeren));
    if (!gemeint || gemeint.art === "link") ergebnis = { fehler: "Die Seite hat sich geändert" };
    else if (auftrag.art === "stimmt") ergebnis = { stimmt: (frei(gemeint.stelle) ? gemeint.stelle.innerText.trim() : gemeint.stelle.value) === auftrag.wert };
    else {
      gemeint.stelle.scrollIntoView({ block: "center", behavior: "instant" });
      const kasten = gemeint.stelle.getBoundingClientRect();
      const [x, y] = [Math.round(kasten.left + kasten.width / 2), Math.round(kasten.top + kasten.height / 2)];
      const oben = document.elementFromPoint(x, y);
      const offen = Boolean(oben) && (oben === gemeint.stelle || gemeint.stelle.contains(oben) || oben.contains(gemeint.stelle));
      if (auftrag.leeren && gemeint.sorte === "text" && (offen || window !== top)) {
        gemeint.stelle.focus(); // den alten Inhalt markieren, damit die echte Tastatur ihn ersetzt
        if (frei(gemeint.stelle)) getSelection().selectAllChildren(gemeint.stelle);
        else gemeint.stelle.select();
      }
      ergebnis = { x, y, frei: offen, sorte: gemeint.sorte || "", art: gemeint.art };
    }
  } else if (auftrag.art === "klicke" || auftrag.art === "tippe") {
    const gemeint = finde(auftrag.stelle, auftrag.text, auftrag.art === "tippe");
    const sorte = auftrag.art === "tippe" ? "feld" : auftrag.sorte || "knopf";
    if (!gemeint || gemeint.art !== sorte || gemeint.art === "link") ergebnis = { fehler: "Die Seite hat sich geändert" };
    else if (auftrag.art === "klicke") {
      gemeint.stelle.scrollIntoView({ block: "center" });
      gemeint.stelle.click();
      ergebnis = {};
    } else {
      const panne = trageEin(gemeint, String(auftrag.wert || ""));
      ergebnis = panne ? { fehler: panne } : {};
      if (!panne && auftrag.absenden) {
        if (gemeint.stelle.form) gemeint.stelle.form.requestSubmit();
        else for (const art of ["keydown", "keypress", "keyup"]) gemeint.stelle.dispatchEvent(new KeyboardEvent(art, { key: "Enter", code: "Enter", keyCode: 13, bubbles: true }));
      }
    }
  } else if (auftrag.art === "blaettere") {
    window.scrollBy({ top: Math.round(window.innerHeight * 0.9), behavior: "smooth" });
    ergebnis = {};
  } else {
    ergebnis = { adresse: location.href, titel: document.title, text: (document.body ? document.body.innerText : "").slice(0, 40000), gross: innerWidth > 120 && innerHeight > 80 };
    if (auftrag.stellen) {
      const erlaubt = auftrag.handeln ? ["link", "knopf", "feld", "aktion"] : ["link", "knopf"]; // die Nummern bleiben in beiden Fällen gleich
      ergebnis.stellen = stellen().filter((eintrag) => erlaubt.includes(eintrag.art)).map(({ stelle, ...rest }) => rest);
      ergebnis.bilder = [...document.querySelectorAll("img[alt]")].filter((eins) => eins.alt.trim() && sichtbar(eins)).slice(0, 25).map((eins) => kurz(eins.alt, 60));
    }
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
