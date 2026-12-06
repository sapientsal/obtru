import { frage } from "./server";

/** Der öffentliche Schlüssel des Servers (Base64url) als Bytes, so wie pushManager.subscribe ihn will. */
export function alsBytes(text: string): Uint8Array {
  const roh = atob((text + "=".repeat((4 - (text.length % 4)) % 4)).replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(roh, (z) => z.charCodeAt(0));
}

export type PushLage = "geht" | "ios_installieren" | "nicht_moeglich";

/** Ob dieses Gerät Mitteilungen bekommen kann. Am iPhone nur, wenn Obtru auf dem Home-Bildschirm liegt. */
export function pushLage(nav: Navigator = navigator, fenster: Window = window): PushLage {
  const ios = /iPhone|iPad|iPod/.test(nav.userAgent);
  const alsApp = fenster.matchMedia?.("(display-mode: standalone)").matches || (nav as Navigator & { standalone?: boolean }).standalone === true;
  if (ios && !alsApp) return "ios_installieren";
  return "serviceWorker" in nav && "PushManager" in fenster && "Notification" in fenster ? "geht" : "nicht_moeglich";
}

/** Wie das Gerät in der Liste heißt, etwa „iPhone“ oder „Mac · Chrome“. */
export function geraetName(ua: string = navigator.userAgent): string {
  const geraet = /iPhone/.test(ua) ? "iPhone" : /iPad/.test(ua) ? "iPad" : /Android/.test(ua) ? "Android" : /Mac OS X/.test(ua) ? "Mac" : /Windows/.test(ua) ? "Windows" : "Gerät";
  const browser = /Edg\//.test(ua) ? "Edge" : /Chrome\//.test(ua) ? "Chrome" : /Firefox\//.test(ua) ? "Firefox" : /Safari\//.test(ua) ? "Safari" : "";
  return browser && geraet !== "iPhone" && geraet !== "iPad" ? `${geraet} · ${browser}` : geraet;
}

/** Den Service Worker anmelden. Er zeigt Mitteilungen auch, wenn Obtru geschlossen ist. */
export function meldeWorkerAn(): void {
  if ("serviceWorker" in navigator) void navigator.serviceWorker.register("/sw.js").catch(() => undefined);
}

/** Dieses Gerät beim Server für Mitteilungen anmelden. Fragt einmal um Erlaubnis. */
export async function schalteEin(schluessel: string, oeffentlich: string): Promise<void> {
  if ((await Notification.requestPermission()) !== "granted") {
    throw new Error("Mitteilungen sind für Obtru nicht erlaubt. Du kannst das in den Einstellungen des Geräts ändern.");
  }
  const arbeiter = await navigator.serviceWorker.register("/sw.js");
  await navigator.serviceWorker.ready;
  const abo = (await arbeiter.pushManager.getSubscription())
    ?? await arbeiter.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: alsBytes(oeffentlich) as BufferSource });
  const roh = abo.toJSON();
  await frage("/mitteilungen/abo", { methode: "POST", schluessel,
    daten: { endpunkt: roh.endpoint, p256dh: roh.keys?.p256dh, auth: roh.keys?.auth, geraet: geraetName() } });
}

/** Das Abo dieses Geräts, falls es eines gibt. */
export async function eigenesAbo(): Promise<PushSubscription | null> {
  if (!("serviceWorker" in navigator)) return null;
  const arbeiter = await navigator.serviceWorker.getRegistration();
  return (await arbeiter?.pushManager.getSubscription()) ?? null;
}

/** Dieses Gerät abmelden. */
export async function schalteAus(schluessel: string): Promise<void> {
  const abo = await eigenesAbo();
  if (!abo) return;
  const roh = abo.toJSON();
  await frage("/mitteilungen/abo/weg", { methode: "POST", schluessel,
    daten: { endpunkt: roh.endpoint, p256dh: roh.keys?.p256dh, auth: roh.keys?.auth } }).catch(() => undefined);
  await abo.unsubscribe();
}
