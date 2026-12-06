/* Obtru: Mitteilungen aufs Handy (Entscheidung 035).
   Der Server schickt nur einen kurzen Hinweis: titel, text, ziel (wohin ein Tipp führt). */

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (ereignis) => ereignis.waitUntil(self.clients.claim()));

self.addEventListener("push", (ereignis) => {
  let daten = {};
  try {
    daten = ereignis.data ? ereignis.data.json() : {};
  } catch {
    daten = { titel: "Obtru", text: ereignis.data ? ereignis.data.text() : "" };
  }
  ereignis.waitUntil(self.registration.showNotification(daten.titel || "Obtru", {
    body: daten.text || "",
    icon: "/symbol-192.png",
    badge: "/symbol-192.png",
    tag: daten.art || "obtru",
    data: { ziel: daten.ziel || "heute" },
  }));
});

self.addEventListener("notificationclick", (ereignis) => {
  ereignis.notification.close();
  const ziel = (ereignis.notification.data && ereignis.notification.data.ziel) || "heute";
  ereignis.waitUntil((async () => {
    const fenster = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
    for (const f of fenster) {
      if ("focus" in f) {
        f.postMessage({ art: "ziel", ziel });
        return f.focus();
      }
    }
    return self.clients.openWindow(`/?ziel=${encodeURIComponent(ziel)}`);
  })());
});
