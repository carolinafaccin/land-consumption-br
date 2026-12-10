# ADR-0003: Report the ratio in classes and compute group values from sums

## Status

Accepted — 2026-12-10

## Context

When population falls, the ratio LCR/PGR is negative, and when PGR is near zero it explodes; averages of the ratio are then meaningless.

## Decision

Each unit goes into one of six classes: population fell and urban area grew; urban area grew more than 2× faster; 1–2× faster; slower than population; population grew and urban area did not; other (both fell, or no urban area at the start). Values for Brazil and size classes are computed from summed areas and populations, not averaged. Population is the whole municipality, from the censuses as published.

## Alternatives considered

- **Mean or median of the unit ratios**: dominated by the units with PGR near zero.
- **Urban population only**: not available in every census on the same definition; it is the next step, with the BrazilPop points.
- **Classes plus summed group values (chosen)**: robust to the extreme ratios and readable on a map.

## Consequences

- Positive: "population fell, urban area grew" is its own class, not a misleading negative ratio.
- Trade-offs: the 2022 census count is used without adjustment, although it came out below the intercensal estimates in many municipalities.
- Confidence: High.

## References

- `src/landuse/metrics.py` (`CLASSES`, `classify`, `aggregate`); README, "Caveats".
