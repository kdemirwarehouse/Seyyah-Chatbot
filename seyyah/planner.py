"""Gün gün gezi planı. Kayıtlarda koordinat olmadığından rota coğrafi olarak optimize edilmez."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .config import CITIES
from .db import Database
from .search import Hit, browse, search

PLACES_PER_DAY = 3
NOTE = (
    "Kayıtlarda konum bilgisi bulunmadığından plan, ilgi alanına göre en alakalı yerleri "
    "günlere dağıtır; yerler arası mesafe hesaba katılmaz."
)


@dataclass
class DayPlan:
    day: int
    places: list[Hit]
    food: Optional[Hit] = None


@dataclass
class TripPlan:
    city: str
    days: list[DayPlan] = field(default_factory=list)
    gift: Optional[Hit] = None
    note: str = NOTE


def plan_trip(db: Database, city: str, days: int = 2, interests: str = "") -> TripPlan:
    """`city` için `days` günlük plan. `interests` serbest metindir ("tarih, deniz, müze")."""
    if city not in CITIES:
        raise ValueError(f"Bilinmeyen şehir: {city}")
    days = max(1, min(days, 7))
    need = days * PLACES_PER_DAY

    places: list[Hit] = []
    if interests.strip():
        places = search(db, interests, city=city, category="places", limit=need)
    seen = {h.entry_id for h in places}
    for h in browse(db, city, "places", need + len(seen)):
        if len(places) >= need:
            break
        if h.entry_id not in seen:
            places.append(h)
            seen.add(h.entry_id)

    foods = browse(db, city, "foods", days)
    gifts = browse(db, city, "gift", 1)
    plan = TripPlan(city=city, gift=gifts[0] if gifts else None)
    for d in range(days):
        chunk = places[d * PLACES_PER_DAY:(d + 1) * PLACES_PER_DAY]
        if not chunk:
            break
        plan.days.append(DayPlan(d + 1, chunk, foods[d] if d < len(foods) else None))
    return plan
