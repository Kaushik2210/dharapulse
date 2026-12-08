# 0005: Match Sentinel-1 to NISAR by date, per track, with a tolerance

Date: 2026-12-08. Status: accepted.

## Context

The Sentinel-1 (C-band) baseline exists to sit next to NISAR (L-band) and
show where they agree. A comparison only means something if both cover
roughly the same days. NISAR and Sentinel-1 never fly on the same day, and
over Bengaluru Sentinel-1 currently has a single descending track (S1D,
orbit 165) on a 12-day repeat, while NISAR has three tracks.

## Decision

- For each NISAR pair date, take the nearest Sentinel-1 acquisition on one
  track within a tolerance (default 3 days, `--tolerance` to change).
- Never build an interferogram across tracks or frames.
- Collapse duplicate acquisitions and duplicate pairs before submitting, and
  name jobs deterministically so reruns are free.
- Submission is opt-in (`--submit`); the default prints what would be sent.

## Consequences

- At 3 days, one of nine current NISAR pairs has a Sentinel-1 partner over
  the Purple Line; at 6 days, two. Most NISAR pairs will be shown without a
  same-window C-band twin, and the UI must say so rather than imply one.
- Wider tolerances buy coverage at the cost of comparing different windows.
  The offset in days is printed with every pair and must travel with the
  evidence.
- Geometry still differs (incidence and heading), so the comparison needs
  the look vectors requested in `INSAR_OPTIONS`; that projection step is not
  written yet.
