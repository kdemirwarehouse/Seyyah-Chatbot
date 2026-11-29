"""Ajan: soruyu yanıtlar. LLM varsa araç çağırarak, yoksa kaynaklardan alıntı yaparak (çevrimdışı)."""

from __future__ import annotations

from typing import AsyncIterator, Optional, Protocol

from .chunking import split_sentences
from .config import CATEGORIES, CITIES
from .intent import detect_city, detect_days, wants_plan
from .llm import LLMError, StreamEvent
from .planner import plan_trip
from .retrieval import retrieve
from .tools import TOOL_SCHEMAS, ToolContext, run_tool

SYSTEM_PROMPT = """Sen "Seyyah"sın: İstanbul, Antalya ve Elazığ için Türkçe konuşan seyahat asistanı.
Kurallar:
- Olgusal her soru için önce `search_guide` aracını çağır; plan istenirse `plan_trip` kullan.
- YALNIZCA araç sonuçlarındaki bilgiye dayan. Bilgi yoksa bunu açıkça söyle, uydurma.
- Her bilgi cümlesinin sonuna araç çıktısındaki kaynak numarasını ekle: [1], [2].
- Kısa ve düzenli yaz (madde işaretleri serbest). Desteklenmeyen şehirlerde yalnızca İstanbul, Antalya ve Elazığ'ı bildiğini söyle.
- Fiyat, açılış saati ve güncel durum bilgisi kaynaklarda yoksa verme."""

HISTORY_LIMIT = 8


class LLM(Protocol):
    def stream(self, messages: list[dict], tools: Optional[list[dict]] = None) -> AsyncIterator[StreamEvent]: ...


def context_city(question: str, history: list[dict]) -> Optional[str]:
    """Sorudaki şehir, yoksa konuşmada en son anılan şehir."""
    city = detect_city(question)
    if city:
        return city
    for turn in reversed(history):
        if turn.get("role") == "user":
            city = detect_city(turn.get("content", ""))
            if city:
                return city
    return None

def _pieces(text: str, size: int = 4) -> list[str]:
    words = text.split(" ")
    return [" ".join(words[i:i + size]) + (" " if i + size < len(words) else "") for i in range(0, len(words), size)]


def _first_sentences(text: str, limit: int = 320) -> str:
    sentences = split_sentences(text)
    out = ""
    for s in sentences:
        if out and len(out) + len(s) > limit:
            break
        out = f"{out} {s}".strip()
    return out if len(out) <= limit + 120 else out[:limit].rsplit(" ", 1)[0] + "…"


def offline_answer(question: str, history: list[dict], ctx: ToolContext) -> str:
    """LLM olmadan: planı ya da en alakalı kaynakların ilk cümlelerini numaralı atıflarla döndürür."""
    city = context_city(question, history)
    if wants_plan(question):
        if not city:
            return "Plan için bir şehir söyler misiniz? İstanbul, Antalya veya Elazığ için gün gün plan hazırlayabilirim."
        days = detect_days(question) or 2
        plan = plan_trip(ctx.db, city, days, question)
        lines = [f"**{CITIES[city]} için {len(plan.days)} günlük plan taslağı**", ""]
        for d in plan.days:
            lines.append(f"**Gün {d.day}**")
            for h in d.places:
                lines.append(f"- {h.title} [{ctx.sources.add(h)}]")
            if d.food:
                lines.append(f"- Yemek: {d.food.title} [{ctx.sources.add(d.food)}]")
            lines.append("")
        if plan.gift:
            lines.append(f"Hediyelik önerisi: {plan.gift.title} [{ctx.sources.add(plan.gift)}]")
        lines.append(f"\n_{plan.note}_")
        return "\n".join(lines).strip()

    result = retrieve(ctx.db, question, city=city, limit=3)
    if not result.hits:
        return ("Bu soruya kaynaklarda yanıt bulamadım. İstanbul, Antalya ve Elazığ'daki gezilecek yerler, "
                "yemekler, hediyelikler ve şehir tarihleri hakkında sorabilirsiniz. Örneğin: "
                "\"Side antik kentinde ne görebilirim?\" ya da \"Elazığ'da 2 günlük plan yap\".")
    parts = []
    for h in result.hits:
        n = ctx.sources.add(h)
        parts.append(f"**{h.title}** ({CITIES[h.city]} · {CATEGORIES[h.category]}): {_first_sentences(h.snippet)} [{n}]")
    return "\n\n".join(parts)

async def run_agent(
    question: str,
    history: list[dict],
    ctx: ToolContext,
    llm: Optional[LLM] = None,
    max_rounds: int = 3,
) -> AsyncIterator[dict]:
    """Olay üretir: mode, notice, tool, token, sources, done. `llm=None` çevrimdışı moddur."""
    history = [h for h in history if h.get("role") in ("user", "assistant")][-HISTORY_LIMIT:]
    if llm is not None:
        emitted = False
        try:
            yield {"event": "mode", "data": {"mode": "llm"}}
            messages = [{"role": "system", "content": SYSTEM_PROMPT}, *history,
                        {"role": "user", "content": question}]
            for round_ in range(max_rounds + 1):
                text, calls = "", ()
                tools = TOOL_SCHEMAS if round_ < max_rounds else None
                async for ev in llm.stream(messages, tools):
                    if ev.kind == "token":
                        text += ev.text
                        emitted = True
                        yield {"event": "token", "data": {"t": ev.text}}
                    elif ev.kind == "tool_calls":
                        calls = ev.calls
                if not calls:
                    break
                messages.append({"role": "assistant", "content": text or None, "tool_calls": [
                    {"id": c.id, "type": "function", "function": {"name": c.name, "arguments": c.arguments}}
                    for c in calls]})
                for c in calls:
                    yield {"event": "tool", "data": {"name": c.name, "arguments": c.arguments}}
                    messages.append({"role": "tool", "tool_call_id": c.id, "content": run_tool(ctx, c.name, c.arguments)})
            yield {"event": "sources", "data": ctx.sources.to_list()}
            yield {"event": "done", "data": {"mode": "llm"}}
            return
        except LLMError as exc:
            if emitted:
                yield {"event": "error", "data": {"message": str(exc)}}
                return
            yield {"event": "notice", "data": {"message": "Dil modeline ulaşılamadı; kaynaklardan doğrudan yanıt veriliyorum."}}

    yield {"event": "mode", "data": {"mode": "offline"}}
    for piece in _pieces(offline_answer(question, history, ctx)):
        yield {"event": "token", "data": {"t": piece}}
    yield {"event": "sources", "data": ctx.sources.to_list()}
    yield {"event": "done", "data": {"mode": "offline"}}
