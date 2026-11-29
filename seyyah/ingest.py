"""data/ altındaki Kültür Portalı metinlerini yapılandırılmış kayıtlara çevirir."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Optional

from .config import CATEGORIES, CITIES, DATA_DIR
from .textnorm import title_case_tr

_URL = re.compile(r"https?://\S+")
_SEPARATOR = re.compile(r"^=+\s*$")


@dataclass(frozen=True)
class Entry:
    city: str          # "antalya"
    category: str      # "places"
    title: str         # "Side Antik Kenti"
    text: str
    source_url: Optional[str]


def parse_file(text: str, city: str, category: str) -> list[Entry]:
    """Tek bir kaynak dosyayı kayıtlara ayırır. Kayıtlar `### BAŞLIK` ile başlar."""
    blocks = re.split(r"(?m)^###\s+", text)
    entries: list[Entry] = []
    for block in blocks[1:]:
        title_line, _, body = block.partition("\n")
        source = None
        lines: list[str] = []
        take_url = False
        for line in body.splitlines():
            stripped = line.strip()
            if _SEPARATOR.match(stripped):
                continue
            if stripped.lower().startswith("kaynak"):
                take_url = True
                match = _URL.search(stripped)
                if match:
                    source, take_url = match.group(0), False
                continue
            if take_url:
                match = _URL.search(stripped)
                if match:
                    source, take_url = match.group(0), False
                continue
            lines.append(line)
        body_text = "\n".join(lines).strip()
        if not body_text:
            continue
        entries.append(Entry(city, category, title_case_tr(title_line.strip()), body_text, source))
    return entries


def iter_entries(data_dir: Path = DATA_DIR) -> Iterator[Entry]:
    """Tüm şehir/kategori dosyalarındaki kayıtları sırayla döndürür."""
    for category in CATEGORIES:
        for city in CITIES:
            path = data_dir / category / f"{city}_{category}.txt"
            if not path.exists():
                continue
            yield from parse_file(path.read_text(encoding="utf-8"), city, category)
