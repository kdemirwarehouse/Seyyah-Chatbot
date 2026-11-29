"""OpenAI uyumlu sohbet istemcisi (akışlı yanıt + araç çağrısı). Yalnızca httpx kullanır."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import AsyncIterator, Optional

import httpx


class LLMError(Exception):
    """Sağlayıcıya ulaşılamadı veya beklenmeyen yanıt döndü. Mesaj anahtar içermez."""


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: str


@dataclass(frozen=True)
class StreamEvent:
    kind: str                      # "token" | "tool_calls"
    text: str = ""
    calls: tuple[ToolCall, ...] = field(default_factory=tuple)

class OpenAIClient:
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-4.1-mini",
        http: Optional[httpx.AsyncClient] = None,
        timeout: float = 45.0,
    ) -> None:
        self._key = api_key
        self._url = f"{base_url.rstrip('/')}/chat/completions"
        self.model = model
        self._http = http or httpx.AsyncClient(timeout=httpx.Timeout(timeout))

    async def stream(self, messages: list[dict], tools: Optional[list[dict]] = None) -> AsyncIterator[StreamEvent]:
        payload: dict = {"model": self.model, "messages": messages, "stream": True, "temperature": 0.3}
        if tools:
            payload["tools"] = tools
        headers = {"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"}
        pending: dict[int, dict] = {}
        try:
            async with self._http.stream("POST", self._url, json=payload, headers=headers) as resp:
                if resp.status_code != 200:
                    await resp.aread()
                    raise LLMError(f"LLM sağlayıcısı HTTP {resp.status_code} döndürdü.")
                async for line in resp.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    try:
                        delta = json.loads(data)["choices"][0].get("delta", {})
                    except (json.JSONDecodeError, KeyError, IndexError) as exc:
                        raise LLMError("LLM yanıtı çözümlenemedi.") from exc
                    if delta.get("content"):
                        yield StreamEvent("token", text=delta["content"])
                    for tc in delta.get("tool_calls") or []:
                        slot = pending.setdefault(tc.get("index", 0), {"id": "", "name": "", "args": ""})
                        slot["id"] = tc.get("id") or slot["id"]
                        fn = tc.get("function") or {}
                        slot["name"] += fn.get("name") or ""
                        slot["args"] += fn.get("arguments") or ""
        except httpx.HTTPError as exc:
            raise LLMError(f"LLM sağlayıcısına ulaşılamadı ({type(exc).__name__}).") from exc
        if pending:
            calls = tuple(ToolCall(s["id"] or f"call_{i}", s["name"], s["args"] or "{}")
                          for i, s in sorted(pending.items()))
            yield StreamEvent("tool_calls", calls=calls)

    async def aclose(self) -> None:
        await self._http.aclose()
