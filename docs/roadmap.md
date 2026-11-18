# Development roadmap

Updated November 18, 2026. The project is a private 3D planning and evidence viewer for the 178 proposed homes at Sagrado Corazón II, not a replacement for the engineer's construction drawings. Its main audience is investors and partners viewing it on a laptop or projector.

## Remaining work order

This is the active sequence agreed with the owner. Use it for PR scope and handoffs. Mark a task complete only when its listed evidence is recorded here or in the linked review.

1. **Align the plan image and finish lot/street review.** Sheet 3 overlay and Calle 2 are built. Calle 1 at Calle 2 now follows centerline dashes matched on sheets 3 and 5, with a shared intersection vertex. Remaining geometry work covers the west edge of lots 181–184, dimension marks on 183/197, confirmation of lot 197’s table area, and survey ties for 187/188/193. Review outer street bends and all affected shared edges. Acceptance includes lot counts, areas, validity, overlap, containment and printed-dimension comparison. Field verification remains outstanding.
2. **Rebuild home placement and grading.** Restore the placement and earthwork methods in the repository. Position the Kahlua footprint using reviewed frontage and source setback rules, check driveway access and house/lot containment, then derive pad elevations and cut/fill from the available DEM and grading sheets. Show placement failures and assumptions. Concept homes now face each lot's street frontage on the aligned view, with containment checks. Lot 53 needs orientation review. Finish setback verification, driveway access and design pad/earthwork checks before treating placements as accepted. The new site-cost workbook supports later pricing once scope and quantities are reconciled.
3. **Complete infrastructure layers.** Validate the sanitary sheet/profile registration and transcribe supported sizes, slopes and inverts. Add storm drainage, potable water, electrical routes and easements from the source sheets. Record planned/existing status where evidenced and keep unknowns visible.
4. **Close permit and financing gaps in parallel.** Verify current issued documents, Phase 2 commencement conditions and the Kahlua/TIPS building-system question. Reconcile both monthly financial workbooks, including the pending draw assumptions identified in Muse’s handoff. Build the 151-home site estimate from quantities and the new rates, then reconcile it with existing infrastructure/pad budgets. See [site cost intake](site-cost-intake.md).
5. **Finish presentation.** Add north-up orthographic viewing and a scale bar, simplify layer navigation, update Summary/PDF for the reviewed geometry, and include the reconciled financial outputs. Preserve visible source and accuracy information.

### Owner decisions, November 18, 2026

- Use the 3.5 m front allowance as the planning assumption. It fits all 178 homes.
- Where printed dimensions and the area table disagree, follow the printed dimensions if they are the best fit. Lot 197 prints 27.00 × 13.50 m with a 3.50 m corner radius, about 361.87 m², against 351.87 m² in the table.
- No field check is available. Results remain document-based.
- PR 5 stays open until step 1 is complete and checked.

### Step 1 status: proven in prototypes, not yet in the viewer

Prototypes are in `build-notes/step1-prototypes/`. The viewer data has not changed.

| Item | Prototype result |
|---|---|
| Lots 182 and 183 | Leaving out drawing path 2062, a thin line inside the heavy west boundary, brings both within 1% of the table |
| Hatched marks and dimension ticks | Leaving out hatch fills (path 9880 onward) and repairing corners keeps all 178 lots, with no overlaps above 0.05 m² |
| Lot areas | 177 of 178 within 1% of the table; lot 197 is the exception. Phase totals are 11,339.0 and 56,099.1 m² against 11,337.10 and 56,095.36 m² |
| Printed dimensions | 638 labels read; 601 of 629 labelled straight edges agree within 0.15 m. The other 28 still need review, and many look like labels matched to the wrong edge |
| Lots 187, 188, 193 | Outside the parcel by at most 5.2, 6.6 and 2.4 cm, below the 7.8 cm largest survey check residual |
| Streets | Centerlines midway between frontages match the drawn dashes to a median of 0.08 m or better on 12 of 13 streets. Calle 12 needs its cul-de-sac tail trimmed |

Remaining: port these into `scripts/` with tests, regenerate lots, streets and homes, update the viewer text and lot review notes, then recheck and close step 1.

### Alignment with Muse

Reviewed against `mvp-spec-3d-site-plan-tool.md` (November 11, 2026) and sections 5, 6.4 and 9–10 of `Sagrado-Corazon-II-Build-Handoff.html`.

| Muse deliverable | Current build | Work still required |
|---|---|---|
| Terrain, georeferenced lots and click inspection | Built and expanded with 178 recovered lots, document control checks and an aligned source overlay | Six lot findings, full dimensional review and independent field checks |
| Home massing, views and layers | Concept massing fitted to all 178 recovered lots, plus original comparison | Review lot 53's orientation, detailed Kahlua model, setbacks, access and grading |
| Live phase economics | Inputs, phase totals and simple scenarios built | Monthly financing reconciliation, per-home cost stack, site estimate integration and timeline |
| Cut/fill and measuring | Measuring built, inherited earthwork retained in original layout | Rebuild pad/volume calculations for moved lots and verify against grading drawings |
| Screenshot and summary | Existing screenshot/export behavior | Update aligned Summary/PDF and reconciled figures |
| Expansion features | Source reader, permit register, route layers and geometry audit added | Flood/wetland/soil screening, zoning-fit checks, detailed utilities and month-by-month staging |

