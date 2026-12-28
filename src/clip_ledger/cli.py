"""CLI: clip-ledger add|list|update|summary"""
from __future__ import annotations

import argparse
import json

from .core import STATUSES, Ledger


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="clip-ledger", description=__doc__)
    parser.add_argument("--db", default="clip-ledger.db")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("add", help="record a clip")
    p.add_argument("campaign")
    p.add_argument("title")
    p.add_argument("--url", default="")
    p.add_argument("--status", choices=STATUSES, default="draft")
    p.add_argument("--views", type=int, default=0)
    p.add_argument("--cpm", type=float, default=0.0, help="$ per 1,000 eligible views")
    p.add_argument("--threshold", type=int, default=1000)
    p.add_argument("--max-payout", type=float, default=0.0)

    p = sub.add_parser("update", help="change status/views/url of a clip")
    p.add_argument("id", type=int)
    p.add_argument("--status", choices=STATUSES)
    p.add_argument("--views", type=int)
    p.add_argument("--url")

    p = sub.add_parser("list", help="list clips")
    p.add_argument("--campaign")

    sub.add_parser("summary", help="totals: views, thresholds, expected vs potential payout")

    args = parser.parse_args(argv)
    ledger = Ledger(args.db)

    if args.cmd == "add":
        clip_id = ledger.add(
            args.campaign, args.title, url=args.url, status=args.status,
            views=args.views, cpm=args.cpm, threshold=args.threshold,
            max_payout=args.max_payout,
        )
        print(f"added clip #{clip_id}")
    elif args.cmd == "update":
        ledger.update(args.id, status=args.status, views=args.views, url=args.url)
        print(f"updated clip #{args.id}")
    elif args.cmd == "list":
        for c in ledger.list(args.campaign):
            need = f" (needs {c.views_to_threshold:,} more views)" if c.views_to_threshold else ""
            print(
                f"#{c.id} [{c.status}] {c.campaign} — {c.title}: "
                f"{c.views:,} views, est. ${c.estimated_earnings:.2f}{need}"
            )
    elif args.cmd == "summary":
        print(json.dumps(ledger.summary(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
