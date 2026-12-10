# ADR-0001: Take the urbanized area from the MapBiomas municipal statistics

## Status

Accepted — 2026-12-10

## Context

SDG 11.3.1 needs the urbanized area of every municipality in each census year (1991, 2000, 2010, 2022), on a consistent definition over time.

## Decision

The urbanized area is MapBiomas Collection 11 class 24 (*Área Urbanizada*), summed over biomes from the published land-cover statistics by biome × state × municipality, read in the census years.

## Alternatives considered

- **GHS-BUILT-S or WSF Evolution**: global built-up grids with different definitions and resolutions; useful as a second source, not as the main one.
- **Classifying the MapBiomas maps in Earth Engine**: the same class, at a higher cost, for no gain at municipal level.
- **MapBiomas statistics (chosen)**: annual since 1985 on the current municipal division, one table for the whole country.

## Consequences

- Positive: every census year covered with one source; the run needs no Earth Engine.
- Trade-offs: class 24 includes roads and urban green not separated from built-up land, and is not the IBGE urban perimeter; at 30 m, units with under 1 km² of urbanized area are noisy (`small_urban_area`).
- Confidence: Medium-High.

## References

- `src/landuse/urban.py`, `src/landuse/config.py` (`URBAN_CLASS`); README, "How it works", item 1, and "Caveats".
