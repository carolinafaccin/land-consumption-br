# LAND-CONSUMPTION-BR

**Is urban land growing faster than population?** SDG indicator 11.3.1, the ratio of land consumption rate to population growth rate, for every Brazilian municipality in 1991–2000, 2000–2010 and 2010–2022, from the MapBiomas urbanized area and the IBGE censuses.

The indicator follows the UN-Habitat method:

```
LCR    = ln(Urb_t2 / Urb_t1) / y      land consumption rate
PGR    = ln(Pop_t2 / Pop_t1) / y      population growth rate
LCRPGR = LCR / PGR
```

A ratio above 1 means the urbanized area grew faster than the population (each new resident came with more urban land than the existing ones had); below 1, the city got denser.

## Key results

- **Brazil as a whole: 2.8 in 2010–2022**, up from 1.5 in 2000–2010 and 1.8 in 1991–2000. The urbanized area grew 19% (35,512 to 42,385 km²) while the population grew 6.5% (190.8 to 203.1 million).
- **Urban land per person rose from 158 m² in 1991 to 209 m² in 2022**, in every size group. Municipalities under 5,000 people more than doubled theirs (121 to 264 m²); cities above 500,000 stayed between 131 and 140 m².
- **In 2010–2022, 92% of the municipalities (comparable units) consumed land faster than they gained people**, and 43% (2,392) lost population while their urbanized area still grew. Only 458 municipalities, home to 21% of the population, grew denser.
- **The smaller the municipality, the higher the ratio.** In 2000–2010 it fell steadily with size, from 15 in municipalities under 5,000 people to 0.9 in cities above 500,000. In 2010–2022 the population of the smallest group fell as a whole, and the groups between 5,000 and 20,000 people had ratios above 10.
- **The largest cities split in 2010–2022.** São Paulo (1.6), Brasília (0.9), Manaus (0.4) and Goiânia (0.9) still grew in people; Rio de Janeiro, Salvador, Fortaleza, Belo Horizonte, Recife, Porto Alegre and Belém lost population while their urbanized area kept growing.

- **Against the GHS Urban Centre Database, the land side agrees only moderately and the population side depends on the census.** For the 366 Brazilian urban centres in the GHS-UCDB R2024A, the ratio of the municipalities each centre covers correlates with the centre's own ratio at Spearman ρ = 0.73 in 2000–2010, when both use the same censuses (population growth ρ = 0.99, land consumption ρ = 0.53). In 2010–2022 the correlation drops to 0.38: the census shows population falling in 12% of the centres, GHS-POP (projected to 2020, without the 2022 census) in 2%. Rio de Janeiro, Recife, Salvador and Porto Alegre lost people in the census, but grow in the UCDB.

## Figures

![Map of Brazil by municipality showing the SDG 11.3.1 ratio class in 2010–2022, with most municipalities in orange and dark brown (urban land grew faster than population, or population fell) and green areas mostly in the Amazon](docs/img/map_ratio.png)

![Stacked bars of the share of municipalities in each ratio class by population size, 2000–2010 and 2010–2022, with the share where population fell growing among small municipalities](docs/img/by_size.png)

![Dot chart of urbanized area per person in 1991, 2000, 2010 and 2022 by municipality size, rising in every group, most in the smallest ones](docs/img/urban_per_person.png)

![Two scatter plots comparing the SDG 11.3.1 ratio of each GHS-UCDB urban centre with that of the municipalities it covers: close to the diagonal in 2000–2010, widely scattered in 2010–2022, with many centres below zero in the census data](docs/img/ucdb_comparison.png)

## How it works

```mermaid
flowchart LR
    A["MapBiomas Collection 11<br/>land-cover statistics<br/>by municipality, 1985-2025"] --> D
    B["IBGE censuses<br/>1991, 2000, 2010, 2022<br/>SIDRA API"] --> D
    C["IBGE census tract<br/>comparability tables"] --> U["comparable units<br/>per period"] --> D
    D["pipeline.py"] --> T["tables (CSV)"]
    D --> F["figures (PNG)"]
    G["GHS-UCDB R2024A<br/>urban centres"] --> D
```

