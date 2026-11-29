import pytest

from seyyah.db import Database
from seyyah.planner import PLACES_PER_DAY, plan_trip


@pytest.fixture(scope="module")
def db():
    return Database.build()


def test_plan_has_requested_days_and_unique_places(db):
    plan = plan_trip(db, "istanbul", days=3)
    assert [d.day for d in plan.days] == [1, 2, 3]
    ids = [h.entry_id for d in plan.days for h in d.places]
    assert len(ids) == len(set(ids)) == 3 * PLACES_PER_DAY
    assert all(d.food and d.food.category == "foods" for d in plan.days)
    assert plan.gift and plan.gift.category == "gift"


def test_interests_steer_the_selection(db):
    plan = plan_trip(db, "antalya", days=1, interests="şelale")
    assert any("Şelale" in h.title for h in plan.days[0].places)


def test_days_are_clamped_and_unknown_city_rejected(db):
    assert len(plan_trip(db, "elazig", days=99).days) <= 7
    assert len(plan_trip(db, "elazig", days=0).days) == 1
    with pytest.raises(ValueError):
        plan_trip(db, "ankara")


def test_note_explains_missing_geography(db):
    assert "mesafe" in plan_trip(db, "antalya").note
