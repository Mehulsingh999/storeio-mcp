"""StoreIO inventory as an MCP server. Any MCP client (Claude Desktop, Claude Code, your own agent) can use it.

Two versions of the SAME tools, same code underneath:
  TOOL_DOCS=clear  (default) good names for inputs, real descriptions, errors that say how to fix the call
  TOOL_DOCS=vague  the kind of thin wrapper many teams ship first: one-line descriptions, bare errors

Run directly to test:  python server.py   (it waits silently for an MCP client on stdin/stdout)
"""
from __future__ import annotations

import os
from typing import Annotated

from mcp.server.fastmcp import FastMCP
from pydantic import Field

import store

VARIANT = os.getenv("TOOL_DOCS", "clear")
mcp = FastMCP("storeio-inventory", log_level="WARNING")
STORE_LIST = ", ".join(store.STORES)


def _call(fn, *args):
    try:
        return fn(*args)
    except store.NotFound as e:
        return {"error": e.helpful if VARIANT == "clear" else e.short}


if VARIANT == "vague":
    @mcp.tool(description="Search.")
    def search_products(q: str) -> list | dict:
        return _call(store.search_products, q)

    @mcp.tool(description="Get stock.")
    def get_stock(id: str, loc: str) -> dict:
        return _call(store.stock, id, loc)

    @mcp.tool(description="Get sales.")
    def get_sales(id: str, loc: str) -> dict:
        return _call(store.sales, id, loc)

    @mcp.tool(description="Low stock.")
    def low_stock(loc: str) -> list | dict:
        return _call(store.low_stock, loc)

    @mcp.tool(description="Transfer.")
    def propose_transfer(id: str, src: str, dst: str, n: int) -> dict:
        return _call(store.propose_transfer, id, src, dst, n)

else:
    SKU = Annotated[str, Field(description="Product SKU, e.g. BEV-SYR-002. Get it from search_products if you only know the name.")]
    STORE = Annotated[str, Field(description=f"Store name, exact spelling: {STORE_LIST}.")]

    @mcp.tool(description="Find products by name or keyword (e.g. 'caramel syrup', 'oat milk'). Returns up to 5 "
                          "matches with their SKU. Call this first when the user names a product instead of a SKU.")
    def search_products(query: Annotated[str, Field(description="Product name or keywords.")]) -> list | dict:
        return _call(store.search_products, query)

    @mcp.tool(description="Units currently on the shelf (on hand) for one product at one store. "
                          "This is stock, NOT sales.")
    def get_stock(sku: SKU, store_name: STORE) -> dict:
        return _call(store.stock, sku, store_name)

    @mcp.tool(description="Units SOLD in the last 30 days for one product at one store. This is sales, NOT stock.")
    def get_sales(sku: SKU, store_name: STORE) -> dict:
        return _call(store.sales, sku, store_name)

    @mcp.tool(description=f"Products at one store with less than {store.LOW_DAYS} days of stock left, based on the "
                          "last 30 days of sales. Sorted most urgent first. Includes days_of_cover.")
    def low_stock(store_name: STORE) -> list | dict:
        return _call(store.low_stock, store_name)

    @mcp.tool(description="PROPOSE moving units of one product between two stores. Does not move anything: it "
                          "creates a proposal a store manager must approve. Returns how many the source store "
                          "would have left (from_after).")
    def propose_transfer(sku: SKU, from_store: STORE, to_store: STORE,
                         qty: Annotated[int, Field(description="Units to move, at least 1.")]) -> dict:
        return _call(store.propose_transfer, sku, from_store, to_store, qty)


if __name__ == "__main__":
    mcp.run()
