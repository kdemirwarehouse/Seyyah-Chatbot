"""MCP sunucusu: Seyyah araçlarını Claude Desktop, Cursor vb. MCP istemcilerine açar.

Çalıştırma (stdio):  python -m seyyah.mcp_server      — `pip install "seyyah[mcp]"` gerekir.
"""

from __future__ import annotations

from typing import Optional

from mcp.server.mcpserver import MCPServer

from .config import CATEGORIES, CITIES
from .db import Database
from .tools import ToolContext, plan_trip_tool, search_guide


def build_server(db: Optional[Database] = None) -> MCPServer:
    db = db or Database.build()
    server = MCPServer(
        "seyyah",
        instructions=(
            "İstanbul, Antalya ve Elazığ için Türkiye Kültür Portalı kaynaklı seyahat bilgisi. "
            "Yanıtlardaki [n] numaraları kaynak sırasıdır; kaynak bağlantıları kaynak listesinde verilir."
        ),
    )

    def with_sources(ctx: ToolContext, text: str) -> str:
        links = "\n".join(f"[{s['n']}] {s['title']} — {s['url']}" for s in ctx.sources.to_list())
        return f"{text}\n\nKaynaklar:\n{links}" if links else text

    @server.tool()
    def search_guide_tool(query: str, city: Optional[str] = None, category: Optional[str] = None) -> str:
        """Gezilecek yer, yemek, hediyelik veya şehir tarihi ara. city: istanbul|antalya|elazig;
        category: history|places|foods|gift (ikisi de isteğe bağlı)."""
        ctx = ToolContext(db)
        return with_sources(ctx, search_guide(ctx, query, city, category))

    @server.tool()
    def plan_trip(city: str, days: int = 2, interests: str = "") -> str:
        """Bir şehir için gün gün gezi planı taslağı (yerler, yemek, hediyelik) hazırla."""
        ctx = ToolContext(db)
        return with_sources(ctx, plan_trip_tool(ctx, city, days, interests))

    @server.tool()
    def list_cities() -> dict:
        """Desteklenen şehirleri, kategorileri ve kayıt sayılarını listele."""
        stats = db.stats()["by_city_category"]
        return {
            "cities": {k: {"name": v, **{c: stats.get(f"{k}/{c}", 0) for c in CATEGORIES}} for k, v in CITIES.items()},
            "categories": CATEGORIES,
        }

    return server


def main() -> None:
    build_server().run()


if __name__ == "__main__":
    main()
