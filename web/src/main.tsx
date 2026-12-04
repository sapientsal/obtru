import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import "@fontsource/space-grotesk/500.css";
import "@fontsource/space-grotesk/600.css";
import "@fontsource/jetbrains-mono/400.css";
import "@fontsource/fraunces/500.css";
import "@fontsource/fraunces/600.css";
import "./stil.css";
import "./kern.css";
import "./gespraech.css";
import "./gedaechtnis.css";
import "./aufgaben.css";
import "./rahmen.css";
import "./uebersicht.css";
import "./bereich.css";
import "./agenten.css";
import "./anrufe.css";
import "./glas.css";
import "./figur.css";
import "./platz.css";

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { App } from "./App";
import { meldeWorkerAn } from "./push";
import { liesThema, setzeThema } from "./thema";

meldeWorkerAn();
setzeThema(liesThema(), false);

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
