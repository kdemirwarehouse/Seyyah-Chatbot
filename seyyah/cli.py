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

def cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    s = Settings.from_env()
    mode = "LLM" if (s.openai_api_key and s.llm_model) else "çevrimdışı (OPENAI_API_KEY + SEYYAH_LLM_MODEL yok)"
    print(f"[seyyah] mod: {mode}")
    uvicorn.run("seyyah.api:app_factory", factory=True, host=args.host, port=args.port, reload=args.reload)
    return 0


def cmd_mcp(_: argparse.Namespace) -> int:
    from .mcp_server import main as mcp_main

    mcp_main()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="seyyah", description="Seyyah seyahat asistanı")
    sub = parser.add_subparsers(dest="command", required=True)
    ask = sub.add_parser("ask", help="Çevrimdışı modda bir soru sor")
    ask.add_argument("question")
    ask.set_defaults(func=cmd_ask)
    sub.add_parser("stats", help="Bilgi tabanı istatistikleri").set_defaults(func=cmd_stats)
    ev = sub.add_parser("eval", help="Erişim kalitesi (hit@k, MRR)")
    ev.add_argument("--file", help="Tek bir soru dosyası (varsayılan: eval/qa.json ve qa_hard.json)")
    ev.add_argument("-v", "--verbose", action="store_true", help="Başarısız soruları listele")
    ev.set_defaults(func=cmd_eval)
    serve = sub.add_parser("serve", help="API'yi başlat")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--reload", action="store_true")
    serve.set_defaults(func=cmd_serve)
    sub.add_parser("mcp", help="MCP sunucusunu stdio üzerinden başlat").set_defaults(func=cmd_mcp)
    return parser


def main(argv: list[str] | None = None) -> int:
    _utf8()
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
