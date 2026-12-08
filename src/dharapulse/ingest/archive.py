"""Known constraints of the public NISAR archive.

These dates come from the mission's public release notes and are recorded,
with links, in docs/data-sources.md. They are constants on purpose: if they
change, the change should be a reviewed commit, not a silent config edit.
"""

from __future__ import annotations

from datetime import date

#: First acquisition date in the validated (science-quality) NISAR archive.
VALIDATED_ARCHIVE_START = date(2026, 10, 21)

#: Permanent acquisition gap. No pairs will ever span cleanly across it.
PERMANENT_GAP = (date(2026, 7, 27), date(2026, 8, 10))

#: GUNW is only produced for nearest-neighbour pairs on the 12-day repeat.
NOMINAL_PAIR_DAYS = 12


def clamp_to_validated(start: date) -> tuple[date, bool]:
    """Return ``start`` moved forward to the validated archive start if needed.

    The second value is True when the date was moved, so callers can warn.
    """
    if start < VALIDATED_ARCHIVE_START:
        return VALIDATED_ARCHIVE_START, True
    return start, False


def overlaps_permanent_gap(first: date, last: date) -> bool:
    """True when the closed interval [first, last] touches the permanent gap."""
    gap_start, gap_end = PERMANENT_GAP
    return first <= gap_end and last >= gap_start
