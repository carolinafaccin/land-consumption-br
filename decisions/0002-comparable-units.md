# ADR-0002: Merge new municipalities with their parents through the tract comparability tables

## Status

Accepted — 2026-12-10

## Context

MapBiomas uses today's 5,571 municipalities, but each census counts only those that existed in its year (4,491 in 1991). A municipality installed during a period has no population at the start.

## Decision

For each period, a municipality installed in it is merged with the municipality or municipalities it was split from. Parents come from the IBGE census-tract comparability tables (each 2022 tract linked to the earlier tracts it came from); a parent that gave less than 20% of the new municipality's tract links is not merged.

## Alternatives considered

- **Leave new municipalities out**: drops population and area from the parents' growth.
- **Merge with every parent with any link**: small contributions chain whole regions together.
- **Tract links with a 20% threshold (chosen)**: 4,344 units in 1991–2000, 5,488 in 2000–2010 and 5,561 in 2010–2022.

## Consequences

- Positive: every period covers the whole country with stable units.
- Trade-offs: the threshold is a judgment call; units change between periods.
- Confidence: Medium-High.

## References

- `src/landuse/amc.py` (`MIN_SHARE`); README, "How it works", item 3.
