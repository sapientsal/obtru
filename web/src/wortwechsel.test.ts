import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";
import { Wortwechsel } from "./Wortwechsel";

const zeige = (e: Parameters<typeof Wortwechsel>[0]) => renderToStaticMarkup(createElement(Wortwechsel, e));

test("frühere Wechsel stehen getrennt: erst die Person, dann Obtru", () => {
  const bild = zeige({ verlauf: [{ du: "Was steht heute an?", obtru: "Zwei Termine." }, { du: "", obtru: "Guten Morgen." }], gehoert: "", woerter: [], hell: 0 });
  expect(bild.match(/class="wechsel"/g)).toHaveLength(2);
  expect(bild.indexOf("Was steht heute an?")).toBeLessThan(bild.indexOf("Zwei Termine."));
  expect(bild.match(/class="du"/g)).toHaveLength(1);          // ohne eigene Worte keine leere Blase
  expect(bild).not.toContain("wechsel jetzt");
});

test("der laufende Wechsel ist hervorgehoben und zeigt, wie weit Obtru gesprochen hat", () => {
  const bild = zeige({ verlauf: [], gehoert: "Schreib Omar", woerter: ["Mach", "ich", "gleich."], hell: 2 });
  expect(bild).toContain("wechsel jetzt");
  expect(bild.match(/class="gesprochen"/g)).toHaveLength(2);
});

test("solange Obtru noch nichts sagt, steht nur, was gehört wurde", () => {
  const bild = zeige({ verlauf: [], gehoert: "Schreib Omar", woerter: [], hell: 0 });
  expect(bild).toContain("Schreib Omar");
  expect(bild).not.toContain("class=\"obtru\"");
});
