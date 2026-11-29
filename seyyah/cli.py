"""Komut satırı: `seyyah ask | stats | eval | serve | mcp`."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from .agent import run_agent
from .config import Settings
from .db import Database
from .tools import ToolContext


def _utf8() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def cmd_ask(args: argparse.Namespace) -> int:
    async def go() -> None:
        ctx = ToolContext(Database.build())
        async for ev in run_agent(args.question, [], ctx, None):
            if ev["event"] == "token":
                print(ev["data"]["t"], end="", flush=True)
            elif ev["event"] == "sources":
                print("\n\nKaynaklar:")
                for s in ev["data"]:
                    print(f"  [{s['n']}] {s['title']} — {s['url']}")

    asyncio.run(go())
    return 0


def cmd_stats(_: argparse.Namespace) -> int:
    stats = Database.build().stats()
    print(f"{stats['entries']} kayıt, {stats['chunks']} parça")
    for key, n in sorted(stats["by_city_category"].items()):
        print(f"  {key:<18} {n}")
    return 0
