# StoreIO Inventory MCP Server · Build #8

Store inventory exposed as an MCP server, so any MCP client (Claude Desktop, Claude Code, your own agent)
can use it without a custom integration. 5 stores x 24 products.

Tools: search_products, get_stock, get_sales, low_stock, propose_transfer (proposal only: a manager approves).

The experiment: the SAME tools in two versions.
- `TOOL_DOCS=vague`: one-line descriptions, terse input names, bare "not found" errors
- `TOOL_DOCS=clear`: real descriptions, valid values listed, errors that say how to fix the call

`evaluate.py` connects over MCP exactly like Claude Desktop does and asks 10 store questions with each version.

## Run (PowerShell, one line at a time)
```
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy C:\Users\Mehul\Downloads\cache-lab\cache-lab\.env .env
python diagnose.py
python evaluate.py --yes
python connect_claude_desktop.py --write
```
Then fully quit Claude Desktop (system tray -> Quit), reopen it, and ask:
"Which products are running low at Northgate? Propose a transfer for the most urgent one."
