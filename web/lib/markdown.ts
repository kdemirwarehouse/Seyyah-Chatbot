/**
 * Asistan yanıtları için küçük ve güvenli bir biçimlendirici. HTML üretmez; bir AST döndürür ve
 * React tarafında düğümlere çevrilir (dangerouslySetInnerHTML yok).
 *
 * Desteklenenler: **kalın**, _italik_, "- " madde işaretleri, paragraflar ve [n] kaynak atıfları.
 */

export type Inline =
  | { type: "text"; text: string }
  | { type: "bold"; text: string }
  | { type: "italic"; text: string }
  | { type: "cite"; n: number };

export type Block =
  | { type: "paragraph"; inline: Inline[] }
  | { type: "list"; items: Inline[][] };

const TOKEN = /(\*\*[^*]+\*\*|_[^_\n]+_|\[\d{1,2}\])/g;

export function parseInline(text: string): Inline[] {
  const out: Inline[] = [];
  for (const part of text.split(TOKEN)) {
    if (!part) continue;
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      out.push({ type: "bold", text: part.slice(2, -2) });
    } else if (part.startsWith("_") && part.endsWith("_") && part.length > 2) {
      out.push({ type: "italic", text: part.slice(1, -1) });
    } else if (/^\[\d{1,2}\]$/.test(part)) {
      out.push({ type: "cite", n: Number(part.slice(1, -1)) });
    } else {
      out.push({ type: "text", text: part });
    }
  }
  return out;
}

export function parseMarkdown(text: string): Block[] {
  const blocks: Block[] = [];
  let list: Inline[][] | null = null;
  let paragraph: string[] = [];

  const flushParagraph = () => {
    if (paragraph.length) blocks.push({ type: "paragraph", inline: parseInline(paragraph.join(" ")) });
    paragraph = [];
  };
  const flushList = () => {
    if (list) blocks.push({ type: "list", items: list });
    list = null;
  };

  for (const raw of text.split("\n")) {
    const line = raw.trim();
    const bullet = line.match(/^[-*]\s+(.*)$/);
    if (bullet) {
      flushParagraph();
      (list ??= []).push(parseInline(bullet[1]));
    } else if (line === "") {
      flushParagraph();
      flushList();
    } else {
      flushList();
      paragraph.push(line);
    }
  }
  flushParagraph();
  flushList();
  return blocks;
}

/** Metindeki benzersiz atıf numaraları (görüntüleme sırasıyla). */
export function citedNumbers(text: string): number[] {
  return [...new Set([...text.matchAll(/\[(\d{1,2})\]/g)].map((m) => Number(m[1])))];
}
