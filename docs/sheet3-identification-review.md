# Initial PR 4 continuation: identify the candidate lots

This records the first identification milestone. The subsequent [registration review](sheet3-registration-review.md) supersedes its 39 unresolved lots and pending-registration status: all 178 now have separate registered preview candidates. The initial identification command still reproduces the counts below.

Reviewed November 16, 2026, from merged baseline `633862a` (PRs 2–4). The source is page 3, sheet SI101, of `inputs/PLANO_-_URBANIZACION_PH-1-2_0_wch2.pdf`. The drawing is dated March 2014 and shows a nominal scale of 1:1000.

## Review of the Claude changes

- The build, 48 existing Python tests, 34 Node interaction/outline tests, viewer script compilation and geometry/source-consistency checks passed before this continuation.
- A limited browser smoke check at `http://127.0.0.1:8765/` confirmed the page renders, selecting lot 187 opens its inspector, Money hides the overview tools, and the inspector opens sheet 3. No console warnings or errors were captured. This was not an exhaustive device or interaction review; the lot inspector can still cover part of the bottom Money bar at the tested narrow viewport.
- PR 4's extraction result reproduces: 188 lot-sized faces, with 145 area-only matches to the deal table. That last figure is an upper bound and does not identify individual lots.
- Once the printed labels are attached, 14 faces contain no lot label and two contain two labels each (156/157 and 166/167). These must not be promoted as individual lot boundaries. Some unlabelled candidates are visibly street/other-area faces, so the area filter alone is insufficient.
- The legacy `.geojson` export contains PDF coordinates, not longitude/latitude. The follow-up adds a warning and source information inside that file, and provides a self-contained SVG plus explicitly named `.sheet.json` for review without a geographic-coordinate assumption.

No viewer polygons, homes, routes, financial assumptions or original source documents were changed in that initial identification milestone.

## How the new identification works

The numbers are filled vector outlines inside 215 stroked circles. Ten digit templates were visually read from the labels for lots 1–10. They are recorded in `scripts/data/sheet3-digit-templates.json`, with their path sequence numbers, bounding boxes and the source PDF hash. PDF drawing order is **not** lot-number order: in the first block of two-row lots, the paths for 9 through 5 appear in reverse order. The implementation uses the visually read glyphs rather than assuming sequence order.

Each glyph's outline is centered and normalized by its height, retaining its aspect ratio and internal contours. A digit is accepted only if its normalized outline distance is no more than 0.07 and it is at least 0.06 better than the next-best digit. These are recognition filters, not positional accuracy measures. The current maximum distance is about 0.0455; no label is filled in from lot areas or from a missing-number sequence.

A face is assigned only when exactly one readable, unique lot label lies in exactly one candidate face. Unreadable labels, duplicate numbers, shared-edge ambiguity, multi-label faces and missing faces remain unresolved. Area comparison happens **after** identification, using the matched lot's own inherited table area. The source hash check stops processing a different PDF until the digit samples are reviewed.

## Reproducible result

| Result | Count |
|---|---:|
| Circled labels decoded | 215 |
| Unique lot numbers | 215 (1–215, none missing) |
| Candidate faces from PR 4 | 188 |
| Project lots with one identified candidate | 139 of 178 |
| Phase 1 / Phase 2 candidates | 18 / 121 |
| Project candidates within 1% of their own table area | 136 |
| Project candidates requiring area review | 3 |
| Project lots without a closed candidate | 39 |
| Faces without a label | 14 |
| Faces containing multiple labels | 2 |
| Identified single-lot faces outside this deal | 33 |

The 136 identified area agreements replace neither the original geometry audit nor the earlier 145 area-only upper bound: they answer different questions. Area agreement does not independently verify a shape or its ground placement.

| Lot needing area review | Candidate m² | Inherited table m² | Difference |
|---|---:|---:|---:|
| 182 | 380.90 | 393.71 | −3.25% |
| 183 | 415.86 | 434.10 | −4.20% |
| 197 | 361.17 | 351.87 | +2.64% |

The 39 unresolved project lots are: 4, 5, 14, 15, 28–34, 47, 48, 50, 53–58, 64, 68–74, 124, 130, 186–188, 192–194 and 198–200.

## Review the output

Run `python scripts/identify_sheet_lots.py` with the audit dependencies installed. Under `reports/sheet3-identified/`:

- `lot-identification.svg`: self-contained, zoomable original drawing with candidate outlines and decoded labels. Green means area within 1%; orange means area review; red means unresolved; gray means outside the deal. Hover a face for its status and nominal area.
- `lot-identification.csv`: all 215 label outcomes, with candidate ID, area comparison and source path reference.
- `identified-lots.sheet.json`: full candidate geometry, recognition scores, source hashes, script hashes, association status and explicit local coordinate metadata.
- `sheet3-source.png`: unaltered rendering of the source page for comparison.

The overlay was rendered and visually checked at full-sheet scale and in a Phase 1 detail. Spot checks include the first two lot rows, the southeast label 215, the Phase 1 area-review lots, and the multi-label faces. All source coordinates remain unrotated PDF points with y downward. The nominal 1:1000 scale provides candidate areas; it has not been independently calibrated with ground controls.

## Next implementation

1. Identify correspondences between the sheet and the surveyed parcel corners, then test a documented registration with independent check points and report residuals and scale. Do not use the inherited lot positions to certify the corrected positions.
2. Diagnose the 39 open lots and the three area-review candidates against printed dimensions, including frontage curves. Keep uncertain alternatives separately.
3. Validate shared edges, overlaps, parcel containment, frontage and dimensions before promoting any candidate to the viewer. Rebuild the home placement and earthwork calculation after corrected geometry is accepted.

At that milestone the 3D viewer still showed inherited geometry. The subsequent continuation adds a separate registered preview; neither milestone establishes field accuracy or current permit approval.
