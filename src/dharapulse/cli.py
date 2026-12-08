"""Command line entry point: ``dharapulse search|fetch --corridor <id>``."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Sequence
from dataclasses import asdict
from datetime import date, timedelta
from pathlib import Path

from dharapulse.corridors.config import DEFAULT_DIR, CorridorError, load_corridor
from dharapulse.ingest.auth import CredentialsMissing
from dharapulse.ingest.layers import DEFAULT_RASTER_LAYERS
from dharapulse.ingest.search import GunwGranule, SearchFn, search_gunw


def _date(value: str) -> date:
    return date.fromisoformat(value)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="dharapulse", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)

    def common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument(
            "--corridor", required=True, help="corridor id, e.g. bengaluru-metro-purple-line"
        )
        sp.add_argument("--start", type=_date, help="YYYY-MM-DD (default: 60 days ago)")
        sp.add_argument("--end", type=_date, help="YYYY-MM-DD (default: today)")
        sp.add_argument("--max-results", type=int, default=250)
        sp.add_argument(
            "--corridor-dir",
            type=Path,
            default=Path(os.environ.get("DHARAPULSE_CORRIDOR_DIR", DEFAULT_DIR)),
        )

    s = sub.add_parser("search", help="list NISAR GUNW pairs over a corridor")
    common(s)
    s.add_argument("--json", action="store_true", help="machine-readable output")

    f = sub.add_parser("fetch", help="subset GUNW layers over a corridor into COGs")
    common(f)
    f.add_argument("--limit", type=int, default=2, help="max granules to fetch (default 2)")
    f.add_argument("--layers", nargs="+", default=list(DEFAULT_RASTER_LAYERS))
    f.add_argument(
        "--out", type=Path, default=Path(os.environ.get("DHARAPULSE_DATA_DIR", "data")) / "gunw"
    )
    f.add_argument("--dry-run", action="store_true", help="show what would be read, fetch nothing")
    return p


def _row(g: GunwGranule) -> str:
    flag = "" if g.is_nominal_pair else f"  (non-nominal {g.temporal_baseline_days}d pair)"
    return (
        f"{g.reference_start:%Y-%m-%d} -> {g.secondary_start:%Y-%m-%d}  "
        f"path {g.path_number} frame {g.frame_number} {g.flight_direction or '?':<10} {g.scene_name}{flag}"
    )


def run(argv: Sequence[str] | None = None, *, search_fn: SearchFn | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        corridor = load_corridor(args.corridor, args.corridor_dir)
    except CorridorError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    end = args.end or date.today()
    start = args.start or end - timedelta(days=60)
    granules = search_gunw(
        corridor.region_bbox, start, end, max_results=args.max_results, search_fn=search_fn
    )

    if args.command == "search":
        if args.json:
            print(json.dumps([asdict(g) for g in granules], default=str, indent=2))
        else:
            print(f"{len(granules)} GUNW pair(s) over {corridor.name}")
            for g in granules:
                print("  " + _row(g))
        return 0

    chosen = granules[-args.limit :] if args.limit else granules
    full = sum(g.h5_bytes or 0 for g in chosen)
    print(
        f"{len(chosen)} granule(s); full HDF5 size {full / 1e9:.1f} GB, reading only the corridor window"
    )
    for g in chosen:
        print("  " + _row(g))
    if args.dry_run or not chosen:
        return 0
    from dharapulse.ingest.fetch import earthaccess_opener, fetch_subsets

    try:
        with earthaccess_opener() as opener:
            results = fetch_subsets(
                chosen, corridor.region_bbox, args.out / corridor.id, opener, layers=args.layers
            )
    except CredentialsMissing as exc:
        print(str(exc), file=sys.stderr)
        return 3
    for r in results:
        print(f"wrote {len(r.files)} COG(s) {r.window.shape} px for {r.granule_id}")
    return 0


def main() -> None:
    raise SystemExit(run())
