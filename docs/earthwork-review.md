# Earthwork to the engineer's grades

Updated November 18, 2026. This estimate measures the dirt needed to bring each recovered lot from today's ground to the grades on the engineer's sheet 4. It is a planning estimate. The engineer has not reviewed it, and nothing has been checked in the field.

## Results

| Area | Cut m³ | Fill m³ | Fill minus cut m³ |
|---|---:|---:|---:|
| Phase 1, 27 lots | 2,203 | 11,990 | +9,786 |
| Phase 2, 151 lots | 85,175 | 15,656 | −69,519 |
| **Site, 178 lots** | **87,378** | **27,646** | **−59,732** |

The lots as a whole have about 59,700 m³ more cut than fill. Phase 1 needs mostly fill and Phase 2 mostly cut. Moving material from Phase 2 to Phase 1 could cover Phase 1's net fill, but haul routes and soil suitability have not been assessed.

Lots 33, 53, 54, 47, 48, 55, 56 and 34 move the most earth. Lot 33 alone moves about 6,640 m³.

## Method

1. **Existing ground.** USGS 1 m lidar, described below.
2. **Finished surface.** Each lot gets a plane through the elevations sheet 4 prints for that lot, held within the range printed for the lot.
3. **Cut and fill.** The two surfaces are compared across the whole lot on a 1 m grid. Each cell counts by the share of it inside the lot.
4. **Engineer's pad.** The pad elevation shown for a lot is the finished surface at the center of the concept home.

**Reading sheet 4.** Rear lot lines carry a value on each side, one for each lot. Front corners often print a stacked pair. In all 138 pairs inside a lot, the value farther from the street is 0.40 to 0.50 m higher. The higher value is treated as the lot grade and the lower value as the street edge. The engineer should confirm this reading.

**Assumptions.** Sheet 4 and the lidar share one vertical datum. Volumes are in-place, with no allowance for swell or compaction.

**Exclusions.** Streets, sidewalks, the retention pond, parks and other common areas, retaining walls, slopes between lots, topsoil stripping, foundations, utility trenches and rock excavation.

## How much the answer could move

These checks were run once and are not repeated in CI.

| Change to the estimate | Site cut m³ | Site fill m³ |
|---|---:|---:|
| **Estimate as reported** | **87,378** | **27,646** |
| Lidar raised 0.15 m to match the survey stations | 94,202 | 24,354 |
| Earlier 2018 lidar | 91,439 | 23,433 |
| Street-edge values also used | 89,596 | 27,523 |
| Each lot graded flat at its pad | 88,331 | 27,084 |

The vertical datum matters most. Raising the ground by 0.15 m adds about 10,000 m³ to the net cut. **Confirming the datum of sheet 4 is the most useful next check.** A random-sampling recalculation of lots 33, 53, 105 and 194 agreed with the saved volumes within 0.3%.

## Terrain

| Item | Value |
|---|---|
| Source | USGS 3DEP 1 m lidar DEM, project PR_PuertoRicoUSVI_D24 |
| Acquisition date in the USGS catalog | March 20, 2025 |
| Retrieved | November 18, 2026 |
| Grid | 621 × 567 cells at 1 m in EPSG:32161, resampled bilinearly by the USGS service |
| Vertical datum reported by USGS | NAVD 88. Puerto Rico surveys normally use PRVD02, so this label should be confirmed |
| Survey station check | Stations 100, 101 and 139 are 0.15, 0.21 and 0.09 m above the lidar |
| Stored as | `terrain/usgs-3dep-1m-site.png`, with details in `terrain/usgs-3dep-1m-site.json` |

## Existing ground against the engineer's pads

Sheet 4 is SI101, Plano de Nivelación, dated February 2014 and revised March 2, 2016 for Phase 1 levels. The change below is the engineer's pad minus the median existing ground under the concept home. The 0.5 m limit is a reporting filter.

| Ground under the home | Phase 1 | Phase 2 | Site |
|---|---:|---:|---:|
| Within 0.5 m of the engineer's pad | 6 | 34 | 40 |
| Must be lowered | 4 | 94 | 98 |
| Must be raised | 17 | 23 | 40 |
| Median change | +1.04 m | −1.25 m | −0.83 m |

The middle 90% of changes run from −3.52 to +2.16 m. Twenty-five lots change by more than 3 m: 3, 4, 33–35, 37, 47–55, 99, 112, 115–117, 144, 145 and 194–196. Lot 145 is the largest at −4.81 m.

**What could not be read or is less certain.**

- 528 printed elevations were read. Forty-four were spot-checked by eye against the sheet and all matched.
- Three labels were not used. One prints as 10.79 beside lots 46 and 47, where its neighbors suggest about 100.79, so the engineer should confirm it. Two others read by eye as 89.10 and 91.09, but touching linework prevented an automatic reading. Neither is beside a lot.
- Four lots have one usable printed elevation and 41 have two, so their finished surface is less certain. On 52 lots the printed elevations lie on one side of the home only.
- Retaining wall heights and street profiles on the sheet were not compared.

## Reproduce

```
python scripts/read_sheet4_grades.py --check
python scripts/calculate_earthwork.py --check
python scripts/compare_grading_sheet.py --check
python scripts/site_estimate.py --check
```

Without `--check`, each script rewrites its output. Rerun them in that order whenever lots or home placements change. The last one is the [Phase 2 site estimate](site-estimate.md), which prices cut and fill from these volumes. `tests/test_site_estimate.py` fails until it is rerun.

**When the engineer answers** the sheet 4 datum or the stacked-pair reading above, the volumes change. A 0.15 m datum shift alone moves the site's net cut by about 10,000 m³. Make the change first: the stacked-pair rule is in `scripts/design_grades.py`, and a datum offset applies where the terrain or the grades are loaded. Then run all four scripts without `--check`, in order, review each change, and rebuild the viewer with `python scripts/build.py`, which embeds the earthwork and comparison results. `scripts/fetch_site_terrain.py` downloads the terrain again and is the only step that needs a network connection. `scripts/validate_earthwork.py` rejects figures that do not belong to the current home placements.
