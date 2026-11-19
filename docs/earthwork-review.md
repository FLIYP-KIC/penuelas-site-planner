# Pads, earthwork and grading sheet review

Updated November 18, 2026. These are screening estimates for planning. They are not a grading design, and no result here has been checked in the field or by the engineer.

## Results

| Area | Cut m³ | Fill m³ | Fill minus cut m³ |
|---|---:|---:|---:|
| Phase 1, 27 lots | 3,573 | 2,562 | −1,011 |
| Phase 2, 151 lots | 13,426 | 10,009 | −3,416 |
| **Site, 178 lots** | **16,999** | **12,571** | **−4,428** |

Lots 33, 53, 113, 186, 199 and 54 move the most earth. Lot 33 alone moves about 1,554 m³. Figures from the old lot traces are no longer shown in the aligned view.

## Method

1. **Pad.** Each pad is the median ground elevation under the concept home's 8.14 × 17.04 m envelope.
2. **Cut and fill.** Each lot is graded flat to its pad. Every 1 m terrain cell counts by the share of it inside the lot.

The owner chose both the terrain source and the existing-ground pad on November 18, 2026.

**Assumptions.** Lots are graded flat and independently of their neighbors. Pads follow existing ground, not the design elevations on sheet 4. Volumes are in-place, with no allowance for swell or compaction.

**Exclusions.** Streets, sidewalks, the retention pond, parks and other common areas, retaining walls, slopes and transitions between lots, topsoil stripping, foundations, utility trenches and rock excavation.

## Terrain

| Item | Value |
|---|---|
| Source | USGS 3DEP 1 m lidar DEM, project PR_PuertoRicoUSVI_D24 |
| Acquisition date in the USGS catalog | March 20, 2025 |
| Retrieved | November 18, 2026 |
| Grid | 621 × 567 cells at 1 m in EPSG:32161, resampled bilinearly by the USGS service |
| Vertical datum reported by USGS | NAVD 88. Puerto Rico surveys normally use PRVD02, so this label should be confirmed |
| Stored as | `terrain/usgs-3dep-1m-site.png`, with details in `terrain/usgs-3dep-1m-site.json` |

**Checks.**

- At survey stations 100, 101 and 139 the lidar is 0.15, 0.21 and 0.09 m below the surveyed elevation.
- The earlier 2018 lidar for the same site changes site cut by +0.5% and fill by +5.3%. The median pad moves 0.11 m.
- Averaging the terrain to a 2 m grid changes site cut by −0.2% and fill by +0.4%.

The two sensitivity checks were run once and are not repeated in CI.

## Comparison with grading sheet 4

Sheet 4 is SI101, Plano de Nivelación, dated February 2014 and revised March 2, 2016 for Phase 1 levels. It prints elevations along lot lines and gives no pad elevation for each home. The sheet value for a lot is therefore a distance-weighted average of the elevations printed on or within 1 m of that lot, measured from the center of the concept home. The 0.5 m agreement limit is a reporting filter.

| Result | Phase 1 | Phase 2 | Site |
|---|---:|---:|---:|
| Pad within 0.5 m of the sheet | 7 | 32 | 39 |
| Pad higher than the sheet | 3 | 95 | 98 |
| Pad lower than the sheet | 17 | 24 | 41 |
| Median difference, pad minus sheet | −0.94 m | +1.32 m | +0.92 m |

The middle 90% of differences run from −2.10 to +3.58 m. A difference shows how far the engineer's design would move the ground from today's surface. It is not an error in either source.

**Largest differences.** 27 lots differ by more than 3 m: 3, 4, 33–37, 41, 47–55, 99, 112, 115–117, 144, 145 and 194–196. Lot 145 is the largest at +4.99 m.

**What could not be read or compared.**

- 528 printed elevations were read. Forty-four were spot-checked by eye against the sheet and all matched.
- Three labels were not used. One prints as 10.79 beside lots 46 and 47, where its neighbors suggest about 100.79, so the engineer should confirm it. Two others read by eye as 89.10 and 91.09, but touching linework prevented an automatic reading. Neither is beside a lot.
- On 51 lots the printed elevations lie on one side of the home only, so the sheet value is less certain.
- The vertical datum of sheet 4 is not stated in the data used here.
- Retaining wall heights and street profiles on the sheet were not compared.

## Reproduce

```
python scripts/calculate_earthwork.py --check
python scripts/read_sheet4_grades.py --check
python scripts/compare_grading_sheet.py --check
```

Without `--check`, each script rewrites its output. Rerun them in that order whenever lots or home placements change. `scripts/fetch_site_terrain.py` downloads the terrain again and is the only step that needs a network connection. `scripts/validate_earthwork.py` rejects figures that do not belong to the current home placements.
