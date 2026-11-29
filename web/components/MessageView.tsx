"use client";

import { Fragment } from "react";
import { parseMarkdown, type Inline } from "@/lib/markdown";
import type { ChatMessage } from "@/lib/types";
import { SourceCard } from "./SourceCard";

const anchorOf = (messageId: string, n: number) => `src-${messageId}-${n}`;

function jumpTo(id: string) {
  const el = document.getElementById(id);
  if (!el) return;
  el.scrollIntoView({ behavior: "smooth", block: "center" });
  el.classList.add("flash");
  window.setTimeout(() => el.classList.remove("flash"), 1400);
}

function InlineView({ nodes, messageId, known }: { nodes: Inline[]; messageId: string; known: Set<number> }) {
  return (
    <>
      {nodes.map((node, i) => {
        switch (node.type) {
          case "bold":
            return <strong key={i}>{node.text}</strong>;
          case "italic":
            return <em key={i}>{node.text}</em>;
          case "cite":
            // Yalnızca gerçekten var olan kaynaklara bağlanır; olmayanı düz metin bırakır.
            return known.has(node.n) ? (
              <button key={i} type="button" className="cite" onClick={() => jumpTo(anchorOf(messageId, node.n))}
                aria-label={`Kaynak ${node.n}'e git`}>
                {node.n}
              </button>
            ) : (
              <Fragment key={i}>[{node.n}]</Fragment>
            );
          default:
            return <Fragment key={i}>{node.text}</Fragment>;
        }
      })}
    </>
  );
}

export function MessageView({ message }: { message: ChatMessage }) {
  const known = new Set(message.sources.map((s) => s.n));
  const blocks = parseMarkdown(message.content);

  if (message.role === "user") {
    return (
      <div className="msg user">
        <div className="bubble">{message.content}</div>
      </div>
    );
  }

  return (
    <div className="msg assistant">
      {message.notice && <div className="notice">{message.notice}</div>}
      <div className={`bubble${message.streaming ? " cursor" : ""}`} aria-live="polite">
        {blocks.length === 0 && message.streaming && <span className="muted">Kaynaklara bakıyorum…</span>}
        {blocks.map((block, i) =>
          block.type === "list" ? (
            <ul key={i}>
              {block.items.map((item, j) => (
                <li key={j}><InlineView nodes={item} messageId={message.id} known={known} /></li>
              ))}
            </ul>
          ) : (
            <p key={i}><InlineView nodes={block.inline} messageId={message.id} known={known} /></p>
          ),
        )}
      </div>
      {message.error && <div className="error" role="alert">{message.error}</div>}
      {message.sources.length > 0 && (
        <section aria-label="Kaynaklar">
          <div className="sources-title" style={{ marginBottom: 8 }}>Kaynaklar</div>
          <div className="sources">
            {message.sources.map((s) => (
              <SourceCard key={s.n} source={s} anchor={anchorOf(message.id, s.n)} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
