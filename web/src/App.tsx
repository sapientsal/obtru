import { useEffect, useState } from "react";

import { Kern } from "./Kern";
import { pruefeServer, type ServerStatus } from "./server";

const TEXT: Record<ServerStatus, string> = {
  prueft: "VERBINDE …",
  online: "ONLINE",
  offline: "SERVER NICHT ERREICHBAR",
};

export function App() {
  const [status, setStatus] = useState<ServerStatus>("prueft");

  useEffect(() => {
    void pruefeServer().then(setStatus);
  }, []);

  return (
    <main className="seite">
      <div className={`statuszeile status-${status}`} role="status">
        <span className="punkt" />
        {TEXT[status]}
      </div>
      <Kern />
      <h1>Obtru</h1>
      <p className="hinweis">DAS GERÜST STEHT</p>
    </main>
  );
}
