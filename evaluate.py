"""Connects to server.py over MCP (exactly like Claude Desktop does), hands its tools to Claude,
and asks 10 store questions. Runs twice: vague tool docs vs. clear tool docs.

  python evaluate.py            # shows the estimated cost and asks first
  python evaluate.py --yes
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import pathlib
import re
import sys
import time

from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

load_dotenv()
ROOT = pathlib.Path(__file__).resolve().parent
MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")
PRICE = {"input": 3.00, "output": 15.00}
FORMAT = "\n\nFinish with one last line: ANSWER: followed by the number only, no units or words."
SYSTEM = "You help store managers using the inventory tools. Use the tools; never guess numbers."
MAX_ROUNDS = 8


def parse_number(text: str):
    i = text.upper().rfind("ANSWER")
    if i == -1:
        return None
    m = re.search(r"-?\d[\d,]*(?:\.\d+)?", text[i + 6:])
    return float(m.group().replace(",", "")) if m else None


def get_client():
    import anthropic
    key = (os.getenv("ANTHROPIC_API_KEY") or "").strip().strip('"').strip("'").strip()
    return anthropic.Anthropic(api_key=key or None, max_retries=3, timeout=120)


async def ask(session, tools, client, question: str) -> dict:
    msgs = [{"role": "user", "content": question + FORMAT}]
    calls, errors, tin, tout, text = [], 0, 0, 0, ""
    for _ in range(MAX_ROUNDS):
        r = client.messages.create(model=MODEL, max_tokens=700, system=SYSTEM, tools=tools, messages=msgs)
        tin, tout = tin + r.usage.input_tokens, tout + r.usage.output_tokens
        msgs.append({"role": "assistant", "content": r.content})
        text = " ".join(b.text for b in r.content if b.type == "text") or text
        uses = [b for b in r.content if b.type == "tool_use"]
        if not uses:
            break
        results = []
        for b in uses:
            out = await session.call_tool(b.name, dict(b.input or {}))
            body = "\n".join(getattr(c, "text", "") for c in out.content)
            bad = out.isError or '"error"' in body
            errors += bad
            calls.append({"tool": b.name, "args": dict(b.input or {}), "error": bool(bad), "result": body[:300]})
            results.append({"type": "tool_result", "tool_use_id": b.id, "content": body or "(empty)"})
        msgs.append({"role": "user", "content": results})
    return {"answer": text, "calls": calls, "errors": errors, "tokens_in": tin, "tokens_out": tout,
            "cost": (tin * PRICE["input"] + tout * PRICE["output"]) / 1_000_000}


async def run_variant(variant: str, questions: list[dict], client) -> list[dict]:
    params = StdioServerParameters(command=sys.executable, args=[str(ROOT / "server.py")],
                                   env={**os.environ, "TOOL_DOCS": variant})
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            listed = await session.list_tools()
            tools = [{"name": t.name, "description": t.description or "", "input_schema": t.inputSchema}
                     for t in listed.tools]
            rows = []
            print(f"\n== {variant} tool docs ({len(tools)} tools) ==")
            for i, q in enumerate(questions, 1):
                t0 = time.time()
                r = await ask(session, tools, client, q["q"])
                got = parse_number(r["answer"])
                r.update(q=q["q"], truth=q["answer"], got=got, seconds=round(time.time() - t0, 1),
                         correct=got is not None and abs(got - q["answer"]) < 0.01)
                print(f"  q{i:<2} {'ok   ' if r['correct'] else 'WRONG'} truth={q['answer']:<4} got={got}  "
                      f"tool calls={len(r['calls'])} errors={r['errors']}")
                rows.append(r)
            return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--variants", nargs="+", default=["vague", "clear"], choices=["vague", "clear"])
    a = ap.parse_args()
    questions = json.loads((ROOT / "data" / "questions.json").read_text(encoding="utf-8"))
    est = len(questions) * len(a.variants) * (4 * 2500 * PRICE["input"] + 400 * PRICE["output"]) / 1_000_000
    print(f"{len(questions)} questions x {len(a.variants)} versions. Estimated worst-case cost: ${est:.2f}")
    if not a.yes and input("Run it? [y/N] ").strip().lower() != "y":
        sys.exit("Cancelled. Nothing was spent.")
    client = get_client()
    results = {v: asyncio.run(run_variant(v, questions, client)) for v in a.variants}
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "run.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("\n| Tool docs | Correct | Tool calls per question | Failed tool calls | Cost for 10 questions |")
    print("| --- | --- | --- | --- | --- |")
    for v, rows in results.items():
        n = len(rows)
        print(f"| {v} | {sum(r['correct'] for r in rows)}/{n} | {sum(len(r['calls']) for r in rows) / n:.1f} | "
              f"{sum(r['errors'] for r in rows)} | ${sum(r['cost'] for r in rows):.3f} |")


if __name__ == "__main__":
    main()
