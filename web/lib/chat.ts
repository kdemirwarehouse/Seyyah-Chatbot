import type { ChatMessage, ChatMode, Source, StreamEvent } from "./types";

const asRecord = (v: unknown): Record<string, unknown> =>
  typeof v === "object" && v !== null && !Array.isArray(v) ? (v as Record<string, unknown>) : {};

/** Bir SSE olayını asistan mesajına uygular (saf fonksiyon; bileşenden bağımsız test edilir). */
export function applyEvent(message: ChatMessage, ev: StreamEvent): ChatMessage {
  switch (ev.event) {
    case "token":
      return { ...message, content: message.content + String(asRecord(ev.data).t ?? "") };
    case "sources":
      return { ...message, sources: Array.isArray(ev.data) ? (ev.data as Source[]) : message.sources };
    case "mode":
      return { ...message, mode: asRecord(ev.data).mode as ChatMode };
    case "notice":
      return { ...message, notice: String(asRecord(ev.data).message ?? "") };
    case "error":
      return { ...message, error: String(asRecord(ev.data).message ?? "Bir hata oluştu.") };
    default:
      return message; // tool, done ve bilinmeyen olaylar görünümü değiştirmez
  }
}
