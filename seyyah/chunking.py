"""Uzun metinleri aranabilir parçalara böler."""

from __future__ import annotations

import re

_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def chunk_text(text: str, max_chars: int = 700) -> list[str]:
    """Cümle sınırlarında, her biri en fazla ~`max_chars` karakterlik parçalar üretir.

    Çok uzun tek bir cümle bölünmeden bırakılır (anlamı bozmamak için).
    """
    text = re.sub(r"[ \t]+", " ", text).strip()
    if not text:
        return []
    chunks: list[str] = []
    current = ""
    for paragraph in re.split(r"\n\s*\n", text):
        for sentence in _SENTENCE.split(paragraph.strip()):
            sentence = sentence.strip()
            if not sentence:
                continue
            if current and len(current) + 1 + len(sentence) > max_chars:
                chunks.append(current)
                current = sentence
            else:
                current = f"{current} {sentence}".strip()
    if current:
        chunks.append(current)
    return chunks
