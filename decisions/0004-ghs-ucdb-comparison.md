# ADR-0004: Compare with the GHS-UCDB by matching centres to municipalities

## Status

Accepted — 2026-12-10

## Context

The GHS Urban Centre Database R2024A publishes SDG 11.3.1 for Brazilian urban centres (2000–2010 and 2010–2020), from global built-up and population grids, on boundaries that do not follow municipalities.

## Decision

Each centre is matched to the municipalities holding at least 5% of its area or with at least 20% of their own area inside it, and the ratio of their comparable units is recomputed as a group. The UCDB linear land consumption rate is converted to the log form, `ln(1 + LCR·n) / n`, before the ratio (the published value is kept). The 2010–2022 period is compared with the 2010–2020 epoch.

## Alternatives considered

- **Comparing only the published ratios**: mixes a linear and a log rate.
- **Recomputing the UCDB indicator from the grids**: out of scope; the published database is the reference.
- **Matched municipalities and the log form (chosen)**: the two sources on the same formula.

## Consequences

- Positive: shows that the land side agrees moderately and that the population side depends on the census (ρ = 0.73 in 2000–2010, 0.38 in 2010–2022).
- Trade-offs: the epochs differ by two years in the last period, and GHS-POP 2020 does not include the 2022 census.
- Confidence: Medium.

## References

- `src/landuse/ucdb.py` (`MIN_SHARE_CENTRE`, `MIN_SHARE_MUN`); README, "How it works", item 5.
