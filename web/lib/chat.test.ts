import { describe, expect, it } from "vitest";
import { applyEvent } from "./chat";
import type { ChatMessage, Source } from "./types";

const base: ChatMessage = { id: "a", role: "assistant", content: "", sources: [], streaming: true };

describe("applyEvent", () => {
  it("appends streamed tokens", () => {
    let m = applyEvent(base, { event: "token", data: { t: "Mer" } });
    m = applyEvent(m, { event: "token", data: { t: "haba" } });
    expect(m.content).toBe("Merhaba");
  });

  it("stores mode, notice, sources and errors", () => {
    const src = [{ n: 1, title: "Side Antik Kenti" }] as unknown as Source[];
    expect(applyEvent(base, { event: "mode", data: { mode: "offline" } }).mode).toBe("offline");
    expect(applyEvent(base, { event: "notice", data: { message: "kota doldu" } }).notice).toBe("kota doldu");
    expect(applyEvent(base, { event: "sources", data: src }).sources).toEqual(src);
    expect(applyEvent(base, { event: "error", data: {} }).error).toBe("Bir hata oluştu.");
  });

  it("ignores unknown events and malformed payloads without throwing", () => {
    expect(applyEvent(base, { event: "tool", data: { name: "search_guide" } })).toBe(base);
    expect(applyEvent(base, { event: "token", data: null }).content).toBe("");
    expect(applyEvent(base, { event: "sources", data: "bozuk" }).sources).toEqual([]);
  });
});
