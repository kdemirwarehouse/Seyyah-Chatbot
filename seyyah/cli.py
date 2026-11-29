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

def cmd_eval(args: argparse.Namespace) -> int:
    from .evaluate import DEFAULT_QA, evaluate, load_cases

    db = Database.build()
    sets = [("qa", DEFAULT_QA), ("qa_hard", DEFAULT_QA.with_name("qa_hard.json"))]
    if args.file:
        sets = [(Path(args.file).stem, Path(args.file))]
    print(f"{'set':<9}{'mod':<8}{'n':>4}{'hit@1':>8}{'hit@3':>8}{'hit@5':>8}{'MRR':>8}")
    for name, path in sets:
        cases = load_cases(path)
        for label, intent in (("düz", False), ("niyet", True)):
            r = evaluate(db, cases, use_intent=intent)
            print(f"{name:<9}{label:<8}{r.total:>4}{r.hit1:>8.3f}{r.hit3:>8.3f}{r.hit5:>8.3f}{r.mrr:>8.3f}")
            if args.verbose and intent:
                for f in r.failures:
                    print(f"   ✗ {f['q']} -> {f['got']} (beklenen: {f['expect']})")
    return 0
