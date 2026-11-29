import asyncio
import json

import httpx
import pytest

from seyyah.llm import LLMError, OpenAIClient


def sse(*chunks):
    body = "".join(f"data: {json.dumps(c)}\n\n" for c in chunks) + "data: [DONE]\n\n"
    return body.encode()


def client_for(handler):
    return OpenAIClient("sk-secret", "https://llm.example.test/v1", model="m", http=httpx.AsyncClient(transport=httpx.MockTransport(handler)))


async def collect(client, **kw):
    return [e async for e in client.stream([{"role": "user", "content": "x"}], **kw)]


def test_streams_tokens_and_sends_auth_and_payload():
    seen = {}

    def handler(request):
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, content=sse(
            {"choices": [{"delta": {"content": "Mer"}}]}, {"choices": [{"delta": {"content": "haba"}}]}))

    events = asyncio.run(collect(client_for(handler)))
    assert [e.text for e in events] == ["Mer", "haba"]
    assert seen["auth"] == "Bearer sk-secret" and seen["body"]["stream"] is True and seen["body"]["model"] == "m"


def test_assembles_fragmented_tool_calls():
    def handler(request):
        return httpx.Response(200, content=sse(
            {"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "c1", "function": {"name": "search_guide", "arguments": '{"query":'}}]}}]},
            {"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": '"kale"}'}}]}}]},
            {"choices": [{"delta": {"tool_calls": [{"index": 1, "id": "c2", "function": {"name": "plan_trip", "arguments": "{}"}}]}}]}))

    events = asyncio.run(collect(client_for(handler), tools=[{"type": "function"}]))
    calls = events[-1].calls
    assert [(c.id, c.name) for c in calls] == [("c1", "search_guide"), ("c2", "plan_trip")]
    assert json.loads(calls[0].arguments) == {"query": "kale"}


def test_http_errors_become_llm_errors_without_leaking_the_key():
    client = client_for(lambda r: httpx.Response(401, json={"error": "bad key sk-secret"}))
    with pytest.raises(LLMError) as exc:
        asyncio.run(collect(client))
    assert "401" in str(exc.value) and "sk-secret" not in str(exc.value)


def test_network_and_malformed_stream_errors():
    def boom(request):
        raise httpx.ConnectError("down")

    with pytest.raises(LLMError):
        asyncio.run(collect(client_for(boom)))
    with pytest.raises(LLMError):
        asyncio.run(collect(client_for(lambda r: httpx.Response(200, content=b"data: {bozuk\n\n"))))
