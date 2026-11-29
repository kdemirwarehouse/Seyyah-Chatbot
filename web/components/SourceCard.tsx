import type { Source } from "@/lib/types";

export function SourceCard({ source, anchor }: { source: Source; anchor: string }) {
  return (
    <article className="source" id={anchor}>
      <header>
        <span className="n" aria-label={`Kaynak ${source.n}`}>{source.n}</span>
        <div>
          <h3>{source.title}</h3>
          <small>
            {source.city_name} · {source.category_name}
          </small>
        </div>
      </header>
      <p>{source.snippet}</p>
      {source.url && (
        <a href={source.url} target="_blank" rel="noopener noreferrer">
          Kültür Portalı&apos;nda aç ↗
        </a>
      )}
    </article>
  );
}
