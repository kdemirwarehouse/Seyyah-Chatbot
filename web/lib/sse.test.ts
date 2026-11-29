import { describe, expect, it } from "vitest";
import { parseBlock, readSSE } from "./sse";

const enc = new TextEncoder();

function streamOf(...chunks: Uint8Array[]): ReadableStream<Uint8Array> {
  return new ReadableStream({
    start(controller) {
      for (const c of chunks) controller.enqueue(c);
      controller.close();
    },
  });
}

async function collect(stream: ReadableStream<Uint8Array>) {
  const out = [];
  for await (const ev of readSSE(stream)) out.push(ev);
  return out;
}

describe("parseBlock", () => {
  it("parses event name and JSON data", () => {
    expect(parseBlock('event: token\ndata: {"t":"Mer"}')).toEqual({ event: "token", data: { t: "Mer" } });
  });

  it("ignores blocks without data or with invalid JSON", () => {
    expect(parseBlock("event: ping")).toBeNull();
    expect(parseBlock("event: token\ndata: {bozuk")).toBeNull();
  });
});

describe("readSSE", () => {
  it("yields events in order", async () => {
    const body = streamOf(
      enc.encode('event: mode\ndata: {"mode":"offline"}\n\nevent: token\ndata: {"t":"a"}\n\n'),
    );
    const events = await collect(body);
    expect(events.map((e) => e.event)).toEqual(["mode", "token"]);
  });

  it("reassembles blocks split across chunks and CRLF separators", async () => {
    const body = streamOf(
      enc.encode('event: token\r\ndata: {"t":"Mer'),
      enc.encode('haba"}\r\n\r\nevent: done\r\ndata: {}\r\n\r\n'),
    );
    const events = await collect(body);
    expect(events).toEqual([
      { event: "token", data: { t: "Merhaba" } },
      { event: "done", data: {} },
    ]);
  });

  it("does not corrupt multi-byte Turkish characters split between chunks", async () => {
    const bytes = enc.encode('event: token\ndata: {"t":"Elazığ"}\n\n');
    const cut = bytes.indexOf(0xc4); // 'ğ' iki baytlı: ortadan böl
    const events = await collect(streamOf(bytes.slice(0, cut + 1), bytes.slice(cut + 1)));
    expect(events[0].data).toEqual({ t: "Elazığ" });
  });

  it("flushes a final block that has no trailing blank line", async () => {
    const events = await collect(streamOf(enc.encode('event: done\ndata: {"mode":"llm"}')));
    expect(events).toEqual([{ event: "done", data: { mode: "llm" } }]);
  });
});
