"""Erişim (retrieval) kalitesi değerlendirmesi: hit@k ve MRR."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .config import ROOT
from .db import Database
from .retrieval import retrieve
from .search import search
from .textnorm import fold

DEFAULT_QA = ROOT / "eval" / "qa.json"


@dataclass
class EvalResult:
    total: int
    hit1: float
    hit3: float
    hit5: float
    mrr: float
    failures: list[dict] = field(default_factory=list)


def load_cases(path: Path = DEFAULT_QA) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def _rank(titles: list[str], expect: list[str]) -> Optional[int]:
    wanted = [fold(e) for e in expect]
    for i, title in enumerate(titles, start=1):
        t = fold(title)
        if any(w in t for w in wanted):
            return i
    return None


def evaluate(db: Database, cases: list[dict], use_intent: bool = True, k: int = 5) -> EvalResult:
    """`use_intent=False` düz BM25 (şehir/kategori süzgeci yok) baz çizgisidir."""
    ranks: list[Optional[int]] = []
    failures = []
    for case in cases:
        if use_intent:
            hits = retrieve(db, case["q"], limit=k).hits
        else:
            hits = search(db, case["q"], limit=k)
        titles = [h.title for h in hits]
        rank = _rank(titles, case["expect"])
        ranks.append(rank)
        if rank is None or rank > 3:
            failures.append({"q": case["q"], "expect": case["expect"], "got": titles[:3], "rank": rank})
    n = len(cases)
    def at(k_: int) -> float:
        return round(sum(1 for r in ranks if r is not None and r <= k_) / n, 4)
    mrr = round(sum(1 / r for r in ranks if r) / n, 4)
    return EvalResult(n, at(1), at(3), at(5), mrr, failures)
