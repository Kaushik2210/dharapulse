"""Command line entry point: ``dharapulse search|fetch|baseline|geometry --corridor <id>``."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Callable, Sequence
from dataclasses import asdict
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from dharapulse.alerts.analysis import AnalysisError, analyze
from dharapulse.alerts.gate import GateParams
from dharapulse.corridors.config import DEFAULT_DIR, CorridorError, load_corridor
from dharapulse.corridors.osm import (
    PostFn,
    RouteGeometryError,
    line_from_ways,
    line_length_m,
    line_to_geojson,
    pick_route,
    query_overpass,
    to_geojson,
)
from dharapulse.envfile import load_project_env
from dharapulse.ingest.auth import CredentialsMissing
from dharapulse.ingest.layers import DEFAULT_RASTER_LAYERS
from dharapulse.ingest.search import GunwGranule, SearchFn, bbox_to_wkt, search_gunw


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
    f.add_argument(
        "--track", type=int, help="only this NISAR path number (pick one that covers the corridor)"
    )
    f.add_argument("--layers", nargs="+", default=list(DEFAULT_RASTER_LAYERS))
    f.add_argument(
        "--out", type=Path, default=Path(os.environ.get("DHARAPULSE_DATA_DIR", "data")) / "gunw"
    )
    f.add_argument("--dry-run", action="store_true", help="show what would be read, fetch nothing")

    b = sub.add_parser(
        "baseline", help="match Sentinel-1 pairs to the NISAR pairs and queue HyP3 InSAR jobs"
    )
    common(b)
    b.add_argument(
        "--tolerance", type=int, default=3, help="max days between S1 and NISAR dates (default 3)"
    )
    b.add_argument(
        "--submit",
        action="store_true",
        help="really submit to HyP3 (spends credits); default is a dry run",
    )
    a = sub.add_parser("analyze", help="run the consistency gate on the fetched pairs of one track")
    a.add_argument("--corridor", required=True)
    a.add_argument("--track", type=int, required=True, help="NISAR path number to analyse")
    a.add_argument(
        "--corridor-dir",
        type=Path,
        default=Path(os.environ.get("DHARAPULSE_CORRIDOR_DIR", DEFAULT_DIR)),
    )
    a.add_argument(
        "--data-dir",
        type=Path,
        default=Path(os.environ.get("DHARAPULSE_DATA_DIR", "data")) / "gunw",
    )
    a.add_argument("--geometry", type=Path, help="default: corridors/<id>.geojson")
    a.add_argument("--out", type=Path, help="default: data/alerts/<id>.json")
    a.add_argument(
        "--s1-dir",
        type=Path,
        help="folder with extracted HyP3 Sentinel-1 products; adds a corroboration to each alert",
    )
    a.add_argument("--abs-floor-cm", type=float, default=GateParams.abs_floor_cm)
    a.add_argument("--z", type=float, default=GateParams.z)
    a.add_argument("--min-consecutive", type=int, default=GateParams.min_consecutive)
    g = sub.add_parser("geometry", help="save the corridor centreline from OpenStreetMap")
    g.add_argument("--corridor", required=True)
    g.add_argument(
        "--corridor-dir",
        type=Path,
        default=Path(os.environ.get("DHARAPULSE_CORRIDOR_DIR", DEFAULT_DIR)),
    )
    g.add_argument("--out", type=Path, help="default: corridors/<id>.geojson")
    return p


def _analyze(corridor: Any, args: argparse.Namespace) -> int:
    params = GateParams(
        abs_floor_cm=args.abs_floor_cm, z=args.z, min_consecutive=args.min_consecutive
    )
    geometry = args.geometry or args.corridor_dir / f"{corridor.id}.geojson"
    out = (
        args.out
        or Path(os.environ.get("DHARAPULSE_DATA_DIR", "data")) / "alerts" / f"{corridor.id}.json"
    )
    try:
        doc = analyze(
            args.data_dir / corridor.id,
            geometry,
            corridor.id,
            args.track,
            corridor.buffer_m,
            corridor.segment_length_m,
            params,
            args.s1_dir,
        )
    except (AnalysisError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 5
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    n = len(doc["alerts"])
    print(
        f"track {doc['track']}: {doc['n_pairs']} pair(s), {doc['n_segments']} segment(s), "
        f"{doc['n_flagged_segment_pairs']} flagged segment-pair(s), {n} alert(s) -> {out}"
    )
    for al in doc["alerts"]:
        lo, hi = al["along_track_m"]
        print(
            f"  segment {al['segment']} ({lo / 1000:.1f}-{hi / 1000:.1f} km along the line): "
            f"{al['total_los_cm']:+.1f} cm {al['sign_meaning']} over "
            f"{al['pairs'][0]['reference']} to {al['pairs'][-1]['secondary']} - {al['finding']}"
        )
    return 0


def _geometry(corridor: Any, out: Path, osm_post_fn: PostFn | None) -> int:
    doc = query_overpass(corridor.overpass_body(), post_fn=osm_post_fn)
    try:
        if any(e.get("type") == "relation" for e in doc.get("elements", [])):
            rel = pick_route(doc)
            gj = to_geojson(rel, corridor.id)
            what = f"OSM relation {rel['id']}"
        else:
            line = line_from_ways(doc)
            gj = line_to_geojson(line, corridor.id)
            n_ways = sum(1 for e in doc["elements"] if e.get("type") == "way")
            what = f"{n_ways} way(s)"
    except RouteGeometryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 4
    out.write_text(json.dumps(gj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    coords = gj["features"][0]["geometry"]["coordinates"]
    km = line_length_m([(x, y) for x, y in coords]) / 1000
    print(f"{what}: {km:.1f} km, {len(gj['features']) - 1} stop(s) -> {out}")
    return 0


def _row(g: GunwGranule) -> str:
    flag = "" if g.is_nominal_pair else f"  (non-nominal {g.temporal_baseline_days}d pair)"
    return (
        f"{g.reference_start:%Y-%m-%d} -> {g.secondary_start:%Y-%m-%d}  "
        f"path {g.path_number} frame {g.frame_number} {g.flight_direction or '?':<10} {g.scene_name}{flag}"
    )


def _baseline(
    corridor_id: str,
    region_bbox: tuple[float, float, float, float],
    granules: Sequence[GunwGranule],
    start: date,
    end: date,
    args: argparse.Namespace,
    s1_search_fn: SearchFn | None,
    hyp3_connect: Callable[[], Any] | None,
) -> int:
    from dharapulse.ingest.hyp3 import connect_hyp3, submit_baseline
    from dharapulse.ingest.s1 import match_pairs, search_s1_slc

    nisar = sorted(
        {
            (g.reference_start.date(), g.secondary_start.date())
            for g in granules
            if g.is_nominal_pair
        }
    )
    pad = timedelta(days=args.tolerance)
    scenes = search_s1_slc(bbox_to_wkt(region_bbox), start - pad, end + pad, search_fn=s1_search_fn)
    pairs = match_pairs(nisar, scenes, max_offset_days=args.tolerance)
    print(
        f"{len(pairs)} Sentinel-1 pair(s) matched to {len(nisar)} NISAR pair date(s) "
        f"from {len(scenes)} scene(s), tolerance {args.tolerance} d"
    )
    client: Any = None
    if args.submit:
        try:
            client = (hyp3_connect or connect_hyp3)()
        except CredentialsMissing as exc:
            print(str(exc), file=sys.stderr)
            return 3
    for sub in submit_baseline(client, pairs, corridor_id, dry_run=not args.submit):
        p = sub.pair
        print(
            f"  {sub.status:<9} {sub.name}  NISAR {p.nisar_reference} -> {p.nisar_secondary}  "
            f"(max offset {p.max_offset_days} d)"
        )
    if not args.submit and pairs:
        print("dry run: nothing submitted. Add --submit to queue these jobs on HyP3.")
    return 0


def run(
    argv: Sequence[str] | None = None,
    *,
    search_fn: SearchFn | None = None,
    s1_search_fn: SearchFn | None = None,
    hyp3_connect: Callable[[], Any] | None = None,
    osm_post_fn: PostFn | None = None,
) -> int:
    args = build_parser().parse_args(argv)
    try:
        corridor = load_corridor(args.corridor, args.corridor_dir)
    except CorridorError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.command == "analyze":
        return _analyze(corridor, args)
    if args.command == "geometry":
        out = args.out or args.corridor_dir / f"{corridor.id}.geojson"
        return _geometry(corridor, out, osm_post_fn)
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

    if args.command == "baseline":
        return _baseline(
            corridor.id,
            corridor.region_bbox,
            granules,
            start,
            end,
            args,
            s1_search_fn,
            hyp3_connect,
        )

    if args.track is not None:
        granules = [g for g in granules if g.path_number == args.track]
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
    load_project_env()
    raise SystemExit(run())
