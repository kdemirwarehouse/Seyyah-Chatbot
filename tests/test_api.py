import json

import pytest
from fastapi.testclient import TestClient

from seyyah.api import create_app
from seyyah.config import Settings
from seyyah.db import Database
from seyyah.llm import StreamEvent


@pytest.fixture(scope="module")
def db():
    return Database.build()


@pytest.fixture()
def client(db):
    return TestClient(create_app(Settings(), db=db))


def parse_sse(text: str) -> list[tuple[str, object]]:
    events = []
    for block in text.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.splitlines())
        events.append((lines["event"], json.loads(lines["data"])))
    return events


def test_health_reports_offline_mode_without_key(client):
    body = client.get("/health").json()
    assert body["status"] == "ok" and body["mode"] == "offline" and body["entries"] >= 200


def test_cities_lists_counts(client):
    body = client.get("/api/cities").json()
    assert [c["key"] for c in body["cities"]] == ["istanbul", "antalya", "elazig"]
    assert body["cities"][1]["counts"]["places"] >= 50
    assert {c["key"] for c in body["categories"]} == {"history", "places", "foods", "gift"}


def test_search_endpoint_and_validation(client):
    res = client.get("/api/search", params={"q": "Harput kalesi", "city": "elazig"}).json()
    assert res["results"][0]["title"] == "Harput Kalesi" and res["results"][0]["city_name"] == "Elazığ"
    assert client.get("/api/search", params={"q": "x", "city": "ankara"}).status_code == 422
    browse = client.get("/api/search", params={"city": "istanbul", "category": "places", "limit": 3}).json()
    assert len(browse["results"]) == 3


def test_entry_endpoint(client):
    first = client.get("/api/search", params={"q": "Side antik kenti"}).json()["results"][0]
    entry = client.get(f"/api/entries/{first['entry_id']}").json()
    assert entry["title"] == "Side Antik Kenti" and len(entry["text"]) > 200 and entry["url"].startswith("https://")
    assert client.get("/api/entries/999999").status_code == 404


def test_plan_endpoint(client):
    res = client.post("/api/plan", json={"city": "antalya", "days": 2, "interests": "şelale"})
    body = res.json()
    assert res.status_code == 200 and len(body["days"]) == 2 and body["note"]
    refs = {p["ref"] for d in body["days"] for p in d["places"]}
    assert refs <= {s["n"] for s in body["sources"]}
    assert client.post("/api/plan", json={"city": "ankara"}).status_code == 422
    assert client.post("/api/plan", json={"city": "antalya", "days": 30}).status_code == 422


def test_chat_streams_sse_events_offline(client):
    res = client.post("/api/chat", json={"message": "Side antik kentinde ne görebilirim?"})
    assert res.status_code == 200 and res.headers["content-type"].startswith("text/event-stream")
    events = parse_sse(res.text)
    kinds = [k for k, _ in events]
    assert kinds[0] == "mode" and kinds[-1] == "done" and "token" in kinds
    sources = dict(events)["sources"]
    assert sources[0]["title"] == "Side Antik Kenti"


def test_chat_validation(client):
    assert client.post("/api/chat", json={"message": ""}).status_code == 422
    assert client.post("/api/chat", json={"message": "x" * 1001}).status_code == 422
    bad = {"message": "x", "history": [{"role": "system", "content": "enjekte"}]}
    assert client.post("/api/chat", json=bad).status_code == 422


def test_chat_rate_limit(db):
    c = TestClient(create_app(Settings(rate_limit_per_min=2), db=db))
    codes = [c.post("/api/chat", json={"message": "Side"}).status_code for _ in range(3)]
    assert codes == [200, 200, 429]
    assert int(c.post("/api/chat", json={"message": "Side"}).headers["retry-after"]) >= 1


class EchoLLM:
    async def stream(self, messages, tools=None):
        yield StreamEvent("token", text="Merhaba")


def test_chat_uses_llm_then_falls_back_when_daily_cap_is_hit(db):
    c = TestClient(create_app(Settings(daily_llm_cap=1), db=db, llm=EchoLLM()))
    assert c.get("/health").json()["mode"] == "llm"
    first = parse_sse(c.post("/api/chat", json={"message": "Side"}).text)
    assert first[0] == ("mode", {"mode": "llm"})
    second = parse_sse(c.post("/api/chat", json={"message": "Side antik kenti"}).text)
    assert second[0][0] == "notice" and dict(second)["done"]["mode"] == "offline"


def test_model_is_required_for_llm_mode(db):
    app = create_app(Settings(openai_api_key="sk-x", llm_model=None), db=db)
    assert TestClient(app).get("/health").json()["mode"] == "offline"
    app = create_app(Settings(openai_api_key="sk-x", llm_model="m"), db=db)
    assert TestClient(app).get("/health").json()["mode"] == "llm"