Muse’s original viewer milestones are largely implemented. Its remaining expansion work still applies, and the new geometry review requires the dependent home/earthwork calculations to be reassessed. Layout generation and multi-project support remain later optional work from the handoff. The handoff’s original accuracy statements and money figures are historical inputs to the current review. Its unresolved Phase 2 draw decision and possible double-counted infrastructure equity still require reconciliation.

## Done

- **Reproducible build and geometry review** (PR 1, merged November 16, 2026). Editable source recovered from the standalone HTML, Step 13 reproduced byte for byte, automatic build and geometry checks, and the 43-lot review queue exported as CSV and GeoJSON.
- **Lot shapes from the sheet 3 vectors** (PR 4). A tested extraction script and a GeoJSON export of candidate shapes in sheet coordinates. Initial PR 4 output had no lot numbers or ground positions. The first identification pass read all 215 printed labels and provided 139 one-to-one deal-lot candidates. PR 5 now recovers all 178 and adds a separate survey-aligned preview; see the registration review.
- **Layer-agreement checks in the audit** (PR 3). Homes against their lots, street centerlines against lots, and drawn against plan area per phase, with a `homes-outside-lot.csv` export.
- **Presentation fixes** (PR 2). No geometry, routes or financial figures changed.
  - Dragging to rotate the map no longer selects a lot or changes the readout when the mouse is released.
  - The tool buttons no longer appear on the Money and Data tabs.
  - The Money table fits its panel and shows full values at desktop, tablet and phone widths.
  - The map renders at the screen's own resolution (capped at 2x) instead of 1x.
  - Lot outlines are constant-width with a dark casing, fills are stronger, and Phase 1 is blue so it reads against vegetation. Area-discrepancy colors are now legible.
  - Lot numbers are lot-sized and appear only when the camera is within 280 m; the selected lot's number is always shown.
  - Satellite, Plan overlay, Homes, Measure, Elevation and Orbit buttons show whether they are on. Elevation is a toggle.
  - On phones the map starts uncovered, with both panels collapsed.
  - The Summary/PDF note states the audit count and no longer calls the parcel boundary exact.

## Findings from the inherited-build review on November 16, 2026

These are screening results against the inherited data, not survey findings. The home, street and phase-area rows are reproduced by `scripts/audit_geometry.py` and pinned by tests (PR 3), so any change to them needs review. They show that layers disagree, not which layer is wrong.

| Check | Result |
|---|---|
| Parcel boundary area, recomputed from the survey coordinates | 152,482 m² against 152,470 m² printed (0.01%) |
| Plan-table areas, summed by phase | 11,337.10 m² and 56,095.36 m²; both match the stated totals |
| Drawn lot area by phase | Phase 1: 8,946 m², 21.1% under plan. Phase 2: 52,239 m², 6.9% under plan |
| Homes extending beyond their own lot by more than 1 m² | 24 of 178. Lots 194–197 have about 58% of the house outside |
| Homes overlapping another home by more than 1 m² | 2 pairs: 56/59 and 67/68 |
| Traced street centerline running inside lot polygons | 785 m of 2,696 m (29%), crossing 53 lots |
| Lots drawn as plain four-corner shapes | 164 of 178 |

The home footprint is the one the viewer models: a 7.70 × 10.52 m body plus a 5.91 × 6.50 m carport slab, 118.24 m² together. The 1 m² and 1 m thresholds are reporting filters, not tolerances. The boundary, four-corner and vector-linework rows were measured once by hand and are not in the audit.

Other findings:

- **No CAD is available.** The owner confirmed this on November 16, 2026, so the engineer's PDF is the best geometry source on hand.
- **Sheet 3 of the PDF is true vector linework at 1:1000**, with printed dimensions on lot edges and bearings on streets. Coordinates appear snapped to a 0.24 pt grid, about 8.5 cm on the ground.
- **Many lot shapes can be recovered from it.** Lot side and rear lines are stroked, but frontage lines are drawn as thin six-sided filled shapes. `scripts/extract_sheet_lots.py` (PR 4) takes the stroked lines plus the centerlines of those filled shapes, lengthens line ends by 1 pt so they meet, and builds closed shapes. It recovers 188 lot-sized shapes, 145 of which match a deal-lot plan-table area within 1%; 77 shapes fall between 309.8 and 312.5 m², against the standard plan area of 312 m². The sheet shows 215 lots. That original match ignores which lot is which, so 145 is an upper bound on lots recovered at the right size. With printed labels attached in the follow-up, 136 deal-lot candidates match their own table area within 1%. That conservative pass ignored frontages that curl back on themselves. The subsequent recovery follows the two reviewed curved strips explicitly.
- **The previous ground-position matching attempt was ambiguous.** The existing sheet-to-ground registration is off by a median of about 6 m, half a lot width, so 115 of the 143 lots that found an area-matching shape nearby had more than one candidate. Lots with no area-matching shape nearby include 29–34, 54–55, 69–72 and 198–199; the causes have not been diagnosed.
- **Cut, fill, pad elevations and home positions cannot be regenerated.** `project.json` points to scripts under `hidden_files/terrain_work/` that are not in the repository. These values will be stale once lot boundaries move.
- **The terrain is displayed on a 300 × 349 grid** (about 4.3 m cells) with nearest-cell lookup, although the source DEM is 1 m.
- **Imagery is about 1 m per pixel** across a 1.27 × 1.55 km frame, so it blurs at lot level.
- **The bottom bar on the Money tab headlines the phase-block peak** ($24.7M at default inputs). That figure is not a loan or equity requirement, and it is far above the monthly loan peaks the handoff reports for the workbooks (about $6.0–6.5M for Phase 2). The workbooks have not been reconciled in this review.

