from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import transform as warp

from dharapulse.cli import run
from dharapulse.process.pair import PHASE_SIGN, WAVELENGTH_CM

X0, Y0 = 760_000.0, 1_445_000.0
ROWS, COLS = 60, 160
LINE_Y = 1_443_400.0
LINE_X = (761_000.0, 768_000.0)
PAIRS = [
    ("20261029", "20261110"),
    ("20261110", "20261122"),
    ("20261122", "20261204"),
]


def _scene(i: int, ref: str, sec: str, path: int = 77) -> str:
    return (
        f"NISAR_L2_PR_GUNW_{34 + i:03d}_{path:03d}_D_082_{35 + i:03d}_4000_SH_"
        f"{ref}T131919_{ref}T131954_{sec}T131920_{sec}T131954_P05036_N_F_J_001"
    )


def _write(path: Path, data: np.ndarray, tags: dict[str, str]) -> None:
    profile = {
        "driver": "GTiff",
        "height": ROWS,
        "width": COLS,
        "count": 1,
        "dtype": str(data.dtype),
        "crs": "EPSG:32643",
        "transform": from_origin(X0, Y0, 80.0, 80.0),
    }
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(data, 1)
        dst.update_tags(**tags)


def _make_pair(root: Path, i: int, ref: str, sec: str, los_cm: np.ndarray) -> None:
    scene = _scene(i, ref, sec)
    d = root / "bengaluru-metro-purple-line" / scene
    d.mkdir(parents=True)
    tags = {"granule_id": scene, "product_version": "1.0.20", "dharapulse_version": "test"}
    phase = (los_cm / (PHASE_SIGN * WAVELENGTH_CM / (4 * math.pi)) - 40.0).astype("f4")
    _write(d / f"{scene}__unwrappedPhase.tif", phase, tags)
    _write(d / f"{scene}__ionospherePhaseScreen.tif", np.full((ROWS, COLS), -40.0, "f4"), tags)
    _write(d / f"{scene}__coherenceMagnitude.tif", np.full((ROWS, COLS), 0.8, "f4"), tags)
    _write(d / f"{scene}__connectedComponents.tif", np.ones((ROWS, COLS), "u2"), tags)


