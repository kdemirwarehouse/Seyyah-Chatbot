import type { StreamEvent } from "./types";

/** Tek bir SSE bloğunu ("event: x\ndata: {...}") ayrıştırır; geçersizse null. */
export function parseBlock(block: string): StreamEvent | null {
  let event = "message";
  const data: string[] = [];
  for (const raw of block.split("\n")) {
    const line = raw.replace(/\r$/, "");
    if (line.startsWith("event:")) event = line.slice(6).trim();
    else if (line.startsWith("data:")) data.push(line.slice(5).replace(/^ /, ""));
  }
  if (data.length === 0) return null;
  try {
    return { event, data: JSON.parse(data.join("\n")) };
  } catch {
    return null;
  }
}

/**
 * Bir fetch gövdesini (ReadableStream) SSE olaylarına çevirir. Parçalar blok sınırında
 * bölünmüş olsa da (ya da çok baytlı karakter ortasında) doğru çalışır.
 */
export async function* readSSE(body: ReadableStream<Uint8Array>): AsyncGenerator<StreamEvent> {
  const reader = body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";
  try {
    for (;;) {
      const { done, value } = await reader.read();
      buffer += decoder.decode(value, { stream: !done });
      let sep: number;
      while ((sep = buffer.search(/\r?\n\r?\n/)) !== -1) {
        const match = buffer.slice(sep).match(/^\r?\n\r?\n/)!;
        const parsed = parseBlock(buffer.slice(0, sep));
        buffer = buffer.slice(sep + match[0].length);
        if (parsed) yield parsed;
      }
      if (done) break;
    }
    const tail = parseBlock(buffer);
    if (tail) yield tail;
  } finally {
    reader.releaseLock();
  }
}
