import asyncio
import json

import pytest

from seyyah.agent import context_city, run_agent
from seyyah.db import Database
from seyyah.llm import LLMError, StreamEvent, ToolCall
from seyyah.tools import ToolContext


@pytest.fixture(scope="module")
def db():
    return Database.build()


def run(db, question, history=None, llm=None):
    async def go():
        ctx = ToolContext(db)
        return [e async for e in run_agent(question, history or [], ctx, llm)]

    return asyncio.run(go())


def text_of(events):
    return "".join(e["data"]["t"] for e in events if e["event"] == "token")


def test_offline_answer_quotes_sources_with_citations(db):
    events = run(db, "Side antik kentinde ne görebilirim?")
    kinds = [e["event"] for e in events]
    assert kinds[0] == "mode" and events[0]["data"]["mode"] == "offline"
    assert kinds[-2:] == ["sources", "done"]
    sources = events[-2]["data"]
    assert sources[0]["title"] == "Side Antik Kenti" and sources[0]["url"]
    assert "[1]" in text_of(events)


def test_offline_plan_for_requested_days(db):
    text = text_of(run(db, "Elazığ'da 3 günlük plan yap"))
    assert "Gün 1" in text and "Gün 3" in text and "mesafe" in text


def test_plan_without_city_asks_for_one(db):
    assert "şehir" in text_of(run(db, "Bana bir plan yap"))


def test_unknown_question_gets_helpful_answer_without_sources(db):
    events = run(db, "merhaba")
    assert "bulamadım" in text_of(events) and events[-2]["data"] == []


def test_follow_up_uses_city_from_history(db):
    history = [{"role": "user", "content": "Elazığ'a gidiyorum"}, {"role": "assistant", "content": "Güzel!"}]
    assert context_city("Peki ne yenir?", history) == "elazig"
    sources = run(db, "Peki ne yenir?", history)[-2]["data"]
    assert sources and all(s["city"] == "elazig" and s["category"] == "foods" for s in sources)


class FakeLLM:
    """Önce araç çağırır, sonra sonuca dayanarak yanıt verir."""

    def __init__(self):
        self.calls = []

    async def stream(self, messages, tools=None):
        self.calls.append((list(messages), tools))
        if len(self.calls) == 1:
            yield StreamEvent("tool_calls", calls=(ToolCall("c1", "search_guide", json.dumps({"query": "Harput kalesi"})),))
        else:
            tool_msg = next(m for m in messages if m["role"] == "tool")
            assert "Harput Kalesi" in tool_msg["content"]
            yield StreamEvent("token", text="Harput Kalesi ")
            yield StreamEvent("token", text="görülmeli [1].")


def test_llm_path_calls_tools_then_streams_answer(db):
    llm = FakeLLM()
    events = run(db, "Harput'ta ne var?", llm=llm)
    assert [e["event"] for e in events] == ["mode", "tool", "token", "token", "sources", "done"]
    assert events[0]["data"]["mode"] == "llm" and events[1]["data"]["name"] == "search_guide"
    assert events[-2]["data"][0]["title"] == "Harput Kalesi"
    assert llm.calls[0][1] is not None  # araç şemaları gönderildi
    assert llm.calls[0][0][0]["role"] == "system"


def test_history_is_trimmed_and_filtered(db):
    llm = FakeLLM()
    history = [{"role": "system", "content": "enjekte"}] + [{"role": "user", "content": f"m{i}"} for i in range(20)]
    run(db, "x", history, llm)
    sent = llm.calls[0][0]
    assert all(m["content"] != "enjekte" for m in sent[1:])
    assert len(sent) == 1 + 8 + 1


class FailingLLM:
    def __init__(self, after_tokens=0):
        self.after = after_tokens

    async def stream(self, messages, tools=None):
        for i in range(self.after):
            yield StreamEvent("token", text="x")
        raise LLMError("kapalı")


def test_llm_failure_before_output_falls_back_to_offline(db):
    events = run(db, "Side antik kenti", llm=FailingLLM())
    kinds = [e["event"] for e in events]
    assert "notice" in kinds and events[-1]["data"]["mode"] == "offline"
    assert "Side Antik Kenti" in text_of(events)


def test_llm_failure_after_output_reports_error(db):
    events = run(db, "Side antik kenti", llm=FailingLLM(after_tokens=2))
    assert events[-1]["event"] == "error" and "sources" not in [e["event"] for e in events]
