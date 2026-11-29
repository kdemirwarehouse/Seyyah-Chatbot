"""Ajan: soruyu yanıtlar. LLM varsa araç çağırarak, yoksa kaynaklardan alıntı yaparak (çevrimdışı)."""

from __future__ import annotations

import re
from typing import AsyncIterator, Optional, Protocol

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
