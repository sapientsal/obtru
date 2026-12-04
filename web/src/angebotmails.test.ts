import { expect, test } from "vitest";

import { einzelSendenText, freigabeText } from "./AngebotMails";

test("Der Knopf sagt, wie viele Mails rausgehen, und fragt einmal nach", () => {
  expect(freigabeText(23, false)).toBe("Alle 23 freigeben und senden");
  expect(freigabeText(23, true)).toBe("Wirklich 23 Mails an Händler senden?");
  expect(freigabeText(1, true)).toBe("Wirklich 1 Mail an Händler senden?");
});

test("Eine Mail einzeln senden fragt einmal nach", () => {
  expect(einzelSendenText("Allcars-Eu GmbH", false)).toBe("Nur diese Mail senden");
  expect(einzelSendenText("Allcars-Eu GmbH", true)).toBe("Wirklich an Allcars-Eu GmbH senden?");
});
