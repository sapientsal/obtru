import { useState } from "react";

import { frage } from "./server";

/** Hält einen Lauf an oder, ohne laufId, alle eigenen Läufe. Beim Senden nach der aktuellen Mail. */
export function StoppKnopf({ schluessel, laufId, text = "Stoppen", fertig }: { schluessel: string; laufId?: string; text?: string; fertig?: () => void }) {
  const [stand, setStand] = useState<"" | "laeuft" | "fehler">("");
  const stoppe = async () => {
    setStand("laeuft");
    try {
      await frage(laufId ? `/agenten/laeufe/${laufId}/stopp` : "/agenten/stopp", { methode: "POST", schluessel });
      setStand("");
      fertig?.();
    } catch {
      setStand("fehler");
    }
  };
  return (
    <button type="button" className="gefahr klein stopp" disabled={stand === "laeuft"} onClick={() => void stoppe()}>
      {stand === "laeuft" ? "Halte an …" : stand === "fehler" ? "Läuft nicht mehr" : `■ ${text}`}
    </button>
  );
}
