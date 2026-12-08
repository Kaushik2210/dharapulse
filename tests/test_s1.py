from datetime import date, datetime

from dharapulse.ingest.s1 import S1Scene, match_pairs, scene_from_properties


def _scene(day: str, path: int = 63, direction: str = "ASCENDING", frame: int = 50) -> S1Scene:
    stamp = day.replace("-", "")
    return S1Scene(
        granule=f"S1A_IW_SLC__1SDV_{stamp}T005000_{stamp}T005027_000000_000000_ABCD",
        start=datetime.fromisoformat(f"{day}T00:50:00"),
        path=path,
        flight_direction=direction,
        frame=frame,
    )


NISAR = [(date(2026, 10, 29), date(2026, 11, 10)), (date(2026, 11, 10), date(2026, 11, 22))]


def test_scene_from_asf_properties() -> None:
    props = {
        "sceneName": "S1A_IW_SLC__1SDV_20261030T005000_20261030T005027_000000_000000_ABCD",
        "startTime": "2026-10-30T00:50:00Z",
        "pathNumber": 63,
        "flightDirection": "ASCENDING",
        "frameNumber": 50,
    }
    s = scene_from_properties(props)
    assert s.granule.startswith("S1A_IW_SLC")
    assert s.start == datetime(2026, 10, 30, 0, 50)
    assert s.path == 63 and s.flight_direction == "ASCENDING" and s.frame == 50


def test_nearest_scenes_within_tolerance_are_paired() -> None:
    scenes = [
        _scene("2026-10-24"),
        _scene("2026-10-30"),
        _scene("2026-11-11"),
        _scene("2026-11-23"),
    ]
    pairs = match_pairs(NISAR, scenes, max_offset_days=3)
    assert [(p.reference.start.date(), p.secondary.start.date()) for p in pairs] == [
        (date(2026, 10, 30), date(2026, 11, 11)),
        (date(2026, 11, 11), date(2026, 11, 23)),
    ]
    assert pairs[0].nisar_reference == date(2026, 10, 29)
    assert pairs[0].max_offset_days == 1


def test_pair_skipped_when_no_scene_close_enough() -> None:
    scenes = [_scene("2026-10-30"), _scene("2026-11-20")]
    assert match_pairs(NISAR[:1], scenes, max_offset_days=3) == []


def test_scenes_from_different_tracks_are_never_mixed() -> None:
    scenes = [_scene("2026-10-30", path=63), _scene("2026-11-11", path=165)]
    assert match_pairs(NISAR[:1], scenes, max_offset_days=3) == []


def test_each_track_gets_its_own_pair() -> None:
    scenes = [
        _scene("2026-10-30", path=63),
        _scene("2026-11-11", path=63),
        _scene("2026-10-28", path=165, direction="DESCENDING"),
        _scene("2026-11-09", path=165, direction="DESCENDING"),
    ]
    pairs = match_pairs(NISAR[:1], scenes, max_offset_days=3)
    assert sorted(p.path for p in pairs) == [63, 165]


def test_reference_and_secondary_must_differ_and_be_ordered() -> None:
    # One scene near both dates with a huge tolerance must not pair with itself.
    scenes = [_scene("2026-11-04")]
    assert match_pairs(NISAR[:1], scenes, max_offset_days=10) == []


def test_frames_of_one_pass_are_not_mixed() -> None:
    scenes = [_scene("2026-10-30", frame=50), _scene("2026-11-11", frame=55)]
    assert match_pairs(NISAR[:1], scenes, max_offset_days=3) == []


def test_duplicate_scenes_on_one_date_collapse_to_one() -> None:
    a = _scene("2026-10-30")
    b = S1Scene(a.granule.replace("ABCD", "EF01"), a.start, a.path, a.flight_direction, a.frame)
    pairs = match_pairs(NISAR[:1], [a, b, _scene("2026-11-11")], max_offset_days=3)
    assert len(pairs) == 1
    assert pairs[0].reference.granule == b.granule  # later product id wins


def test_two_nisar_pairs_mapping_to_one_s1_pair_keep_the_closest() -> None:
    nisar = [(date(2026, 10, 25), date(2026, 11, 6)), (date(2026, 10, 29), date(2026, 11, 10))]
    scenes = [_scene("2026-10-30"), _scene("2026-11-11")]
    pairs = match_pairs(nisar, scenes, max_offset_days=6)
    assert len(pairs) == 1
    assert pairs[0].nisar_reference == date(2026, 10, 29)
