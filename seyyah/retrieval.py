"""Soru -> kaynak parçaları. Arama, API, ajan ve değerlendirme aynı fonksiyonu kullanır."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .db import Database
from .intent import detect_category, detect_city
from .search import Hit, browse, search


@dataclass(frozen=True)
class Retrieval:
    hits: list[Hit]
    city: Optional[str]
    category: Optional[str]
    relaxed: bool  # süzgeç gevşetildi mi (ilk deneme sonuç vermedi)


def retrieve(
    db: Database,
    question: str,
    city: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 5,
) -> Retrieval:
    """Önce açıkça verilen, yoksa sorudan çıkarılan şehir/kategoriyle arar.

    Sonuç çıkmazsa süzgeçleri sırayla gevşetir (önce kategori, sonra şehir). Aranabilir terim
    yoksa ("İstanbul'da nereleri gezmeliyim?") şehrin öne çıkan kayıtlarına düşer.
    """
    city = city or detect_city(question)
    category = category or detect_category(question)
    attempts = [(city, category)]
    if category:
        attempts.append((city, None))
    if city:
        attempts.append((None, category if not city else None))
    seen = set()
    for i, (c, cat) in enumerate(attempts):
        if (c, cat) in seen:
            continue
        seen.add((c, cat))
        hits = search(db, question, c, cat, limit)
        if hits:
            return Retrieval(hits, c, cat, relaxed=i > 0)
    if city or category:
        return Retrieval(browse(db, city, category, limit), city, category, relaxed=False)
    return Retrieval([], city, category, relaxed=False)
