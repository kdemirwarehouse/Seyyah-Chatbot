"use client";

import { useCallback, useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { ApiError, chatStream, getHealth, type Turn } from "@/lib/api";
import { applyEvent } from "@/lib/chat";
import type { ChatMessage, ChatMode } from "@/lib/types";
import { MessageView } from "./MessageView";

const EXAMPLES = [
  "Side antik kentinde ne görebilirim?",
  "Elazığ'da 2 günlük plan yap",
  "İstanbul'da ne yenir?",
  "Antalya'dan hediyelik ne alınır?",
];

const newId = () => Math.random().toString(36).slice(2, 10);

export function Chat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [mode, setMode] = useState<ChatMode | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const endRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    getHealth().then((h) => setMode(h.mode)).catch(() => setMode(null));
  }, []);

  // /?q=soru bağlantısı: sayfa açılır açılmaz soruyu sorar (paylaşılabilir bağlantı).
  const autoAsked = useRef(false);
  useEffect(() => {
    if (autoAsked.current) return;
    autoAsked.current = true;
    const q = new URLSearchParams(window.location.search).get("q");
    if (q) void send(q.slice(0, 1000));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages]);

  const patchLast = useCallback((patch: (m: ChatMessage) => ChatMessage) => {
    setMessages((all) => all.map((m, i) => (i === all.length - 1 ? patch(m) : m)));
  }, []);

  const send = useCallback(
    async (text: string) => {
      const question = text.trim();
      if (!question || busy) return;
      const history: Turn[] = messages.map((m) => ({ role: m.role, content: m.content }));
      const assistant: ChatMessage = { id: newId(), role: "assistant", content: "", sources: [], streaming: true };
      setMessages((all) => [...all, { id: newId(), role: "user", content: question, sources: [] }, assistant]);
      setInput("");
      setBusy(true);
      const controller = new AbortController();
      abortRef.current = controller;
      try {
        for await (const ev of chatStream(question, history, controller.signal)) {
          patchLast((m) => applyEvent(m, ev));
        }
      } catch (err) {
        if (!(err instanceof DOMException && err.name === "AbortError")) {
          const message = err instanceof ApiError ? err.message : "Sunucuya bağlanılamadı. Biraz sonra tekrar deneyin.";
          patchLast((m) => ({ ...m, error: message }));
        }
      } finally {
        patchLast((m) => ({ ...m, streaming: false }));
        setBusy(false);
        abortRef.current = null;
      }
    },
    [busy, messages, patchLast],
  );

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    void send(input);
  };
  const onKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      void send(input);
    }
  };

  return (
    <div>
      {messages.length === 0 && (
        <section className="hero">
          <h1>Nereyi gezmek istersiniz?</h1>
          <p>
            İstanbul, Antalya ve Elazığ hakkında sorun; yanıtlar Türkiye Kültür Portalı kaynaklarına dayanır ve her bilginin
            yanında kaynak kartı bulunur.
          </p>
          {mode && (
            <span className={`mode-badge${mode === "offline" ? " offline" : ""}`}>
              <i aria-hidden="true" />
              {mode === "llm" ? "Yapay zekâ modu" : "Kaynak modu: yanıtlar doğrudan kaynaklardan alıntılanır"}
            </span>
          )}
          <div className="examples">
            {EXAMPLES.map((q) => (
              <button key={q} type="button" className="chip" onClick={() => void send(q)}>
                {q}
              </button>
            ))}
          </div>
        </section>
      )}

      <div className="thread">
        {messages.map((m) => (
          <MessageView key={m.id} message={m} />
        ))}
        <div ref={endRef} />
      </div>

      <div className="composer-wrap">
        <form className="composer" onSubmit={onSubmit}>
          <label htmlFor="q" className="sr-only">Sorunuz</label>
          <textarea
            id="q"
            rows={1}
            maxLength={1000}
            value={input}
            placeholder="Örn. Antalya'da şelale önerir misin?"
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={onKeyDown}
          />
          {busy ? (
            <button type="button" className="btn secondary" onClick={() => abortRef.current?.abort()}>
              Durdur
            </button>
          ) : (
            <button type="submit" className="btn" disabled={!input.trim()}>
              Sor
            </button>
          )}
        </form>
        <p className="hint">Enter gönderir, Shift+Enter yeni satır. Yanıtları kaynak bağlantısından doğrulayın.</p>
      </div>
    </div>
  );
}
