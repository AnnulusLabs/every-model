"""every-model CLI — the complete automobile engineering archive."""
from __future__ import annotations

import argparse
import json

from every_model.core import EveryModel


def cmd_sources(args):
    em = EveryModel(args.db)
    sources = em.list_sources(access_filter=args.access)
    if args.format == "json":
        print(json.dumps(sources, indent=2))
    else:
        for s in sources:
            access = {"free": "FREE", "api-key": "KEY ", "restricted": "PAID"}.get(s["access"], "????")
            print(f"  [{access}] {s['name']:35s} {s['data_type']:10s} {s['coverage'][:50]}")
            if s.get("url"):
                print(f"          {s['url']}")


def cmd_search(args):
    em = EveryModel(args.db)
    results = em.search(args.query, limit=args.limit)
    if args.format == "json":
        print(json.dumps(results, indent=2))
    else:
        if not results:
            print(f"No vehicles found for '{args.query}'. Run 'harvest' to pull data.")
            return 0
        for r in results:
            print(f"  {r.get('year', '?'):>4}  {r.get('make', ''):15s} {r.get('model', ''):20s} {r.get('engine', '') or ''}")


def cmd_harvest(args):
    em = EveryModel(args.db)
    total = 0
    for year in range(args.start, args.end + 1):
        count = em.harvest_nhtsa_models(year)
        total += count
        if count:
            print(f"  {year}: {count} models")
    print(f"\nTotal harvested: {total}")


def cmd_stats(args):
    em = EveryModel(args.db)
    s = em.stats()
    if args.format == "json":
        print(json.dumps(s, indent=2))
    else:
        print(f"Vehicles: {s['total_vehicles']}")
        print(f"Sources:  {s['total_sources']}")
        if s["top_makes"]:
            print("\nTop makes:")
            for make, cnt in s["top_makes"].items():
                print(f"  {make}: {cnt}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="every-model",
        description="Every car ever built. Every schematic. Every propulsion system."
    )
    p.add_argument("--db", default="every_model.db")
    p.add_argument("--format", choices=["text", "json"], default="text")
    sub = p.add_subparsers(dest="command")

    src_p = sub.add_parser("sources", help="List data sources")
    src_p.add_argument("--access", default="", choices=["", "free", "api-key", "restricted"])

    search_p = sub.add_parser("search", help="Search vehicle database")
    search_p.add_argument("query")
    search_p.add_argument("--limit", type=int, default=50)

    harvest_p = sub.add_parser("harvest", help="Pull data from NHTSA")
    harvest_p.add_argument("--start", type=int, default=2020)
    harvest_p.add_argument("--end", type=int, default=2026)

    sub.add_parser("stats", help="Database statistics")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 0
    dispatch = {"sources": cmd_sources, "search": cmd_search,
                "harvest": cmd_harvest, "stats": cmd_stats}
    return dispatch[args.command](args)
