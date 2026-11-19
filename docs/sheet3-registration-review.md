# Sheet 3 recovery and survey-aligned preview

## Step 1 result, November 18, 2026

This section supersedes the open findings later in this document.

| Acceptance check | Result |
|---|---|
| Lot count | 178 of 178 recovered and identified from their printed numbers |
| Valid shapes | 178 valid, no overlaps above 0.05 m² |
| Areas | 178 within 1% of their printed area, largest difference 0.68% |
| Phase totals | Phase 1: 11,338.21 m² against 11,337.10 m². Phase 2: 56,103.72 m² against 56,095.36 m² |
| Parcel containment | Lots 187, 188 and 193 extend at most 6.6 cm past the parcel line. That is under the 7.8 cm largest survey check residual, which is used here as a reporting limit, not a survey tolerance. They are not clipped |
| Printed dimensions | 640 labels read. 609 of 623 labelled straight edges agree within 15 cm |
| Shared edges | Neighboring lots share their boundaries with a median gap of 0 cm |
| Streets | All 13 clear every lot by at least 3 m. The 9 streets with seven or more drawn dashes have a median offset of 7 cm or less. Calles 4, 6, 9 and 12 have only three to five dashes, so that check says little about them |

**What changed in the geometry.** Three drawing features were being read as lot lines:

- A thin line, path 2062, about 0.55 m inside the heavy west boundary of lots 182 and 183.
- Hatch fills drawn over lot lines, path 9880 onward.
- Tick marks, arrowheads and leader lines at lot corners. `scripts/clean_lot_outlines.py` removes these while keeping true arcs. It repaired corners on 28 lots and changed no lot by more than 2.03 m². The seven corners rebuilt across tick marks were each compared with the sheet.

No lot was scaled to match an area or clipped to the parcel. Each lot records its number of corner repairs and the area they changed.

**Owner decisions applied.** Lot 197 uses its printed dimensions: 27.00 m by 13.50 m with a 3.50 m corner radius, or 361.87 m². The area table prints 351.87 m² and that value stays on record. The table's Phase 1 total includes it, so the engineer should confirm which figure is intended. The 3.5 m front setback is the planning assumption. No field check is available, so all positions remain document-based.

**Printed lengths.** `scripts/read_sheet_dimensions.py` reads the dimension labels from the sheet's vector shapes and compares them with each lot edge. Each of the 19 edges that differ is explained in `scripts/data/sheet3-lot-review.json`, and a test fails if a new one appears without a note. Most are lengths printed in pieces or marks that interrupt a measurement. Four more straight edges sit beside a label that belongs to a neighboring edge. Many lots share the same lengths, so a label can match an edge by coincidence. This comparison supports the geometry but does not prove each label belongs to its edge. Curve lengths are approximate.

**For the engineer to confirm.** On lots 33, 53 and 189 the printed length and the drawn line differ. The drawn line is kept because each lot's area agrees with the plan table. On lot 197 the area table and the printed dimensions differ.

| Lot | Item | Printed | Measured |
|---|---|---:|---:|
| 197 | Area table against printed dimensions | 351.87 m² | 361.87 m² from dimensions |
| 33 | Parcel-line edge | 30.09 m | 34.11 m |
| 53 | South edge | 47.17 m | 45.21 m |
| 53 | Cul-de-sac curve | 17.54 m | 15.46 m |
| 189 | Rear edge | 11.54 m | 11.01 m |

**Streets.** `scripts/street_midlines.py` places each centerline midway between the lot frontages, using the printed 11.00 m right-of-way, or 13.00 m on Avenida Valdivieso, Calle 1 and Calle 8. Calle 2 keeps its printed stations. Sewer traces are unchanged and remain approximate.


November 17, 2026. Continuation of PR 5 on `feat/sheet3-lot-identification`, following merged PRs 2–4. The product remains a private 3D planning and evidence viewer for 178 proposed homes: 27 Phase 1 lots (181–207) and 151 Phase 2 lots (1–151).

## What changed

The default page now displays 178 recovered candidate shapes in their documented survey position. Selecting a lot reports its plan-table area, recovered area, review flags and source sheet. The previous shapes remain available by turning off **Survey-aligned preview**. Candidate geometry lives in `src/data/registered_candidates.json`; inherited polygons and original documents are preserved.

The previous 39 open lots came from three extraction gaps: short boundary strokes had been discarded, two folded cul-de-sac frontage strips could not be followed by the straight-strip algorithm, and dashed outer parcel edges needed their documented consecutive corners joined. The second pass retains strokes down to 1 PDF point, follows the two reviewed curved paths (1588 and 1815), and joins 55 known consecutive boundary edges. It keeps the original 1 pt endpoint extension. It never bridges unlocated corners or uses lot areas to select identities. The earlier conservative extraction remains reproducible.

