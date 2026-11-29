"""The store data and the actual logic. The MCP server is a thin layer on top of this."""
from __future__ import annotations

import csv
import difflib
import json
import pathlib
import time

ROOT = pathlib.Path(__file__).resolve().parent
ROWS = list(csv.DictReader((ROOT / "data" / "inventory.csv").open(encoding="utf-8")))
for r in ROWS:
    r["on_hand"], r["sold_30d"] = int(r["on_hand"]), int(r["sold_30d"])
STORES = sorted({r["store"] for r in ROWS})
PRODUCTS = {r["sku"]: r["name"] for r in ROWS}
PROPOSALS = ROOT / "data" / "proposals.json"
LOW_DAYS = 7


class NotFound(Exception):
    def __init__(self, short: str, helpful: str):
        super().__init__(short)
        self.short, self.helpful = short, helpful


def _row(sku: str, store: str) -> dict:
    if store not in STORES:
        near = difflib.get_close_matches(store.title(), STORES, n=1, cutoff=0.4)
        raise NotFound("not found", f"Unknown store '{store}'. Valid stores (exact spelling): {', '.join(STORES)}."
                       + (f" Did you mean '{near[0]}'?" if near else ""))
    if sku not in PRODUCTS:
        near = difflib.get_close_matches(sku.upper(), PRODUCTS, n=2, cutoff=0.6)
        hint = "; ".join(f"{s} ({PRODUCTS[s]})" for s in near)
        raise NotFound("not found", f"Unknown SKU '{sku}'. Use search_products to find SKUs by name."
                       + (f" Close matches: {hint}." if near else ""))
    return next(r for r in ROWS if r["sku"] == sku and r["store"] == store)


def search_products(query: str) -> list[dict]:
    words = [w.rstrip("s") for w in query.lower().replace("-", " ").split() if len(w) > 1]
    hits = []
    for sku, name in PRODUCTS.items():
        n = name.lower()
        score = sum(w in n for w in words)
        if score:
            hits.append((score, sku, name))
    hits.sort(key=lambda h: (-h[0], h[1]))
    return [{"sku": s, "name": n} for _, s, n in hits[:5]]


def stock(sku: str, store: str) -> dict:
    r = _row(sku, store)
    return {"store": store, "sku": sku, "name": r["name"], "on_hand": r["on_hand"]}


def sales(sku: str, store: str) -> dict:
    r = _row(sku, store)
    return {"store": store, "sku": sku, "name": r["name"], "sold_last_30_days": r["sold_30d"]}


def days_of_cover(r: dict) -> float:
    per_day = r["sold_30d"] / 30
    return round(r["on_hand"] / per_day, 1) if per_day else 999.0


def low_stock(store: str) -> list[dict]:
    if store not in STORES:
        _row(next(iter(PRODUCTS)), store)  # raises the helpful error
    out = [{"sku": r["sku"], "name": r["name"], "on_hand": r["on_hand"], "days_of_cover": days_of_cover(r)}
           for r in ROWS if r["store"] == store and days_of_cover(r) < LOW_DAYS]
    return sorted(out, key=lambda x: x["days_of_cover"])


def propose_transfer(sku: str, from_store: str, to_store: str, qty: int) -> dict:
    """Never moves stock. Writes a proposal a manager must approve (the Day 7 lesson)."""
    src, _ = _row(sku, from_store), _row(sku, to_store)
    qty = int(qty)
    if qty <= 0 or qty > src["on_hand"]:
        raise NotFound("bad qty", f"qty must be between 1 and {src['on_hand']} ({from_store} has {src['on_hand']}).")
    props = json.loads(PROPOSALS.read_text()) if PROPOSALS.exists() else []
    p = {"id": f"TR-{len(props) + 1:03d}", "sku": sku, "from": from_store, "to": to_store, "qty": qty,
         "from_after": src["on_hand"] - qty, "status": "pending_manager_approval", "created": time.strftime("%Y-%m-%d %H:%M")}
    PROPOSALS.write_text(json.dumps(props + [p], indent=2))
    return p
