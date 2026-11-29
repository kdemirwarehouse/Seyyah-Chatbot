import { describe, expect, it } from "vitest";
import { citedNumbers, parseInline, parseMarkdown } from "./markdown";

describe("parseInline", () => {
  it("recognises bold, italic and citations", () => {
    expect(parseInline("**Side** antik kent [1] _not_")).toEqual([
      { type: "bold", text: "Side" },
      { type: "text", text: " antik kent " },
      { type: "cite", n: 1 },
      { type: "text", text: " " },
      { type: "italic", text: "not" },
    ]);
  });

  it("leaves HTML and stray markers as plain text (nothing is interpreted as markup)", () => {
    const nodes = parseInline("<img src=x onerror=alert(1)> snake_case_name");
    expect(nodes.every((n) => n.type === "text" || n.type === "italic")).toBe(true);
    expect(JSON.stringify(nodes)).toContain("<img src=x onerror=alert(1)>");
  });

  it("does not treat [123] or [a] as citations", () => {
    expect(parseInline("[123] [a]")).toEqual([{ type: "text", text: "[123] [a]" }]);
  });
});

describe("parseMarkdown", () => {
  it("builds paragraphs and lists", () => {
    const blocks = parseMarkdown("**Gün 1**\n- Kale [1]\n- Cami [2]\n\nSon not");
    expect(blocks.map((b) => b.type)).toEqual(["paragraph", "list", "paragraph"]);
    const list = blocks[1];
    expect(list.type === "list" && list.items).toHaveLength(2);
  });

  it("joins soft-wrapped lines into one paragraph", () => {
    const [p] = parseMarkdown("birinci satır\nikinci satır");
    expect(p.type === "paragraph" && p.inline).toEqual([{ type: "text", text: "birinci satır ikinci satır" }]);
  });

  it("returns no blocks for empty text", () => {
    expect(parseMarkdown("  \n\n ")).toEqual([]);
  });
});

describe("citedNumbers", () => {
  it("lists unique citation numbers in order", () => {
    expect(citedNumbers("a [2] b [1] c [2]")).toEqual([2, 1]);
  });
});
