"""Kullanıcı sorusundan şehir, kategori ve gün sayısını çıkaran hafif kural tabanlı çözümleyici."""

from __future__ import annotations

import re
from typing import Optional

from .config import CITIES
from .textnorm import fold

_CITY_ALIASES = {
    "istanbul": ("istanbul", "sultanahmet", "beyoglu", "bogaz"),
    "antalya": ("antalya", "side", "kemer", "alanya", "kas", "olimpos"),
    "elazig": ("elazig", "harput", "hazar golu"),
}

_CATEGORY_WORDS = {
    "foods": ("yemek", "yenir", "yiyecek", "mutfak", "lezzet", "kebap", "corba", "tatli", "yoresel", "acikt"),
    "gift": ("hediye", "hediyelik", "armagan", "souvenir", "alinir", "ne alsam", "el sanat"),
    "history": ("tarih", "tarihce", "gecmis", "kurulus", "kurulmus", "medeniyet"),
    "places": ("gez", "gorul", "yer", "muze", "antik", "kale", "cami", "plaj", "ziyaret", "rota", "mekan"),
}
_DAYS = re.compile(r"(\d+)\s*(?:gun|günlük|gunluk)")


def _mentions(folded: str, alias: str) -> bool:
    """Uzun adlar ek alabilir (antalyada), kısa adlar ('side', 'kas') yalnızca tam sözcük olarak eşleşir."""
    tail = "" if len(alias) >= 6 else r"(?![a-z])"
    return re.search(rf"(?<![a-z]){re.escape(alias)}{tail}", folded) is not None


def detect_city(text: str) -> Optional[str]:
    """Metinde tek bir şehir (veya şehre ait bilinen bir yer) geçiyorsa onu döndürür."""
    folded = " " + fold(text) + " "
    found = {
        city
        for city, aliases in _CITY_ALIASES.items()
        for alias in aliases
        if _mentions(folded, alias)
    }
    return found.pop() if len(found) == 1 else None


def detect_category(text: str) -> Optional[str]:
    """En çok anahtar sözcük eşleşen kategori; eşitlik veya eşleşme yoksa None."""
    folded = fold(text)
    scores = {
        cat: sum(1 for w in words if w in folded) for cat, words in _CATEGORY_WORDS.items()
    }
    best = max(scores.values())
    winners = [c for c, s in scores.items() if s == best]
    return winners[0] if best > 0 and len(winners) == 1 else None


def detect_days(text: str) -> Optional[int]:
    """'3 günlük', '2 gün' -> 3, 2 (1-7 arası)."""
    match = _DAYS.search(fold(text))
    if not match:
        return None
    days = int(match.group(1))
    return days if 1 <= days <= 7 else None


def wants_plan(text: str) -> bool:
    folded = fold(text)
    return any(w in folded for w in ("plan", "rota", "program", "gunluk", "gezi plani", "itinerary"))


def city_name(key: Optional[str]) -> Optional[str]:
    return CITIES.get(key) if key else None
