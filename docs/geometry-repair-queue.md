# Geometry repair queue — inherited baseline

Computed November 16, 2026. This is a screening queue for the existing model; it is not evidence of physical encroachment or a verified survey discrepancy.

**43 of 178 lots need review:** 28 have an absolute area difference above 20%; 21 lot pairs overlap by more than 1 m²; lot 47 extends 56.49 m² outside the modeled parcel. No invalid polygons were found. Categories overlap, so their counts cannot be added.

Areas are calculated after projecting inherited latitude/longitude coordinates into EPSG:32161 (NAD83 / Puerto Rico & Virgin Islands, metres). The 1 m² intersection/containment threshold is a reporting filter, not a legal or engineering tolerance. Decisions use unrounded measurements; displayed values are rounded. Printed plan areas are inherited extracted values and still need visual checking against the original sheet. A lot with matching area can still be in the wrong place.

Start with lot 47's parcel conflict, the large area differences, and neighboring overlap clusters; review the block and its street frontage together. Keep candidate corrections separate until registration and shared edges are justified. No geometry has been moved by this audit.

## Lots requiring review

Sorted by absolute area difference for initial triage. “Plan” means the inherited table value, not an independently verified transcription.

| Lot | Phase | Plan m² | Drawn m² | Difference | Overlaps lots | Outside parcel m² |
|---|---|---|---|---|---|---|
| 187 | 1 | 760.29 | 268.54 | -64.7% | — | 0.00 |
| 33 | 2 | 1374.88 | 526.29 | -61.7% | 32, 34 | 0.00 |
| 67 | 2 | 700.23 | 296.03 | -57.7% | 66, 68 | 0.00 |
| 68 | 2 | 769.05 | 327.71 | -57.4% | 67 | 0.00 |
| 47 | 2 | 720.18 | 346.17 | -51.9% | — | 56.49 |
| 182 | 1 | 393.71 | 205.38 | -47.8% | — | 0.00 |
| 186 | 1 | 622.29 | 335.45 | -46.1% | — | 0.00 |
| 32 | 2 | 617.17 | 333.13 | -46.0% | 31, 33, 34 | 0.00 |
| 183 | 1 | 434.10 | 235.80 | -45.7% | — | 0.00 |
| 185 | 1 | 549.66 | 298.90 | -45.6% | — | 0.00 |
| 184 | 1 | 438.54 | 241.87 | -44.8% | — | 0.00 |
| 64 | 2 | 309.37 | 443.31 | +43.3% | 65, 84, 85 | 0.00 |
| 34 | 2 | 516.06 | 295.02 | -42.8% | 32, 33 | 0.00 |
| 53 | 2 | 949.50 | 551.05 | -42.0% | 48, 54 | 0.00 |
| 15 | 2 | 475.68 | 285.72 | -39.9% | 16 | 0.00 |
| 75 | 2 | 610.37 | 372.50 | -39.0% | — | 0.00 |
| 192 | 1 | 511.45 | 319.39 | -37.6% | — | 0.00 |
| 55 | 2 | 551.77 | 377.98 | -31.5% | 56 | 0.00 |
| 76 | 2 | 532.00 | 365.57 | -31.3% | — | 0.00 |
| 57 | 2 | 424.70 | 294.66 | -30.6% | — | 0.00 |
| 56 | 2 | 520.06 | 381.32 | -26.7% | 55 | 0.00 |
| 199 | 1 | 563.14 | 412.58 | -26.7% | — | 0.00 |
| 81 | 2 | 300.00 | 378.76 | +26.3% | — | 0.00 |
| 54 | 2 | 716.80 | 534.59 | -25.4% | 53 | 0.00 |
| 84 | 2 | 300.00 | 375.61 | +25.2% | 64, 65 | 0.00 |
| 27 | 2 | 625.06 | 483.00 | -22.7% | 28 | 0.00 |
| 191 | 1 | 312.00 | 244.56 | -21.6% | 189 | 0.00 |
| 9 | 2 | 309.37 | 247.07 | -20.1% | — | 0.00 |
| 85 | 2 | 322.37 | 382.14 | +18.5% | 64 | 0.00 |
| 83 | 2 | 322.37 | 375.51 | +16.5% | 65, 66 | 0.00 |
| 48 | 2 | 609.24 | 529.33 | -13.1% | 53 | 0.00 |
| 73 | 2 | 379.23 | 341.65 | -9.9% | 79 | 0.00 |
| 28 | 2 | 526.16 | 560.57 | +6.5% | 27 | 0.00 |
| 79 | 2 | 309.37 | 324.11 | +4.8% | 73 | 0.00 |
| 189 | 1 | 376.55 | 360.79 | -4.2% | 191 | 0.00 |
| 113 | 2 | 616.53 | 629.07 | +2.0% | 112 | 0.00 |
| 112 | 2 | 312.00 | 313.29 | +0.4% | 113 | 0.00 |
| 200 | 1 | 321.37 | 322.71 | +0.4% | 201 | 0.00 |
| 66 | 2 | 313.06 | 312.01 | -0.3% | 67, 83 | 0.00 |
| 16 | 2 | 312.00 | 312.26 | +0.1% | 15 | 0.00 |
| 201 | 1 | 312.00 | 312.20 | +0.1% | 200 | 0.00 |
| 31 | 2 | 367.30 | 367.34 | +0.0% | 32 | 0.00 |
| 65 | 2 | 312.00 | 312.01 | +0.0% | 64, 83, 84 | 0.00 |

## Overlap pairs

| Lot pair | Shared area m² |
|---|---|
| 27 / 28 | 71.58 |
| 32 / 33 | 70.07 |
| 67 / 68 | 50.59 |
| 64 / 85 | 33.06 |
| 53 / 54 | 26.52 |
| 33 / 34 | 24.98 |
| 31 / 32 | 17.66 |
| 112 / 113 | 17.54 |
| 66 / 67 | 12.42 |
| 55 / 56 | 10.49 |
| 32 / 34 | 9.51 |
| 64 / 84 | 7.20 |
| 65 / 84 | 5.84 |
| 48 / 53 | 5.64 |
| 66 / 83 | 3.36 |
| 65 / 83 | 2.77 |
| 189 / 191 | 2.38 |
| 15 / 16 | 2.26 |
| 64 / 65 | 1.26 |
| 73 / 79 | 1.23 |
| 200 / 201 | 1.09 |

## Reproduce and trace

Run `python scripts/audit_geometry.py` after installing `requirements-audit.txt`. Generated JSON, CSV and GeoJSON are written under `reports/geometry/`. Source hashes for this snapshot:

- `lots-181-207.json`: `83a7a24d60fa1447ae10cc62a20ed4585bd654d41e1d1b3098383ecf43447fcd`
- `lots-1-151.json`: `2ec29a86e33f24dbc16f5bcecda801fbcfc0b5ed00dbbbbdee4b10fe44dd2ff3`
- `survey-boundary.json`: `7d4ed231bb9d9584ad4eee9bc67f3e12160f568b5572d2a1e823870fea97f76a`

See [the geometry evidence decision](decisions/0001-geometry-evidence.md) and [next work](roadmap.md).