There are 258 lot-sized faces before label filtering. All 178 project lots have one unique decoded number in one unique face. Other shapes are excluded from the viewer. No area-only rescaling or parcel clipping is applied. Fine source linework and extraction artifacts remain; full edge-dimension validation is still pending.

## Registration evidence

Source: `inputs/PLANO_-_URBANIZACION_PH-1-2_0_wch2.pdf`, page 3 (SI101 lotification, March 2014, nominal 1:1000). Page 2 survey notes specify metres and Puerto Rico Lambert NAD83; the existing 63 boundary coordinates are in EPSG:32161. Source hashes and exact PDF vector endpoint references are recorded in `scripts/data/sheet3-survey-controls.json`.

A reflected similarity uses seven distributed corners (121, 109, 89, 72, 60, 37, 170). It fits translation, rotation and a single uniform scale; it does not warp the drawing to fit inherited lots. The other 49 located corners are held out of the fit.

| Check | Result |
|---|---:|
| Fit points / held-out points | 7 / 49 |
| Fit RMS / maximum residual | 0.0301 / 0.0562 m |
| Held-out RMS / maximum residual | 0.0455 / 0.0777 m |
| Scale | 0.35298736 m per PDF point |
| Scale difference from printed 1:1000 | +0.0594% |
| Rotation | +0.00129° |
| Unlocated survey points | 42, 43, 45, 46, 47, 48, 49 |

These are **sheet-to-survey document residuals, not independent ground or field accuracy**. The survey coordinate transcription is inherited; neither field positions nor the entire transcription have been independently certified. Source coordinates are visibly quantized at roughly 8.5 cm nominal spacing. Residuals must not be presented as construction tolerances.

## Geometry results and remaining flags

All 178 candidate polygons are valid; no pair overlaps by more than 1 m². 175 areas agree within 1% of their own inherited plan-table value. The filters of 1% and 1 m² are review/reporting thresholds, not survey tolerances.

| Lot | Plan m² | Recovered m² | Area difference | Review |
|---|---:|---:|---:|---|
| 182 | 393.71 | 381.36 | −3.14% | Printed dimensions and table need reconciliation |
| 183 | 434.10 | 415.34 | −4.32% | Printed dimensions and table need reconciliation |
| 197 | 351.87 | 358.64 | +1.93% | Frontage curve/dimensions need reconciliation |
| 187 | 760.29 | 760.41 | +0.02% | 1.911 m² outside transcribed parcel |
| 188 | 435.66 | 436.86 | +0.28% | 1.192 m² outside transcribed parcel |
| 193 | 843.98 | 844.47 | +0.06% | 1.129 m² outside transcribed parcel |

The three parcel slivers have maximum outside-vertex distances of 0.0520, 0.0659 and 0.0242 m respectively. That is consistent in magnitude with document registration/linework precision, but does not resolve the legal boundary. The polygons are left intact. Phase totals are 11,299.59 m² against 11,337.10 m² plan (−0.3%), and 56,048.80 m² against 56,095.36 m² (−0.1%).

## Infrastructure and dependent models

Re-registration originally reduced traced street centerline inside lots from 785.5 m to 79.8 m. All of the remaining conflict came from the previous Calle 2 trace through lots 16–21. The corrected straight centerline follows STA. 0+00 and STA. 0+92.15 as drawn on sheets 3 and 5. Six dash endpoints agree after applying the −188.88 PDF point horizontal translation from sheet 5 to sheet 3. The fitted length is 92.17 m and the total traced centerline inside lots is now 0.0 m in the audit. The end at Calle 1 is 5.48 m from the inherited mapped centerline. This is a trace discrepancy at the planned junction. The Data tab links directly to sheet 5 and shows the remaining junction check.

Sanitary lines retain the inherited approximate translation between sheet 17 and sheet 3. They remain surface-projected traces, with no inferred pipe burial elevations. Water, storm drainage and electrical networks are available as source sheets but are not yet modeled.

**Plan overlay** now displays the site portion of sheet 3 in the aligned preview with adjustable opacity. **Homes** now toggles concept massing on the survey-aligned lots. The original layout remains available using the preview switch. Its home, car, pad and cut/fill models use the earlier lot traces. Summary/PDF is available in that layout. **Return to survey-aligned preview** restores the recovered lots.

Map picking now uses the continuous terrain hit coordinate instead of the nearest elevation-grid cell, avoiding clicks shifted roughly a cell into a neighboring lot. Layer controls scroll above an open lot card, the card stays hidden on Money/Data tabs, and selecting a lot on a phone collapses the main panel so it cannot sit behind the inspector.

## Original findings on the six flagged lots

These findings were resolved on November 18, 2026. The outcome for each lot is in `scripts/data/sheet3-lot-review.json` and appears on its lot card.