## Current: registered review candidates (PR 5, pending merge)

All 178 project lot candidates are now recovered. Seven documented survey corners establish the sheet registration, with 49 held out for checks. Document agreement is 4.6 cm RMS, not field accuracy. The preview includes the Sheet 3 overlay with adjustable opacity, six lot inspection notes and the corrected Calle 2 centerline. The corrected centerline clears lots 16–21. The Calle 1 junction correction is checked against matched source dashes and the common Calle 2 station. **Homes** now toggles 178 conceptual placements that face their street frontage. Lot 53 needs orientation review. See the [registration review](sheet3-registration-review.md).

## Next: dimensional and route review

1. Review the shared west edge of lots 181–184, remove the dimension marks affecting lots 183 and 197, and confirm lot 197’s table area. Verify the parcel-edge strips on lots 187, 188 and 193 against the survey record. Complete the dimension/frontage checks before accepting the recovered geometry.
2. Review the remaining outer street bends after the Calle 1 junction correction. Check frontage curves and road space as connected blocks. Reconcile the sheet 17 sanitary trace separately.
3. Locate or explicitly carry the seven unlocated southern survey corners, and obtain independent ground/field checks before representing the drawing alignment as verified site position.
4. Rebuild home placement and the pad/earthwork method in this repository for accepted boundaries. The original calculation scripts remain missing. Report assumptions, DEM resolution and exclusions; do not reuse stale values on moved lots.
5. Update Summary/PDF for the accepted geometry and home layout.

Acceptance: every changed polygon has provenance, dimensional/topology checks and visual source comparison. Unresolved geometry and field uncertainty remain visible. Source drawing detail and small extraction artifacts are retained for review; this is not a construction or staking dataset.

## Then: presentation mode, infrastructure and readability

- Guided views for site overview, each phase, infrastructure and economics, with an uncluttered default and a stable legend.
- A true north-up plan view with a north arrow and scale bar. The current top-down view uses a perspective camera.
- Sharper imagery for the site itself, and the Kahlua home modeled from its shop drawings in place of the box massing.
- Shareable links to a lot or view, and a direct link from a selected feature to its source sheet.
- Refine the street and sanitary sewer traces against the corrected registration, keeping centerlines separate from measured pavement or right-of-way widths.
- Add storm drainage, water and electrical features only where the supplied drawings support them. Capture sizes, structures and elevations with page references when legible; leave unknowns explicit.
- Reconcile the Summary/PDF export with the current evidence and accuracy labels.
- Browser-level automated tests for the interactions that are checked by hand today.

Acceptance: layers can be reviewed independently; each added feature has an identifiable source, and approximate routes are visibly differentiated from verified geometry.

## Permit readiness and development economics

- Retain the historical permit register. Record issue dates, the document's stated validity, phase applicability, outstanding conditions and the source page separately from any later verification.
- Resolve Phase 2 PUI/CFSE/payment/tree-inventory evidence gaps, and reconcile the approved Kahlua concrete/block design with the proposed TIPS system using additional project evidence. Do not infer approval from an earlier letter.
- Reconcile the financial model with the workbooks on a monthly cash-flow basis, including financing peaks and timing. Preserve the approved Phase 1 $250,000 sale assumption and clearly label alternatives.

Acceptance: permit status changes are backed by dated evidence; model differences are explained rather than hidden in a single headline total.

## Aligned home overlay continuation

The Homes button stays in the survey-aligned mode, with homes initially visible. The placement search finds each lot's street frontage, follows the direction of the row on corner lots, and sets the home square to that frontage. It checks a full roof/carport rectangular envelope and a 3.5 m front allowance inherited from the handoff. That allowance remains a planning assumption while source setback rules are reviewed. Amber massing marks any of the six geometry-review lots or a home turned more than 15 degrees from its frontage, which currently applies to lot 53. See the [aligned home review](aligned-home-review.md). The viewer seats models above sampled terrain for inspection. It presents no recalculated design pads or earthwork volumes for these homes.
