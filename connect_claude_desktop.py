"""Adds this server to Claude Desktop's config (backs up the old file first).

  python connect_claude_desktop.py          # shows what it will add
  python connect_claude_desktop.py --write  # adds it, then fully quit and reopen Claude Desktop
"""
import json
import os
import pathlib
import shutil
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent
appdata = os.getenv("APPDATA")
cfg = (pathlib.Path(appdata) / "Claude" / "claude_desktop_config.json") if appdata else \
    pathlib.Path.home() / "Library" / "Application Support" / "Claude" / "claude_desktop_config.json"
entry = {"command": sys.executable, "args": [str(ROOT / "server.py")], "env": {"TOOL_DOCS": "clear"}}

print("Config file:", cfg)
print("Adding:", json.dumps({"storeio-inventory": entry}, indent=2))
if "--write" not in sys.argv:
    sys.exit("\nNothing written. Run again with --write to add it.")
data = {}
if cfg.exists():
    shutil.copy(cfg, cfg.with_suffix(f".backup-{time.strftime('%Y%m%d-%H%M%S')}.json"))
    text = cfg.read_text(encoding="utf-8").strip()
    data = json.loads(text) if text else {}
data.setdefault("mcpServers", {})["storeio-inventory"] = entry
cfg.parent.mkdir(parents=True, exist_ok=True)
cfg.write_text(json.dumps(data, indent=2), encoding="utf-8")
print("\nDone. Fully quit Claude Desktop (system tray -> Quit) and open it again.")