| Lots | What the sheets show | Follow-up |
|---|---|---|
| 182 and 183 | The recovered west edge sits inside the heavy line. Native vector sides of 28.62 m and 29.47 m match the printed 28.61 m and 29.46 m respectively. Part of a 2.65 m callout arrow appears in the lot 183 frontage. | Review the west edge as a block (lots 181–184) and separate the annotation from the frontage. |
| 187, 188 and 193 | Areas agree within 1%. The largest vertex offsets past the transcribed parcel are 5.2 cm, 6.6 cm and 2.4 cm respectively, comparable to the document alignment residuals. | Confirm the shared edges and parcel tie against the survey record. |
| 197 | The table reads 351.87 m². An idealized right angle with the printed 27.00 m and 13.50 m sides and 3.50 m corner radius implies about 361.87 m². The recovered 358.64 m² outline also follows portions of dimension marks. | Confirm the intended table area and recover the curve without the marks. |

The overlay uses an inverse WGS84-to-EPSG:32161 projection and the same sheet similarity used for the recovered polygons. It is rendered to a transparent 2048 × 2048 texture that shares the terrain UVs. The generator checks each 64-pixel tile midpoint against the direct projection and rejects deviations over 0.03 PDF points. This is a resampling check. The source geometry limits remain as described above. The rendering crops the site and strengthens the drawing ink for visibility.

## Reproduce and review

```sh
python scripts/register_sheet_lots.py --output reports/registered
python scripts/register_sheet_lots.py --viewer-data src/data/registered_candidates.json
python scripts/render_aligned_plan.py --check
python scripts/build.py
python -m unittest discover -s tests -p 'test_*.py'
node tests/validate-viewer.cjs
node --test tests/*.test.cjs
```

The first command only writes review artifacts. The second explicitly refreshes the separate viewer candidates. `registered-lots.geojson` uses longitude/latitude; `recovered-lots.svg` remains a sheet-space overlay with nominal-scale area colors, so it can differ slightly from registered-area flags. The JSON includes source/configuration/script hashes, fit/check rows, source page, candidate identity, full polygons, area/containment flags and street agreement. Candidate IDs hash a normalized copy rounded to 1e-6 PDF point (about 0.35 micrometres); the stored and displayed polygons retain full precision. This avoids platform-specific last-bit changes to curve IDs. Checked-in structure, source hashes, identities and flags must reproduce exactly. Float comparisons allow at most 1e-10 absolute roundoff (about 0.011 mm in geographic coordinates), because Mac and Linux projection arithmetic can differ at the last decimal place.

The pipeline stops on revised source documents, moved vector references, missing/ambiguous project candidates, insufficient distributed controls/checks, excessive residual/scale disagreement, invalid polygons or overlaps above 1 m². Tests also verify curved-frontage recovery, held-out fitting, complete lot coverage, source preservation, infrastructure metadata and triangulation. CI runs the new recovery/registration pipeline.

The seven unlocated southern corners and the absence of field verification remain explicit limits.

## Verification of this continuation

Local validation passed: 82 Python tests, 35 Node interaction/outline tests, seven compiled viewer scripts, inherited source consistency and triangulation of all 178 candidate shapes. Browser checks used the in-app browser at 1440 × 900 and 390 × 844: initial rendering; inherited/preview comparison; lot selection by dropdown and terrain click; area, parcel-edge and street warnings; original sheet access; sanitary toggle; Money/Data card visibility; Downside/Base price updates; phone panel collapse and horizontal overflow. No app console warnings or errors were captured. A stopped local preview server was restarted during the session.

The review did not validate every camera position, browser, print/export flow or source dimension. The original-layout overlays and return button were verified from Overview at desktop and phone widths. Screenshots and generated deliverables are outside the repository.

Build 15 verification also covered the aligned Sheet 3 overlay and opacity slider, Elevation switching, original Homes comparison, individual lot findings, the street-sheet link, and the 390 px phone layout. GitHub Actions passed the source, overlay, geometry and viewer checks on implementation commit `b865834`.

## Calle 1 junction continuation

The straight section between the southern centerline dashes and the Calle 2 intersection is now drawn through source endpoints checked against sheet 5. References on sheet 3 are 2602, 2608, 2612 and 2624. Their sheet 5 equivalents are 4364, 4370, 4374 and 4386, translated by −188.88 PDF points. Calle 2 uses the same station vertex on Calle 1. The source-line offset is recorded in the generated data. Outer bends remain under review. The six lot findings remain open while the shared edge and annotation extraction are resolved.

The subsequent [aligned home review](aligned-home-review.md) records 178 contained conceptual placements facing their street frontage, one orientation review (lot 53) and the inherited 3.5 m front allowance. Design grading and the six lot findings remain pending.
