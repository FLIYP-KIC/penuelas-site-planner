# Development roadmap

Updated November 27, 2026. The project is a private 3D planning and evidence viewer for the 178 proposed homes at Sagrado Corazón II. Its main audience is investors and partners viewing it on a laptop or projector. The engineer’s construction drawings govern design and field work.

## Remaining work order

**November 27 · Expansion step 5 in PR #33.** The drawing-scale Kahlua exterior fits all 178 recovered lots. Each lot lets the reviewer compare A101 with the roof-off Blender interior. The roof follows A102’s 3-inch ridge and ten marked low points. Next, resolve the entrance elevations, confirm drainage details, reconcile gross area and review the structural and services sheets. [Editable model, measurements and open checks](kahlua-model.md)

**November 26 · House-to-street review.** All 178 homes now have a survey-aligned section and a printable field sheet. The Calle 4 pilot covered lots 53 and 54. The follow-up added lots 51 and 55, all 57 Calle 3 homes and the remaining 117 homes on nine streets. The drawings support station estimates for 175 lots. Lots 73–75 carry a 0.85 m station-length discrepancy on Calle 5. Field elevations, actual curb locations and a common vertical benchmark are still needed to calculate driveway slopes. [Street coverage and field checks](street-profiles.md)

**Expansion steps 2 and 4.** The private viewer includes utility service evidence and sheet 30 easements for all 178 lots. The Money tab includes adopted monthly funding for both phases, permit follow-ups, batch and start delays, and the draft JV scenarios. The plan and worksheet can be reviewed alongside each lot’s utility card. Step 3, the Phase 2 contractor bid package, is in progress with Anita. [Utility evidence](lot-utility-evidence.md) · [Monthly schedule](monthly-schedule.md) · [Six-step plan](expansion-plan.md)

This is the active sequence agreed with the owner. Use it for PR scope and handoffs. Mark a task complete only when its listed evidence is recorded here or in the linked review.

