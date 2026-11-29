import asyncio
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import evaluate as ev  # noqa: E402
import store  # noqa: E402
from mcp import ClientSession  # noqa: E402
from mcp.client.stdio import StdioServerParameters, stdio_client  # noqa: E402


def test_data_and_search():
    assert len(store.ROWS) == 120 and len(store.STORES) == 5
    assert store.search_products("caramel syrup")[0]["sku"] == "BEV-SYR-002"
    assert store.search_products("oat milk")[0]["sku"] == "DRY-MLK-004"


def test_helpful_errors():
    try:
        store.stock("BEV-SYR-02", "Riverside")
    except store.NotFound as e:
        assert "BEV-SYR-002" in e.helpful and e.short == "not found"
    try:
        store.stock("BEV-SYR-002", "down town")
    except store.NotFound as e:
        assert "Downtown" in e.helpful


def test_transfer_is_only_a_proposal(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "PROPOSALS", tmp_path / "p.json")
    before = store.stock("BEV-SYR-002", "Lakeside")["on_hand"]
    p = store.propose_transfer("BEV-SYR-002", "Lakeside", "Downtown", 4)
    assert p["status"] == "pending_manager_approval" and p["from_after"] == before - 4
    assert store.stock("BEV-SYR-002", "Lakeside")["on_hand"] == before


def test_questions_and_parser():
    qs = json.loads((ROOT / "data" / "questions.json").read_text())
    assert len(qs) == 10
    assert ev.parse_number("**ANSWER:** 29") == 29 and ev.parse_number("none") is None


def _list(variant):
    async def go():
        p = StdioServerParameters(command=sys.executable, args=[str(ROOT / "server.py")],
                                  env={**os.environ, "TOOL_DOCS": variant})
        async with stdio_client(p) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                tools = (await s.list_tools()).tools
                out = await s.call_tool("get_stock", {"sku": "BEV-SYR-02", "store_name": "Riverside"} if variant == "clear"
                                        else {"id": "BEV-SYR-02", "loc": "Riverside"})
                return tools, "\n".join(c.text for c in out.content)
    return asyncio.run(go())


def test_mcp_server_both_variants():
    clear, err_c = _list("clear")
    vague, err_v = _list("vague")
    assert {t.name for t in clear} == {t.name for t in vague}
    assert len(clear[0].description) > len(vague[0].description)
    assert "BEV-SYR-002" in err_c and "BEV-SYR-002" not in err_v
