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
