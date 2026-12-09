# Alert logic

> Status: steps 1 to 4 exist as pure functions (`process/pair.py`,
> `process/segments.py`), tested on synthetic arrays only. Step 5 and the gate
> are not implemented. Thresholds are placeholders until Phase 3 backtests
> against `known_events`. This page will hold the exact rule once
> `alerts/gate.py` exists.

## Wording

An alert says **"anomalous displacement detected, needs expert review"**.
It never says "ground failure", "unsafe" or anything that implies a
structural judgement. DharaPulse measures the ground surface at corridor
scale; it does not assess structures.

## Shape of the rule

For each corridor segment and each 12-day pair on one track:

1. Convert unwrapped phase to line-of-sight displacement.
2. Keep pixels with coherence above a floor and in the main connected component.
3. Reference to a stable area outside the corridor buffer.
4. Take a robust segment statistic: median and MAD of valid pixels within
   `buffer_m` of the centreline, per `segment_length_m` along the track.
5. Flag the pair if the statistic exceeds a threshold *and* its uncertainty band.

The **consistency gate**: a segment alerts only when at least *k* consecutive
pairs on the same track are flagged with the same sign. One noisy pair never
alerts on its own.

## Evidence (required)

Every alert stores: granule ids, processing stream and PGE version, the
thresholds used, the code version (git hash), and the COG paths. An alert
without all of these is a bug.

## Known weaknesses to be shown, not hidden

- Ionosphere: the GUNW phase screen is subtracted before the LOS conversion
  (`correct_ionosphere`). Residual ionosphere and troposphere remain.
- Short time series until the backlog fills in.
- 80 m pixels mix structures and ground.
