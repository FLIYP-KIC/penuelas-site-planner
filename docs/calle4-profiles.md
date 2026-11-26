# Calle 4 house-to-street pilot

This records the two-lot pilot as it stood at handoff. For current coverage, drawing checks and printing, see the [178-lot house-to-street review](street-profiles.md).

November 26, 2026 · Expansion step 1 from [Anita's six-step plan, PR 25](https://github.com/FLIYP-KIC/penuelas-site-planner/pull/25). This extends original roadmap step 2. PR 25 remains a proposed plan; this implementation does not merge it or the separate electrical/public builds.

## What to review

In the private viewer, choose **Overview → Inspect a lot → 53 or 54 → House to street**. The modal pairs a north-up map with a ground/design section and the source elevations. **Back to map** leaves the magenta section and A/B/C markers visible. Selecting another lot or closing the card clears it. Phase filters and vertical exaggeration apply to the map section; the chart always reports actual metres, without display exaggeration. Other lots explicitly say their profile is not reviewed.

**Printable lot sheet** adds spaces for the actual A/B/C readings, datum/benchmark, date and reviewer. **Print / Save PDF** prints that worksheet only, using A4 landscape. The existing whole-site Summary/PDF is separate.

| Pilot | A → B, on lot | A → C, whole approach | Model pad | Whole-lot cut | Whole-lot fill |
|---|---:|---:|---:|---:|---:|
| 53 | 6.07 m | 12.54 m | 101.69 m | 4,675 m³ | 0 m³ |
| 54 | 7.40 m | 14.00 m | 101.97 m | 3,385 m³ | 0 m³ |

A is the saved carport approach start, B its intersection with the property boundary, and C the nearest point on the recovered Calle 4 street trace. This is the same two-leg route used by the access screening. It is not a designed driveway alignment or curb cut. Whole-lot volumes are copied from `aligned_earthwork.json`, never calculated from the section. The 3.5 m front allowance and 3.0 m lane remain planning assumptions. Lot 53's 30° home orientation and two printed-length discrepancies remain review questions.

## Elevation evidence and the gap

- **Lidar ground:** USGS 3DEP 1 m DEM, project PR_PuertoRicoUSVI_D24, catalog acquisition March 20, 2025, retrieved November 18, 2026. Bilinear sampling at cell centres, section samples at most 0.5 m apart, with exact A/B/C endpoints. The denser section does not improve the DEM's source resolution.
- **Planned lot surface:** the existing sheet 4 plane, with the existing label-selection/clamping rules. It stops at B. Lot 53 has two usable labels on one side of the home; lot 54 has four surrounding it. Pad values are evaluated at the home centre, not A; neither establishes a carport slab elevation. The viewer's lifted home model is not an elevation source.
- **Street station reference:** sheet 5 SI103, February 2014, is registered through sheet 3 into EPSG:32161 (NAD83 / Puerto Rico & Virgin Is.). The manually picked station dots have about 1 PDF point / 0.35 m positional uncertainty. Sheet 7 SI302, February 2014, prints Calle 4 design axis levels of 101.39 m at 0+00, 101.18 m at 0+09.00, and 100.53 m at 0+38.13 (Calle 1). Its historical ground values are 105.25, 104.82 and 103.00 m. They are shown separately from 2025 lidar.
- **Missing curb:** both pilot connections are around the cul-de-sac, about 4.47 and 4.30 m from the nearest station-axis location, 0+00. A nearest-axis reference does not identify either curb grade. No street surface is extended to C and no driveway slope is calculated. The screen and print both read **Street elevation needed** and provide access to sheet 7.
- **Vertical reference:** USGS reports NAVD 88. The sheet 4 and sheet 7 datums are not identified. Compatibility with the drawings and PRVD02 remains unconfirmed. Sheet 4's title block is February 2014 with a March 2, 2016 Phase 1 levels revision. No vertical correction is applied.

The static map uses survey grid north; it differs from true north by about 0.09° here. Its 5 m scale is in survey coordinates. On-screen 3D section geometry follows the same saved path but is draped on the display terrain; use the chart/table for elevations.

## At the site meeting

Confirm the cul-de-sac grading and proposed curb tie-in at C, and record actual carport slab and property-line levels at A/B against an identified datum and benchmark. Confirm the sheet 4 stacked-pair reading, vertical reference and lot 53's orientation/printed dimensions. Record who answered, when, which sheet revision and which measurement supports the answer. A new document or measured level should update the source record before a slope is enabled.

## Reproduce and next work

`python scripts/lot_profiles.py` writes `src/data/lot_profiles.json`; `--check` rebuilds and compares it. Source hashes cover the original PDF, lot/home/earthwork records, terrain, registration, dimension notes and the geometry/sampling code. A changed drawing revision requires an explicit transcription review. `python scripts/build.py` embeds the reviewed data in the private offline viewer. CI checks the profile rebuild, Python sampling/geometry/evidence tests, JavaScript chart/print tests and existing project checks.

The six proposed expansion steps remain:

1. **Pilot handoff.** Review these two sheets, resolve measured levels and datum, and extend the review to the other streets. At pilot handoff, 2 of 178 homes had sections.
2. **Next:** sheet 30 electrical easements and utility evidence by lot, starting with these pilots and the lot 187/188 service examples. Anita's electrical work is in [PR 24](https://github.com/FLIYP-KIC/penuelas-site-planner/pull/24). Do not treat a proposed easement as recorded.
3. Phase 2 contractor quantity/bid sheet using Anita's designated pricing, keeping storm drainage, hauling and the shared water approach visible.
4. Private monthly permit/batch/funding scenarios against the reconciled workbooks; dated permit and TIPS evidence still needed.
5. Anita's detailed Kahlua GLB, checked for drawing dimensions, frontage, placement and performance.
6. Bilingual public tours and stable lot links, after private review. The separate public build remains in [PR 23](https://github.com/FLIYP-KIC/penuelas-site-planner/pull/23); no publishing is part of this pilot.

The full proposed scope and acceptance checks remain in PR 25. The original [work split](https://github.com/FLIYP-KIC/penuelas-site-planner/issues/10) still applies. Shared viewer edits here are limited to one helper include, the profile controller include, build-manifest entries and scoped dialog/print styles. Utility, financial and public-build files are untouched.

## Verification, November 26

The project suite passed 330 Python tests and 148 JavaScript tests. The 13 embedded viewer scripts compile; all 178 lot triangulations pass. Profile, home, aligned-plan texture, earthwork, grading-label and grade-comparison rebuild checks passed. Profile-specific tests also passed again after the final source-record update.

In-app browser checks at 1440, 1024, 768 and 375 px found no dialog-wide overflow or application console warnings/errors. Both pilot selections, matching section labels, unsupported-lot coverage, printable field-reading space and sheet 7 access were exercised. The chart scrolls within its own region where needed. The system Print / Save PDF action was invoked, but its native dialog could not be inspected because computer control of the Codex app is blocked; final PDF pagination remains unverified. The print worksheet is available without a popup, and the native print check was closed before returning to the viewer.
