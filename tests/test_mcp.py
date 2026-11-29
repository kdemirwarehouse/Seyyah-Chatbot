import asyncio

import pytest

pytest.importorskip("mcp.server.mcpserver")

from seyyah.mcp_server import build_server  # noqa: E402


def call(server, name, args):
    async def go():
        return await server.call_tool(name, args)

    return asyncio.run(go())


def text_of(result) -> str:
    content = result[0] if isinstance(result, tuple) else getattr(result, "content", result)
    return " ".join(getattr(c, "text", str(c)) for c in content)


@pytest.fixture(scope="module")
def server():
    return build_server()


def test_server_exposes_the_three_tools(server):
    tools = asyncio.run(server.list_tools())
    assert {t.name for t in tools} == {"search_guide_tool", "plan_trip", "list_cities"}


def test_search_tool_returns_cited_answer_with_links(server):
    out = text_of(call(server, "search_guide_tool", {"query": "Harput kalesi", "city": "elazig"}))
    assert "Harput Kalesi" in out and "Kaynaklar:" in out and "kulturportali.gov.tr" in out


def test_plan_tool(server):
    out = text_of(call(server, "plan_trip", {"city": "istanbul", "days": 1}))
    assert "Gün 1:" in out
