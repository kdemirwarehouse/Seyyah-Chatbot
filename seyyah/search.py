"""BM25 tabanlı arama (SQLite FTS5) ve şehir/kategori süzgeçleri."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .config import CITIES
from .db import Database
from .textnorm import fold, stem, tokens

_CITY_WORDS = {fold(name) for name in CITIES.values()} | set(CITIES)
# Aynı yerin farklı yazımları (Türkçe okunuş / özgün ad). Elle derlenmiş küçük bir tablo.
VARIANTS = {
    "olimpos": "olympos", "olympos": "olimpos",
    "faselis": "phaselis", "phaselis": "faselis",
    "patara": "patara", "likya": "lycia", "lycia": "likya",
}
TITLE_WEIGHT = 6.0  # başlıkta eşleşme, gövdeye göre 6 kat değerli


@dataclass(frozen=True)
class Hit:
    entry_id: int
    city: str
    category: str
    title: str
    source_url: Optional[str]
    snippet: str
    score: float


def build_match(query: str) -> Optional[str]:
    """Sorgudan FTS5 MATCH ifadesi üretir. Şehir adları süzgeç olduğu için terimlerden çıkarılır."""
    terms = []
    for tok in tokens(query):
        if tok in _CITY_WORDS or any(tok.startswith(c[:5]) and len(tok) > 5 for c in _CITY_WORDS):
            continue
        for variant in (tok, VARIANTS.get(tok)):
            if not variant:
                continue
            s = stem(variant)
            terms.append(f'"{s}"*' if len(s) >= 3 else f'"{s}"')
    return " OR ".join(dict.fromkeys(terms)) or None


def search(
    db: Database,
    query: str,
    city: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 5,
) -> list[Hit]:
    """Sorguya en alakalı kayıtları döndürür (kayıt başına en iyi parça). Eşleşme yoksa boş liste."""
    match = build_match(query)
    if match is None:
        return []
    clauses, params = ["chunk_fts MATCH ?"], [match]
    if city:
        clauses.append("e.city = ?")
        params.append(city)
    if category:
        clauses.append("e.category = ?")
        params.append(category)
    rows = db.query(
        f"""
        SELECT e.id AS entry_id, e.city, e.category, e.title, e.source_url,
               c.text AS snippet, bm25(chunk_fts, {TITLE_WEIGHT}, 1.0) AS rank
        FROM chunk_fts
        JOIN chunks c ON c.id = chunk_fts.rowid
        JOIN entries e ON e.id = c.entry_id
        WHERE {' AND '.join(clauses)}
        ORDER BY rank
        LIMIT 60
        """,
        tuple(params),
    )
    hits: list[Hit] = []
    seen: set[int] = set()
    for r in rows:
        if r["entry_id"] in seen:
            continue
        seen.add(r["entry_id"])
        hits.append(Hit(r["entry_id"], r["city"], r["category"], r["title"], r["source_url"],
                        r["snippet"], round(-r["rank"], 4)))
        if len(hits) == limit:
            break
    return hits


def browse(db: Database, city: Optional[str], category: Optional[str], limit: int = 5) -> list[Hit]:
    """Sorguda aranabilir terim yoksa ("İstanbul'da nereleri gezmeliyim?") şehrin öne çıkan kayıtları.

    Öne çıkarma ölçütü kayıt uzunluğudur: Kültür Portalı'nda daha önemli yerler daha ayrıntılı anlatılır.
    """
    rows = [r for r in db.entries(city, category)]
    rows.sort(key=lambda r: len(r["text"]), reverse=True)
    out = []
    for r in rows[:limit]:
        snippet = r["text"][:400].rsplit(" ", 1)[0] + ("…" if len(r["text"]) > 400 else "")
        out.append(Hit(r["id"], r["city"], r["category"], r["title"], r["source_url"], snippet, 0.0))
    return out
