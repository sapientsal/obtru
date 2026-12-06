import { expect, test } from "vitest";

import { alsBytes, geraetName, pushLage } from "./push";

test("öffentlicher Schlüssel als Bytes", () => {
  expect([...alsBytes("AQID_-8")]).toEqual([1, 2, 3, 255, 239]);
});

test("Gerätename", () => {
  expect(geraetName("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Mobile/15E148 Safari/604.1")).toBe("iPhone");
  expect(geraetName("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131.0 Safari/537.36")).toBe("Mac · Chrome");
});

test("am iPhone nur vom Home-Bildschirm", () => {
  const fenster = (alsApp: boolean) => ({ matchMedia: () => ({ matches: alsApp }), PushManager: {}, Notification: {} }) as unknown as Window;
  const iphone = { userAgent: "iPhone", serviceWorker: {} } as unknown as Navigator;
  expect(pushLage(iphone, fenster(false))).toBe("ios_installieren");
  expect(pushLage(iphone, fenster(true))).toBe("geht");
  expect(pushLage({ userAgent: "Mac" } as Navigator, { matchMedia: () => ({ matches: false }) } as unknown as Window)).toBe("nicht_moeglich");
});
