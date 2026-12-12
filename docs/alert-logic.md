# Alert logic

> Status: steps 1 to 5 and the gate exist (`process/pair.py`,
> `process/segments.py`, `process/series.py`, `alerts/gate.py`), tested on
> synthetic arrays only. `dharapulse analyze` runs them on fetched pairs and
> writes the evidence. Thresholds are placeholders until Phase 3 backtests
> against `known_events`; it has not yet been run on real pairs.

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

As implemented in `alerts/gate.py`, per pair: the segment's median step minus
the scene-wide median of segment steps (so a uniform shift or tilt-free offset
is not an anomaly) is flagged when it exceeds both `max(abs_floor_cm, z * robust
sigma of that spread)` and `band_k` standard errors of the segment's own median
(`1.4826 * MAD / sqrt(n)`). Defaults: floor 1.0 cm, z 4, band_k 2. A pair with
too few valid pixels in a segment is NaN and breaks any run.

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

## Cross-check status (2026-12-09)

## Sentinel-1 agreement (2026-12-12)

An alert still comes from the NISAR gate alone. When `dharapulse analyze --s1-dir <folder of HyP3 products>` is given Sentinel-1 data, each alert also records what Sentinel-1 shows for the same segment in the same weeks:

1. Sentinel-1 steps are built the same way as NISAR's (coherence at least 0.3, referenced to ground outside the buffer, median per 500 m segment) and judged with the same gate thresholds.
2. A Sentinel-1 pair counts if at least half of it lies inside the alert's date window.
3. The status is `corroborated` (a counted pair is flagged with the same sign), `contradicted` (any counted pair is flagged with the opposite sign), `not_seen` (measured, not flagged), `no_coverage` (no counted pair or the segment is unmeasured) or `not_checked` (no Sentinel-1 data was given).

The rule never removes or downgrades an alert. It is evidence for the reviewer, shown on the evidence sheet. The first real comparison (Purple Line, one pair) found no agreement at the 1 cm scale, so a `not_seen` is expected for small signals and says little. I will not turn this into a gate until the two sensors have been compared over a real event.