1. **Urbanized area.** MapBiomas publishes the area of every land-cover class for each biome × state × municipality, 1985–2025, on the current municipal division. The urbanized area is class 24 (*Área Urbanizada*), summed over biomes, in the census years.
2. **Population.** Resident population of all municipalities in the 1991, 2000, 2010 (table 200) and 2022 (table 4714) censuses, downloaded from the IBGE SIDRA API.
3. **Comparable units.** The MapBiomas areas use today's 5,571 municipalities, but each census counts only the municipalities that existed in its year (4,491 in 1991, 5,507 in 2000, 5,565 in 2010, 5,570 in 2022). A municipality installed during a period is merged, for that period, with the municipality or municipalities it was split from. The parents come from the IBGE census-tract comparability tables: each 2022 tract is linked to the tracts of the earlier census it came from. Parents that gave less than 20% of the new municipality's tract links are not merged, so that small contributions do not chain whole regions together. This gives 4,344 units in 1991–2000, 5,488 in 2000–2010 and 5,561 in 2010–2022.
4. **Indicator.** LCR, PGR and their ratio per unit, with the period lengths between census reference dates (9.0, 10.0 and 12.0 years; they cancel out in the ratio). Group values (Brazil, size classes) are computed from summed areas and populations, not averaged.
5. **Comparison with the GHS-UCDB.** The UCDB gives LCR, PGR and their ratio for each urban centre within its 2025 boundary, from the GHSL built-up surface and population grids, for 2000–2010 and 2010–2020. Each centre is matched to the municipalities it covers (those holding at least 5% of the centre's area, or with at least 20% of their own area inside it), and the ratio of their comparable units is recomputed as a group. The UCDB land consumption rate is linear, `(BU_t2 − BU_t1) / BU_t1 / n`, so it is converted to the log form, `ln(1 + LCR·n) / n`, before the ratio; the published value is kept in the table. The 2010–2022 period is compared with the UCDB 2010–2020 epoch.

The choices behind the method, with the alternatives considered, are in [`decisions/`](decisions/).

## Caveats

- **Declining population.** When the population falls, PGR is negative and the ratio is negative, which does not mean "efficient". These units are a class of their own ("population fell, urban area grew") and are left out of ratio averages. When PGR is close to zero the ratio explodes (values in the hundreds); the classes and the group values are more robust than the individual ratio.
- **Small urbanized areas.** MapBiomas maps at 30 m. In 1,573 units in 2010–2022 the urbanized area at the start was under 1 km² (about 1,100 pixels), where a few pixels change the rate. The flag `small_urban_area` marks them.
- **What MapBiomas calls urban.** Class 24 is mapped from Landsat imagery and includes built-up areas, roads and urban green that is not separated from them; it is not the IBGE urban perimeter or the census "situação urbana". Annual maps carry some classification noise, which weighs more where the urbanized area is small.
- **Population of the whole municipality.** The indicator divides the growth of the urbanized area by the growth of the total population, as UN-Habitat does when no urban population is available. Population living in the urban area itself (from the census tracts or population grids) is the next step.
- **2022 census.** The 2022 count came out below the IBGE intercensal estimates in many municipalities. The indicator uses the census counts as published, without adjustment.
- **Left out.** Fernando de Noronha (PE) is not in the MapBiomas statistics; the two lagoon areas of Rio Grande do Sul have no population. Boa Esperança do Norte (MT), installed after the 2022 census, is merged with Sorriso and Nova Ubiratã, from which it was split, in every period.

## Run it

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp config/config.local.json.example config/config.local.json   # set sources_dir and outputs_dir
python pipeline.py                         # tables + figures + README images
python pipeline.py --only figures docs     # redraw figures only
pytest                                     # unit tests
```

`config/config.local.json` (gitignored) sets two folders:

| Key | Purpose |
|---|---|
| `sources_dir` | Shared raw-data catalog. Reads `mapbiomas/estatisticas_cobertura/colecao_11/t0/` (the MapBiomas statistics zip), `ibge/tabelas_comparabilidade/t1/comparabilidade_2022.parquet`, `ibge/malha_municipal/2024/t1/municipios.gpkg` and `jrc/ghs_ucdb/R2024A/t0/`; saves the SIDRA download under `ibge/censo/populacao_municipal_sidra/t0/` |
| `outputs_dir` | Outputs go to `outputs_dir/land-consumption-br/{tables,figures}` |

## Outputs (`outputs_dir/land-consumption-br`)

| File | Content |
|---|---|
| `tables/sdg_11_3_1_municipalities.csv` | One row per municipality: urbanized area and population in 1991, 2000, 2010 and 2022, and for each period the comparable unit, the ratio and its class |
| `tables/sdg_11_3_1_units.csv` | One row per comparable unit and period: member municipalities, areas, populations, LCR, PGR, ratio, urbanized m² per person, class, size class, `small_urban_area` |
| `tables/sdg_11_3_1_brazil.csv`, `sdg_11_3_1_by_size.csv` | The indicator for Brazil and for each population size class |
| `tables/sdg_11_3_1_classes.csv` | Units and population in each class, by period |
| `tables/urban_m2_per_person_by_size.csv` | Urbanized area per person at each census, by size class |
| `tables/urban_area_mapbiomas.csv` | Urbanized and mapped area by municipality, every year 1985–2025 |
| `tables/population_census.csv` | Census population by municipality |
| `tables/ucdb_comparison.csv`, `ucdb_comparison_summary.csv` | GHS-UCDB urban centres in Brazil, their ratio and the ratio of the municipalities they cover; correlations by period |
| `figures/*.png` | All figures (the README ones are copied to `docs/img/`), plus the 2000–2010 map |

## Repository layout

```
pipeline.py            orchestrator (tables, figures, docs)
src/landuse/
  config.py            paths from config/config.local.json, census years
  urban.py             MapBiomas urbanized area
  population.py        IBGE SIDRA download
  amc.py               comparable units (municipalities created in each period)
  metrics.py           SDG 11.3.1 rates, ratio, classes, aggregation
  ucdb.py              comparison with the GHS Urban Centre Database
  figures.py           figures
  style.py             figure style: source line and repository name
  brand.py             visual identity (colors, palettes, Source Code Pro, layout); vendored, do not edit here
tests/                 synthetic unit tests
```

## Data and credits

- [MapBiomas](https://mapbiomas.org/): Projeto MapBiomas – Collection 11 of the Annual Series of Land Use and Land Cover Maps of Brazil, land-cover statistics by biome, state and municipality (August 2026).
- [IBGE](https://www.ibge.gov.br/): Demographic Censuses 1991, 2000, 2010 and 2022 ([SIDRA](https://sidra.ibge.gov.br/) tables 200 and 4714); census tract comparability tables (provided by IBGE on request); 2024 municipal boundaries.
- [GHSL](https://human-settlement.emergency.copernicus.eu/): GHS Urban Centre Database R2024A, European Commission, Joint Research Centre.
- Method: UN-Habitat, SDG indicator 11.3.1 metadata.

Figures use the Source Code Pro typeface (SIL Open Font License).

## License

GNU General Public License v3.0, see [LICENSE](LICENSE).
