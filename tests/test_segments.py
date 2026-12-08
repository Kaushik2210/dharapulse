import numpy as np
import pytest
from rasterio.transform import from_origin

from dharapulse.process.segments import segment_labels, segment_stats

# 80 m grid, 20 rows x 40 cols, origin at (0, 1600) in a metric CRS.
TRANSFORM = from_origin(0.0, 1600.0, 80.0, 80.0)
SHAPE = (20, 40)
# A straight east-west line through the middle row of pixel centres (y = 840).
LINE = np.array([[0.0, 840.0], [3200.0, 840.0]])


def test_pixels_outside_buffer_are_zero() -> None:
    labels = segment_labels(LINE, TRANSFORM, SHAPE, segment_length_m=800, buffer_m=100)
    assert labels[0, 0] == 0
    assert labels[19, 39] == 0


def test_buffer_width_in_pixels() -> None:
    labels = segment_labels(LINE, TRANSFORM, SHAPE, segment_length_m=800, buffer_m=100)
    # Rows whose centres are within 100 m of y=840: y=840 (row 9) and y=760/920 (rows 8, 10).
    col = labels[:, 5]
    assert set(np.flatnonzero(col)) == {8, 9, 10}


def test_segments_number_along_the_line() -> None:
    labels = segment_labels(LINE, TRANSFORM, SHAPE, segment_length_m=800, buffer_m=50)
    row = labels[9]
    # Pixel centres at x = 40, 120, ... ; segment k covers [800(k-1), 800k).
    assert row[0] == 1
    assert row[9] == 1  # x = 760
    assert row[10] == 2  # x = 840
    assert row[39] == 4  # x = 3160
    assert row.max() == 4


def test_bent_line_keeps_counting_along_track() -> None:
    bent = np.array([[0.0, 840.0], [1600.0, 840.0], [1600.0, 40.0]])
    labels = segment_labels(bent, TRANSFORM, SHAPE, segment_length_m=800, buffer_m=50)
    # Along-track distance at (x=1560, y=840) is 1560 -> segment 2;
    # at (x=1600, y=120) it is 1600 + 720 = 2320 -> segment 3.
    assert labels[9, 19] == 2
    assert labels[18, 20] == 3 or labels[18, 19] == 3


def test_line_needs_two_points() -> None:
    with pytest.raises(ValueError):
        segment_labels(np.array([[0.0, 0.0]]), TRANSFORM, SHAPE, 800, 50)


def test_segment_stats_median_and_mad() -> None:
    labels = np.array([[1, 1, 1, 2], [1, 2, 2, 0]], dtype=np.int32)
    los = np.array([[1.0, 2.0, 3.0, -5.0], [100.0, -6.0, -7.0, 50.0]])
    valid = np.array([[True, True, True, True], [False, True, True, True]])
    stats = {s.segment: s for s in segment_stats(los, valid, labels)}
    assert set(stats) == {1, 2}
    assert stats[1].n_valid == 3
    assert stats[1].median_cm == pytest.approx(2.0)
    assert stats[1].mad_cm == pytest.approx(1.0)
    assert stats[2].median_cm == pytest.approx(-6.0)
    assert stats[2].n_pixels == 3


def test_segment_with_no_valid_pixels_reports_nan() -> None:
    labels = np.array([[1, 1]], dtype=np.int32)
    stats = segment_stats(np.array([[1.0, 2.0]]), np.array([[False, False]]), labels)
    assert stats[0].n_valid == 0
    assert np.isnan(stats[0].median_cm)
