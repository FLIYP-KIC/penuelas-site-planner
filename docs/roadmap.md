# Development roadmap

Updated November 17, 2026. The project is a private 3D planning and evidence viewer for the 178 proposed homes at Sagrado Corazón II, not a replacement for the engineer's construction drawings. Its main audience is investors and partners viewing it on a laptop or projector.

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

All 178 project lot candidates are now recovered. Seven documented survey corners establish the sheet registration, with 49 held out for checks. Document agreement is 4.6 cm RMS, not field accuracy. The survey-aligned preview defaults on and marks six lots for geometry review. The Homes and Plan overlay buttons in Overview open the original layout for comparison. A return button restores the survey-aligned preview. Streets share the new registration; the remaining 79.8 m of centerline crossing lots 16–21 is explicitly flagged. Read [the registration review](sheet3-registration-review.md).

## Next: dimensional and route review

1. Check printed dimensions and source topology for lots 182, 183 and 197; inspect the small parcel slivers on 187, 188 and 193. Do not area-scale or clip these differences away. Complete a dimension/frontage check for every recovered lot before treating candidates as accepted geometry.
2. Refine the street trace across lots 16–21 against sheet 5 and the lotification; check frontage curves and road space as connected blocks. Reconcile the approximate sewer sheet-17-to-3 placement separately.
3. Locate or explicitly carry the seven unlocated southern survey corners, and obtain independent ground/field checks before representing the drawing alignment as verified site position.
4. Rebuild home placement and the pad/earthwork method in this repository for accepted boundaries. The original calculation scripts remain missing. Report assumptions, DEM resolution and exclusions; do not reuse stale values on moved lots.
5. Update the Summary/PDF and plan-image overlay for the accepted registration, then re-enable them in that mode.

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
