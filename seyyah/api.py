"""HTTP API: arama, akışlı sohbet (SSE) ve gezi planı."""

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from . import __version__
from .agent import run_agent
from .config import CATEGORIES, CITIES, Settings
from .db import Database
from .llm import OpenAIClient
from .planner import plan_trip
from .ratelimit import DailyCap, RateLimiter
from .search import Hit, browse, search
from .tools import SourceBook, ToolContext


def create_app(settings: Optional[Settings] = None, db: Optional[Database] = None, llm=None) -> FastAPI:
    """`llm` verilmezse OPENAI_API_KEY + SEYYAH_LLM_MODEL varsa oluşturulur; yoksa çevrimdışı moddur."""
    settings = settings or Settings.from_env()
    db = db or Database.build()
    if llm is None and settings.openai_api_key and settings.llm_model:
        llm = OpenAIClient(settings.openai_api_key, settings.openai_base_url, settings.llm_model)

    app = FastAPI(title="Seyyah API", version=__version__,
                  description="İstanbul, Antalya ve Elazığ için kaynak atıflı seyahat asistanı.")
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins),
                       allow_methods=["GET", "POST"], allow_headers=["Content-Type"])
    app.state.db, app.state.llm, app.state.settings = db, llm, settings
    chat_limiter = RateLimiter(settings.rate_limit_per_min)
    api_limiter = RateLimiter(settings.rate_limit_per_min * 6)
    daily_cap = DailyCap(settings.daily_llm_cap)

    def client_ip(request: Request) -> str:
        forwarded = request.headers.get("x-forwarded-for")
        return forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "?")

    def limit(limiter: RateLimiter, request: Request) -> None:
        ip = client_ip(request)
        if not limiter.allow(ip):
            raise HTTPException(429, "Çok fazla istek. Lütfen biraz bekleyin.",
                                headers={"Retry-After": str(limiter.retry_after(ip))})

    def hit_json(h: Hit) -> dict:
        d = asdict(h)
        d.update(city_name=CITIES[h.city], category_name=CATEGORIES[h.category])
        return d

    @app.get("/health")
    def health():
        return {"status": "ok", "version": __version__, "mode": "llm" if llm else "offline",
                "model": settings.llm_model if llm else None, "entries": db.stats()["entries"]}

    @app.get("/api/cities")
    def cities():
        stats = db.stats()["by_city_category"]
        return {
            "cities": [{"key": k, "name": v, "counts": {c: stats.get(f"{k}/{c}", 0) for c in CATEGORIES}}
                       for k, v in CITIES.items()],
            "categories": [{"key": k, "name": v} for k, v in CATEGORIES.items()],
        }

    @app.get("/api/entries/{entry_id}")
    def entry(entry_id: int):
        row = db.get_entry(entry_id)
        if row is None:
            raise HTTPException(404, "Kayıt bulunamadı.")
        return {"id": row["id"], "title": row["title"], "text": row["text"], "url": row["source_url"],
                "city": row["city"], "city_name": CITIES[row["city"]],
                "category": row["category"], "category_name": CATEGORIES[row["category"]]}

    @app.get("/api/search")
    def search_endpoint(
        request: Request,
        q: str = Query("", max_length=200),
        city: Optional[Literal["istanbul", "antalya", "elazig"]] = None,
        category: Optional[Literal["history", "places", "foods", "gift"]] = None,
        limit_: int = Query(8, alias="limit", ge=1, le=20),
    ):
        limit(api_limiter, request)
        hits = search(db, q, city, category, limit_) if q.strip() else browse(db, city, category, limit_)
        return {"query": q, "results": [hit_json(h) for h in hits]}

    class PlanRequest(BaseModel):
        city: Literal["istanbul", "antalya", "elazig"]
        days: int = Field(2, ge=1, le=7)
        interests: str = Field("", max_length=200)

    @app.post("/api/plan")
    def plan_endpoint(body: PlanRequest, request: Request):
        limit(api_limiter, request)
        plan = plan_trip(db, body.city, body.days, body.interests)
        book = SourceBook()
        days = [{"day": d.day,
                 "places": [{**hit_json(h), "ref": book.add(h)} for h in d.places],
                 "food": {**hit_json(d.food), "ref": book.add(d.food)} if d.food else None}
                for d in plan.days]
        gift = {**hit_json(plan.gift), "ref": book.add(plan.gift)} if plan.gift else None
        return {"city": body.city, "city_name": CITIES[body.city], "days": days, "gift": gift,
                "note": plan.note, "sources": book.to_list()}

    class Turn(BaseModel):
        role: Literal["user", "assistant"]
        content: str = Field(max_length=4000)

    class ChatRequest(BaseModel):
        message: str = Field(min_length=1, max_length=1000)
        history: list[Turn] = Field(default_factory=list, max_length=20)

    def sse(event: str, data) -> str:
        return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

    @app.post("/api/chat")
    async def chat(body: ChatRequest, request: Request):
        limit(chat_limiter, request)
        use_llm = llm if (llm is not None and daily_cap.try_consume()) else None
        quota_hit = llm is not None and use_llm is None

        async def events():
            if quota_hit:
                yield sse("notice", {"message": "Günlük dil modeli kotası doldu; kaynaklardan doğrudan yanıt veriyorum."})
            ctx = ToolContext(db)
            history = [t.model_dump() for t in body.history]
            async for ev in run_agent(body.message.strip(), history, ctx, use_llm):
                yield sse(ev["event"], ev["data"])

        return StreamingResponse(events(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    return app


def app_factory() -> FastAPI:
    """`uvicorn seyyah.api:app_factory --factory`"""
    return create_app()