1. **Align the plan image and finish lot/street review. Complete in PR 5.** All 178 lots, the street centerlines and the printed-dimension comparison are done. Evidence is in the [registration review](sheet3-registration-review.md#step-1-result-november-18-2026). Printed lengths on lots 33, 53 and 189 are listed for the engineer to confirm.
2. **Rebuild home placement and grading. Complete as a document-based screening in PR 11.** Driveway access, the review of lot 53 and the seven tight homes, and the aligned Summary/PDF are in the [aligned home review](aligned-home-review.md). Earthwork to the engineer's grades is in the [earthwork review](earthwork-review.md). Legal setbacks remain unverified, and the engineer has not reviewed these results. The new site-cost workbook supports later pricing once scope and quantities are reconciled.
3. **Complete infrastructure layers.** Validate the sanitary sheet/profile registration and transcribe supported sizes, slopes and inverts. Add storm drainage, potable water, electrical routes and easements from the source sheets. Record planned/existing status where evidenced and keep unknowns visible. **Sheets registered.** All seven utility plan sheets match sheet 3 within 0.16 pt (about 5 cm). The electrical and easement sheets are drawn 0.063% smaller, and the water sheet's fit covers only part of the sheet. 47 of the 48 sewer manholes lie within 1.4 m of the existing sewer traces. **Sewer sheet read:** 48 manholes and 48 runs (2,527 m). 45 of 47 printed lengths match the measured runs within 0.5 m. Of 15 runs with slope and both inverts, 5 are consistent, 6 suggest drop manholes, 2 fall less than their slope, and 2 print an implausible `S=.1924`. The survey-aligned view now draws this network in place of the earlier traces, with 13 runs in amber for review and a run table on the Data tab. **Storm sheet read:** 21 inlets, a junction box and 3 outfalls, with 22 runs (694 m) of 18- to 36-inch pipe. 14 of 18 printed lengths match the measured runs within 0.5 m, and the slopes from the printed inverts match the profile sheet. Only the outfall that takes Phase 1's runoff reaches the retention basin. Phase 2 drains to two outfalls of its own, with no pond drawn. The engineer should confirm the Registro "A" inverts, which rise 0.90 m toward the outfall and differ from the profile sheet, and a run printed 31.58 m but drawn 27.45 m. Storm drainage is its own map layer with 9 runs in amber and a run table on the Data tab. See [utility layers](utility-layers.md#5-the-storm-drainage-network-from-sheet-12). Sheet 18 confirms the western Phase 2 main and hydrants; its partial fit and the shared feed are documented in [utility layers](utility-layers.md#potable-water-fit-and-quantities-sheet-18). The main viewer maps the sheet 26 overhead electrical routes, service arrows for all 178 project lots and the confirmed feeder stretches from sheet 27. See [electrical distribution](utility-layers.md#electrical-distribution-on-sheets-26-and-27). The private viewer now maps the supported water and easement geometry. Seven service endpoints, ambiguous feeder stretches and recorded easement references await additional evidence. [Drawing decisions](lot-utility-evidence.md#decisions-for-private-review)
4. **Close permit and financing gaps in parallel.** Verify current issued documents, Phase 2 commencement conditions and the Kahlua/TIPS building-system question. Reconcile both monthly financial workbooks, including the pending draw assumptions identified in Muse’s handoff. Build the 151-home site estimate from quantities and the new rates, then reconcile it with existing infrastructure/pad budgets. See [site cost intake](site-cost-intake.md). **Workbooks reconciled.** Both monthly workbooks now rebuild to the cent, and the November 19 decisions are applied. Adopted loan peaks are $3,698,527 in June 2027 (Phase 1) and $6,341,621 in September 2027 (Phase 2), with at most $9,643,087 owed on both loans at once. See the [financing reconciliation](financing-reconciliation.md); the peak-based fees stay as typed, by decision. The Money tab and Summary/PDF now show these loan peaks, and the phase-block figure is labelled as a screening estimate. **Permits reviewed against the schedule.** None of the Phase 2 prerequisites is evidenced, though Phase 2 work starts in January 2027. Phase 1's PUI expires June 22, 2027, before Phase 1 work ends. No supplied document approves the Kahlua model in TIPS panels. See [permit readiness](permit-readiness.md). **Phase 2 site estimate built.** $2,906,703 to $3,078,123 ($19,250 to $20,385 per home) from measured frontage, street lengths, step 2's lot earthwork and the sheet 17 and 18 utility takeoffs, against the workbook's $3,095,500 ($20,500 per lot, effectively Phase 1's per-home figure). The range comes from cut and fill, priced per home or by volume, because no source prices cut and fill separately. Storm drainage, any Phase 2 pond and hauling Phase 2's surplus cut are not yet estimated. See the [site estimate](site-estimate.md). Step 4's remaining items wait on owner action (Phase 2 prerequisites, TIPS approval, the Phase 1 PUI after June 22, 2027) and on step 3. Phase 2 sewer uses 1,800 m and 33 manholes from sheet 17 ($265,882). Potable water uses 1,781.9 m of main and 11 hydrants from sheet 18 ($201,358.50 at the Phase 1 site workbook rates). The shared water approach awaits phase allocation. Storm drainage pricing remains open. **Monthly schedule built (expansion step 4).** The Money tab shows each phase month by month from the adopted models: draws, interest, closings and balances, which reproduce the adopted balances to the cent. It adds one milestone per permit item with its follow-ups, the PUI and Phase 2 start checks, batch delays, and the draft JV, kept as a separate scenario by owner decision ($2,520,000 peak funding at the 3-month build the owner chose on November 30, 2026; $2,685,000 at the proposal's 4 months). Delaying either phase's July 2027 batch by a month lifts the most owed on both loans at once above $10.1M. Starting Phase 2 three months late costs about $40,555 in interest but lowers that figure to $7.61M, because the two loans' heaviest months no longer coincide. The owner named the land owner / developer to follow up on every permit item, recorded in the permit register. See the [monthly schedule](monthly-schedule.md).
5. **Finish presentation.** Add north-up orthographic viewing and a scale bar, simplify layer navigation, update Summary/PDF for the reviewed geometry, and include the reconciled financial outputs. Preserve visible source and accuracy information. **North-up plan view built in PR 16.** **Plan view** shows the map from straight above at one scale, with north up, a north arrow and a scale bar that stays true as you zoom. Screenshot PNG and Summary/PDF taken from it carry the arrow, the bar and a "not field verified" note. Lot 197 measures 13.515 × 26.981 m in the plan against the printed 13.50 × 27.00 m. **Summary/PDF and step 4's outputs in PR 17.** Summary/PDF always reports the survey-aligned review. It leads with a north-up plan of the whole parcel and adds the sheet 17 sewer, the current Phase 2 screening estimate and its exclusions beside the Phase 2 workbook's $3,095,500 site budget, and permit timing against the loan schedule, with every item "not verified". The Money tab shows the estimate read-only, and its panel no longer runs under the bottom bar on phones. See [presentation](presentation.md). **Layer navigation in PR 20.** The map groups lots, streets and utilities, and buildings and context. A visible hint appears when the sewer or storm run table needs horizontal scrolling. **Lot cards in PR 21.** Each lot shows its phase's cost and profit per home. Phase 1 leads with the owner's TIPS estimate and shows the loan workbook alternative. See the [per-home reconciliation](financing-reconciliation.md).

### November 21 expansion

The next pilot brings together house placement, driveway access, street grades and electrical easements on Calle 4. Anita can identify current pricing and develop the detailed Kahlua model while the pilot is built. The companion plan maps all six proposed builds to the original steps and gives an acceptance check for each. [Six-step expansion plan](expansion-plan.md)

### Owner decisions, November 18, 2026

- Use the 3.5 m front allowance as the planning assumption. It fits all 178 homes.
- Where printed dimensions and the area table disagree, follow the printed dimensions if they are the best fit. Lot 197 prints 27.00 × 13.50 m with a 3.50 m corner radius, about 361.87 m², against 351.87 m² in the table.
- No field check is available. Results remain document-based.
- PR 5 stays open until step 1 is complete and checked.
- Earthwork is measured from USGS 1 m lidar ground to the engineer's grades on sheet 4. This replaces the first estimate, which held each pad at existing ground.
- Steps 3 and 4 are with anita6483 while step 2 finishes.

### Alignment with Muse

Reviewed against `mvp-spec-3d-site-plan-tool.md` (November 11, 2026) and sections 5, 6.4 and 9–10 of `Sagrado-Corazon-II-Build-Handoff.html`.

| Muse deliverable | Current build | Work still required |
|---|---|---|
| Terrain, georeferenced lots and click inspection | Built and expanded with 178 recovered lots, document control checks and an aligned source overlay | Engineer confirmation of printed lengths on lots 33, 53 and 189 |
| Home massing, views and layers | PR #33 adds the Kahlua exterior to all 178 recovered lots and a floor-plan cutaway for the selected house | Resolve the open model dimensions and review lot 53's orientation, setbacks and grading with the engineer |
| Live phase economics | Inputs, phase totals and simple scenarios built | Monthly financing reconciliation, per-home cost stack, site estimate integration and timeline |
| Cut/fill and measuring | Measuring built. Cut/fill measured from lidar ground to the engineer's sheet 4 grades on the recovered lots | Engineer review and confirmation of the vertical datum |
| Screenshot and summary | Aligned Summary/PDF lists the recovered lots, access, earthwork to the engineer's grades and accuracy limits | Add reconciled financial figures |
| Expansion features | Source reader, permit register, route layers and geometry audit added | Flood/wetland/soil screening, zoning-fit checks, detailed utilities and month-by-month staging |

Muse’s original viewer milestones are largely implemented. Its remaining expansion work still applies, and the new geometry review requires the dependent home/earthwork calculations to be reassessed. Layout generation and multi-project support remain later optional work from the handoff. The handoff’s original accuracy statements and money figures are historical inputs to the current review. Its unresolved Phase 2 draw decision and possible double-counted infrastructure equity still require reconciliation.

## Done

- **Expansion step 2 private viewer** ([PR 27](https://github.com/FLIYP-KIC/penuelas-site-planner/pull/27)). The four drawing checks cover Calle 4 lots 53 and 54 and Calle 11 lots 187 and 188. [Drawing decisions and source limits](lot-utility-evidence.md#decisions-for-private-review)

- **Expansion 1 pilot, November 26, 2026:** Calle 4 profiles for lots 53/54, source/revision/datum records, explicit road-reserve gaps, and printable lot sheets with field-reading space. See the [pilot evidence and continuation](calle4-profiles.md). The subsequent [site-wide review](street-profiles.md) extends coverage to all 178 homes. Field confirmation remains open.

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

## Current: step 1 complete in PR 5

All 178 lots are recovered from the engineer's sheet and registered to the survey. Areas, overlaps, parcel containment, printed dimensions and street centerlines are checked, with results in the [registration review](sheet3-registration-review.md#step-1-result-november-18-2026). **Homes** toggles 178 conceptual placements that face their street frontage. Lot 53 needs orientation review.

## Step 2 result: home placement and grading

1. **Done.** Check driveway access for each home and review lot 53's orientation and the seven homes within 1 m of a side lot line. All 178 driveways reach their street with a 3.0 m lane. No home is now within 1 m of a side lot line.
2. **Done.** Rebuild the pad and earthwork method in this repository for the recovered lots. Bringing the lots from lidar ground to the engineer's grades takes about 87,378 m³ of cut and 27,646 m³ of fill.
3. **Done.** Compare existing ground with the grading sheet. 40 of 178 homes are within 0.5 m of the engineer's pad, 98 need the ground lowered and 40 need it raised.
4. **Done.** Update Summary/PDF for the recovered geometry, home layout and earthwork.

Methods, assumptions, exclusions and what could not be read are in the [earthwork review](earthwork-review.md).

Acceptance: every changed polygon has provenance, dimensional/topology checks and visual source comparison. Unresolved geometry and field uncertainty remain visible. This is not a construction or staking dataset.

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

The Homes button stays in the survey-aligned mode, with homes initially visible. The placement search finds each lot's street frontage, follows the direction of the row on corner lots, and sets the home square to that frontage. It checks a full roof/carport rectangular envelope and a 3.5 m front allowance inherited from the handoff. The owner accepted that allowance as the planning assumption on November 18, 2026. Amber massing marks a home turned more than 15 degrees from its frontage, which currently applies to lot 53. See the [aligned home review](aligned-home-review.md). The viewer seats models above sampled terrain for inspection. Pad elevations and earthwork volumes follow the engineer's sheet 4 grades, as described in the [earthwork review](earthwork-review.md).
