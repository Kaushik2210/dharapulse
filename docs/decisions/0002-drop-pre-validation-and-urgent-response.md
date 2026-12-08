# 0002: Drop pre-validation pairs and urgent-response duplicates

Date: 2026-12-08. Status: accepted.

## Context

A live search over Bengaluru from 2026-10-01 returned 14 GUNW granules.
Five of them were either pairs whose reference date was before the
validated archive start (2026-10-21) or `UR` (urgent response) copies of
pairs that also exist as `PR` (production).

## Decision

- Drop any pair whose reference acquisition is before 2026-10-21.
- When a pair exists in several streams, keep `PR` over `UR`.

## Consequences

Time series start a little later but never mix validation states or
double-count a pair. If ASF later reprocesses pairs, the newest production
copy should win; that needs `processingDate` comparison (not done yet).
