import json

import pytest

from seyyah.db import Database
from seyyah.tools import TOOL_SCHEMAS, ToolContext, run_tool


@pytest.fixture()
def ctx():
    return ToolContext(Database.build())


def test_search_guide_numbers_sources_consistently(ctx):
    out = run_tool(ctx, "search_guide", json.dumps({"query": "Side antik kenti", "city": "antalya"}))
    assert out.startswith("[1] Side Antik Kenti")
    again = run_tool(ctx, "search_guide", {"query": "Side antik kenti"})
    assert "[1] Side Antik Kenti" in again  # aynı kaynak aynı numarayı korur
    sources = ctx.sources.to_list()
    assert sources[0]["n"] == 1 and sources[0]["url"].startswith("https://www.kulturportali.gov.tr/")
    assert [s["n"] for s in sources] == list(range(1, len(sources) + 1))


def test_search_guide_handles_no_match_and_bad_filters(ctx):
    assert "bulunamadı" in run_tool(ctx, "search_guide", {"query": "xqzvw"})
    assert "[1]" in run_tool(ctx, "search_guide", {"query": "kale", "city": "ankara", "category": "x"})


def test_plan_trip_tool_lists_days_food_and_gift(ctx):
    out = run_tool(ctx, "plan_trip", {"city": "elazig", "days": 2, "interests": "kale cami"})
    assert "Gün 1:" in out and "Gün 2:" in out and "Yemek:" in out and "Hediyelik" in out
    assert len(ctx.sources.to_list()) >= 6


def test_invalid_calls_return_text_not_exceptions(ctx):
    assert "Bilinmeyen araç" in run_tool(ctx, "rm_rf", {})
    assert "geçersiz" in run_tool(ctx, "search_guide", "{bozuk json")
    assert "geçersiz" in run_tool(ctx, "search_guide", {"yanlis": 1})
    assert "Desteklenen şehirler" in run_tool(ctx, "plan_trip", {"city": "ankara"})


def test_schemas_are_valid_function_definitions():
    names = {s["function"]["name"] for s in TOOL_SCHEMAS}
    assert names == {"search_guide", "plan_trip"}
    for s in TOOL_SCHEMAS:
        assert s["function"]["parameters"]["required"]
