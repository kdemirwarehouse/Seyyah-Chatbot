"""Uzun metinleri aranabilir parçalara böler."""

from __future__ import annotations

import re

_BOUNDARY = re.compile(r"(?<=[.!?])\s+")
_ABBREVIATIONS = {"mö", "ms", "m.ö", "m.s", "dr", "prof", "doç", "yy", "vb", "vs", "bkz", "no", "sk", "cad", "st"}


def split_sentences(text: str) -> list[str]:
    """Cümlelere böler; 'MÖ 334.', '19. yüzyıl', 'Prof. Dr.' gibi kısaltma/sıra sayılarında bölmez."""
    pieces = [p for p in _BOUNDARY.split(text.strip()) if p]
    merged: list[str] = []
    for piece in pieces:
        if merged:
            last = merged[-1]
            last_word = last.rsplit(None, 1)[-1].rstrip(".").lower() if last.split() else ""
            ends_with_number = re.search(r"\d\.$", last) is not None
            if ends_with_number or last_word in _ABBREVIATIONS or not piece[:1].isupper():
                merged[-1] = f"{last} {piece}"
                continue
        merged.append(piece)
    return merged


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
        for sentence in split_sentences(paragraph):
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
