from pathlib import Path

import pytest

from seyyah.db import Database
from seyyah.evaluate import evaluate, load_cases
from seyyah.intent import detect_category, detect_city, detect_days, wants_plan
from seyyah.retrieval import retrieve
from seyyah.search import browse, build_match, search


@pytest.fixture(scope="module")
def db():
    return Database.build()


def test_database_is_built_with_chunks(db):
    stats = db.stats()
    assert stats["entries"] >= 200 and stats["chunks"] > stats["entries"]
    assert "antalya/places" in stats["by_city_category"]


def test_search_finds_exact_place_and_respects_filters(db):
    assert search(db, "Side antik kenti", limit=3)[0].title == "Side Antik Kenti"
    only_elazig = search(db, "kale", city="elazig", limit=5)
    assert only_elazig and all(h.city == "elazig" for h in only_elazig)
    foods = search(db, "köfte", category="foods", limit=5)
    assert foods and all(h.category == "foods" for h in foods)


def test_search_matches_turkish_inflections_and_ascii_typing(db):
    assert search(db, "kebabi", city="istanbul", limit=3)[0].title.startswith("Beyinli")
    assert search(db, "elazig harput kalesi", limit=1)[0].title == "Harput Kalesi"
    assert search(db, "Olimpos", limit=1)[0].title == "Olympos"


def test_search_returns_nothing_without_terms_or_matches(db):
    assert build_match("ne nerede? lütfen") is None
    assert search(db, "ne nerede") == []
    assert search(db, "xqzvw") == []


def test_snippets_come_from_the_matching_chunk(db):
    hit = search(db, "Pamfilya liman kenti", city="antalya", limit=1)[0]
    assert "Pamfilya" in hit.snippet and hit.source_url.startswith("https://www.kulturportali.gov.tr/")


def test_browse_lists_notable_entries(db):
    hits = browse(db, "istanbul", "places", 3)
    assert len(hits) == 3 and all(h.city == "istanbul" for h in hits)


@pytest.mark.parametrize("text,city", [
    ("Antalya'da ne yenir?", "antalya"), ("Side'yi gezmek", "antalya"),
    ("Harput'a gidilir mi", "elazig"), ("Kasırları gezelim", None),
    ("İstanbul mu Antalya mı", None),
])
def test_detect_city(text, city):
    assert detect_city(text) == city


def test_detect_category_days_and_plan():
    assert detect_category("Elazığ'da ne yenir") == "foods"
    assert detect_category("Antalya'dan hediyelik ne alınır") == "gift"
    assert detect_category("Merhaba") is None
    assert detect_days("3 günlük İstanbul planı") == 3 and detect_days("30 gün") is None
    assert wants_plan("2 günlük rota çıkar") and not wants_plan("Kız Kulesi nedir")


def test_retrieve_relaxes_filters_before_giving_up(db):
    r = retrieve(db, "Antalya'da ne yenir? Harput köfte")
    assert r.hits  # 'foods' + 'antalya' sonuç vermese bile gevşetilir
    r = retrieve(db, "İstanbul'da nereleri gezmeliyim?")
    assert r.hits and r.city == "istanbul"
    assert retrieve(db, "merhaba").hits == []


def test_retrieval_quality_does_not_regress(db):
    result = evaluate(db, load_cases(Path("eval/qa.json")))
    assert result.hit3 >= 0.95 and result.mrr >= 0.9, result.failures
