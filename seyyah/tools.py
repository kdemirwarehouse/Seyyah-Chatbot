"""Ajanın kullandığı araçlar ve atıf (kaynak numarası) yönetimi."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from .config import CATEGORIES, CITIES
from .db import Database
from .planner import plan_trip
from .retrieval import retrieve
from .search import Hit


@dataclass
class SourceBook:
    """Konuşma boyunca kullanılan kaynakları tekilleştirip [1], [2]… numaralarıyla tutar."""

    _items: dict[int, dict] = field(default_factory=dict)

    def add(self, hit: Hit) -> int:
        if hit.entry_id not in self._items:
            self._items[hit.entry_id] = {
                "n": len(self._items) + 1,
                "entry_id": hit.entry_id,
                "title": hit.title,
                "city": hit.city,
                "city_name": CITIES[hit.city],
                "category": hit.category,
                "category_name": CATEGORIES[hit.category],
                "url": hit.source_url,
                "snippet": hit.snippet,
            }
        return self._items[hit.entry_id]["n"]

    def to_list(self) -> list[dict]:
        return sorted(self._items.values(), key=lambda s: s["n"])


@dataclass
class ToolContext:
    db: Database
    sources: SourceBook = field(default_factory=SourceBook)


def _line(ctx: ToolContext, hit: Hit) -> str:
    n = ctx.sources.add(hit)
    return f"[{n}] {hit.title} ({CITIES[hit.city]} · {CATEGORIES[hit.category]}): {hit.snippet}"

def search_guide(ctx: ToolContext, query: str, city: Optional[str] = None, category: Optional[str] = None) -> str:
    city = city if city in CITIES else None
    category = category if category in CATEGORIES else None
    result = retrieve(ctx.db, query, city=city, category=category, limit=4)
    if not result.hits:
        return "Bu soru için kaynaklarda eşleşen bilgi bulunamadı."
    return "\n\n".join(_line(ctx, h) for h in result.hits)

def plan_trip_tool(ctx: ToolContext, city: str, days: int = 2, interests: str = "") -> str:
    if city not in CITIES:
        return f"Desteklenen şehirler: {', '.join(CITIES)}."
    plan = plan_trip(ctx.db, city, int(days), interests or "")
    out = [f"{CITIES[city]} için {len(plan.days)} günlük plan taslağı ({plan.note})"]
    for d in plan.days:
        out.append(f"Gün {d.day}:")
        out += [f"  - {_line(ctx, h)}" for h in d.places]
        if d.food:
            out.append(f"  - Yemek: {_line(ctx, d.food)}")
    if plan.gift:
        out.append(f"Hediyelik önerisi: {_line(ctx, plan.gift)}")
    return "\n".join(out)

TOOLS: dict[str, Callable[..., str]] = {
    "search_guide": search_guide,
    "plan_trip": plan_trip_tool,
}

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "search_guide",
            "description": "Türkiye Kültür Portalı kaynaklarında gezilecek yer, yemek, hediyelik veya şehir tarihi ara.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Aranacak konu, ör. 'Side antik kenti'"},
                    "city": {"type": "string", "enum": list(CITIES), "description": "İsteğe bağlı şehir"},
                    "category": {"type": "string", "enum": list(CATEGORIES), "description": "İsteğe bağlı kategori"},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "plan_trip",
            "description": "Bir şehir için gün gün gezi planı taslağı çıkar (yerler, yemek, hediyelik).",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "enum": list(CITIES)},
                    "days": {"type": "integer", "minimum": 1, "maximum": 7},
                    "interests": {"type": "string", "description": "İlgi alanları, ör. 'tarih, müze, deniz'"},
                },
                "required": ["city"],
            },
        },
    },
]


def run_tool(ctx: ToolContext, name: str, arguments: str | dict) -> str:
    """Model çıktısındaki araç çağrısını güvenle çalıştırır; hatalar modele metin olarak döner."""
    fn = TOOLS.get(name)
    if fn is None:
        return f"Bilinmeyen araç: {name}"
    try:
        args: Any = json.loads(arguments) if isinstance(arguments, str) else dict(arguments)
        if not isinstance(args, dict):
            raise ValueError("argümanlar nesne olmalı")
        return fn(ctx, **args)
    except (ValueError, TypeError) as exc:
        return f"Araç çağrısı geçersiz: {exc}"
