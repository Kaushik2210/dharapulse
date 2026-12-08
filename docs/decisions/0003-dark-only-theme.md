# 0003: Dark-only theme for the 3D experience

Date: 2026-12-08. Status: accepted.

## Context

The visual direction is a near-black mission-control look with volt,
magenta, cyan and amber accents. Those accents pass WCAG AA on near-black
but most fail on white, and the shaders are tuned for a dark scene.

## Decision

Ship one dark theme. All colours are CSS variables in
`web/styles/tokens.css`, so a light theme is a token swap later, not a
rewrite. The accessible table view and the PDF sheet use their own
high-contrast light palette.

## Consequences

`prefers-color-scheme: light` is not honoured by the 3D views. Text
contrast is checked against the dark base only.
