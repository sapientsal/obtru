import { expect, test } from "vitest";

import { erwaehntAnhang, groesse } from "./EntwurfDateien";

test("Größe zum Lesen", () => {
  expect(groesse(300)).toBe("1 KB");
  expect(groesse(820 * 1024)).toBe("820 KB");
  expect(groesse(1.44 * 1024 * 1024)).toBe("1,4 MB");
});

test("Spricht der Text von einem Anhang?", () => {
  expect(erwaehntAnhang("Anbei das ausgefüllte Formular.")).toBe(true);
  expect(erwaehntAnhang("Die Liste finden Sie im Anhang.")).toBe(true);
  expect(erwaehntAnhang("Ich schicke es morgen.")).toBe(false);
});