@pytest.fixture
def scene_tree(tmp_path: Path) -> dict[str, Path]:
    rng = np.random.default_rng(3)
    data = tmp_path / "gunw"
    xs = X0 + 80.0 * (np.arange(COLS) + 0.5)
    for i, (ref, sec) in enumerate(PAIRS):
        los = rng.normal(0.0, 0.1, (ROWS, COLS))
        if i >= 1:  # two consecutive pairs sink inside one 500 m stretch of the line
            near = (np.abs(xs - 764_250.0) < 250.0)[None, :]
            rows = np.arange(ROWS)
            band = (np.abs(Y0 - 80.0 * (rows + 0.5) - LINE_Y) < 200.0)[:, None]
            los = los - 2.5 * (band & near)
        _make_pair(data, i, ref, sec, los)
    lon, lat = warp("EPSG:32643", "EPSG:4326", list(LINE_X), [LINE_Y, LINE_Y])
    geo = tmp_path / "line.geojson"
    geo.write_text(
        json.dumps(
            {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "geometry": {
                            "type": "LineString",
                            "coordinates": list(zip(lon, lat, strict=True)),
                        },
                        "properties": {},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    return {"data": data, "geo": geo, "out": tmp_path / "evidence.json"}


def _argv(t: dict[str, Path], *extra: str) -> list[str]:
    return [
        "analyze", "--corridor", "bengaluru-metro-purple-line", "--track", "77",
        "--data-dir", str(t["data"]), "--geometry", str(t["geo"]), "--out", str(t["out"]),
        *extra,
    ]  # fmt: skip


def test_injected_two_pair_sink_raises_one_alert_with_full_evidence(
    scene_tree: dict[str, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(_argv(scene_tree)) == 0
    doc: dict[str, Any] = json.loads(scene_tree["out"].read_text(encoding="utf-8"))
    (alert,) = doc["alerts"]
    assert alert["sign"] == -1
    assert alert["finding"] == "anomalous displacement detected, needs expert review"
    assert [p["reference"] for p in alert["pairs"]] == ["2026-11-10", "2026-11-22"]
    ev = alert["evidence"]
    assert len(ev["granule_ids"]) == 2 and ev["stream"] == "PR"
    assert ev["product_version"] == "1.0.20"
    assert len(ev["cog_paths"]) >= 2 and ev["cog_code_version"] == "test" and ev["code_version"]
    assert doc["thresholds"]["min_consecutive"] == 2
    out = capsys.readouterr().out
    assert "1 alert" in out and "needs expert review" in out


def test_analyze_needs_at_least_two_pairs(
    scene_tree: dict[str, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(_argv(scene_tree, "--track", "12")) == 5
    assert "no pairs" in capsys.readouterr().err


def test_output_carries_per_segment_steps_for_the_ribbon(scene_tree: dict[str, Path]) -> None:
    assert run(_argv(scene_tree)) == 0
    doc: dict[str, Any] = json.loads(scene_tree["out"].read_text(encoding="utf-8"))
    segs = doc["segments"]
    assert len(segs) == doc["n_segments"]
    assert segs[0]["along_track_m"] == [0.0, 500.0]
    assert all(len(s["step_cm"]) == 3 and len(s["n_valid"]) == 3 for s in segs)
    sunk = min(segs, key=lambda s: s["cumulative_cm"] if s["cumulative_cm"] is not None else 0)
    assert sunk["cumulative_cm"] == pytest.approx(-5.0, abs=0.6)  # two pairs of -2.5 cm
    assert sunk["segment"] == doc["alerts"][0]["segment"]
    assert doc["pair_dates"][0] == {"reference": "2026-10-29", "secondary": "2026-11-10"}


def _make_s1(root: Path, ref: str, sec: str, los_m: np.ndarray) -> None:
    d = root / "s1"
    d.mkdir(exist_ok=True)
    stem = f"S1AA_{ref}T003931_{sec}T003931_VVP012_INT80_G_weF_A628"
    tags: dict[str, str] = {}
    _write(d / f"{stem}_los_disp.tif", los_m.astype("f4"), tags)
    _write(d / f"{stem}_corr.tif", np.full((ROWS, COLS), 0.8, "f4"), tags)


def _s1_field(sink_m: float) -> np.ndarray:
    rng = np.random.default_rng(9)
    los = rng.normal(0.0, 0.001, (ROWS, COLS))
    xs = X0 + 80.0 * (np.arange(COLS) + 0.5)
    near = (np.abs(xs - 764_250.0) < 250.0)[None, :]
    band = (np.abs(Y0 - 80.0 * (np.arange(ROWS) + 0.5) - LINE_Y) < 200.0)[:, None]
    out: np.ndarray = los + sink_m * (band & near)
    return out


def test_alert_without_sentinel1_data_says_not_checked(scene_tree: dict[str, Path]) -> None:
    assert run(_argv(scene_tree)) == 0
    doc: dict[str, Any] = json.loads(scene_tree["out"].read_text(encoding="utf-8"))
    assert doc["alerts"][0]["sentinel1"] == {"status": "not_checked", "pairs": [], "steps_cm": []}


def test_sentinel1_pair_that_sinks_too_corroborates_the_alert(
    scene_tree: dict[str, Path], tmp_path: Path
) -> None:
    _make_s1(tmp_path, "20261112", "20261124", _s1_field(-0.025))
    assert run(_argv(scene_tree, "--s1-dir", str(tmp_path / "s1"))) == 0
    doc: dict[str, Any] = json.loads(scene_tree["out"].read_text(encoding="utf-8"))
    (alert,) = doc["alerts"]  # the NISAR gate still decides whether there is an alert
    s1 = alert["sentinel1"]
    assert s1["status"] == "corroborated"
    assert s1["pairs"] == [{"reference": "2026-11-12", "secondary": "2026-11-24"}]
    assert s1["steps_cm"][0] == pytest.approx(-2.5, abs=0.5)


def test_quiet_sentinel1_pair_is_reported_but_does_not_remove_the_alert(
    scene_tree: dict[str, Path], tmp_path: Path
) -> None:
    _make_s1(tmp_path, "20261112", "20261124", _s1_field(0.0))
    assert run(_argv(scene_tree, "--s1-dir", str(tmp_path / "s1"))) == 0
    doc: dict[str, Any] = json.loads(scene_tree["out"].read_text(encoding="utf-8"))
    assert len(doc["alerts"]) == 1
    assert doc["alerts"][0]["sentinel1"]["status"] == "not_seen"


def test_pairs_on_different_grids_are_refused(
    scene_tree: dict[str, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    # Two frames of one path sit on different grids; summing them pixel for pixel would lie.
    last = sorted((scene_tree["data"] / "bengaluru-metro-purple-line").iterdir())[-1]
    for tif in last.glob("*.tif"):
        with rasterio.open(tif, "r+") as ds:
            ds.transform = from_origin(X0 + 800.0, Y0, 80.0, 80.0)
    assert run(_argv(scene_tree)) == 5
    assert "different grids" in capsys.readouterr().err
