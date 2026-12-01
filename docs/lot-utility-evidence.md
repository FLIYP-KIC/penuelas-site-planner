# Electrical easements and utility service by lot

Expansion step 2 covers all 178 project lots in the [restricted viewer](https://penuelas-site-planner.ablazefrost7.chatgpt.site/#lot-utilities). Open **Overview → Inspect a lot → Utility service & easements** for the evidence and drawing links. **Show easements & driveway** centers a north-up view of the lot. The easement, primary, secondary and water switches are independent. Blue-white lanes follow the screened 3 m concept driveway from the carport to the lot line and across to the street axis.

## Drawing sources and associations

The [engineer's plan set](../inputs/PLANO_-_URBANIZACION_PH-1-2_0_wch2.pdf) is pinned by SHA-256 in the [generated record](../scripts/data/lot-utilities.json). The alignments are in the [utility registration review](utility-layers.md#1-registering-the-utility-sheets). Sheet 30 matches sheet 3 at 0.146 pt RMS across 616 line ends. Measurements and overlap checks use Puerto Rico State Plane (EPSG:32161). The viewer receives latitude/longitude coordinates. The agreement is between drawings.

| Evidence | Drawing | Lot association |
| --- | --- | --- |
| Electrical easements | ES105, sheet 30, September 2013. Legend on ES103, sheet 28. | Intersect the traced outline with the recovered lot, saved concept home envelope and reconstructed concept driveway lane. Report area overlaps above 0.05 m². |
| Power | ES101 and ES102, sheets 26 and 27, September 2013. | Use the lot arrows and checked pedestal endpoints from [PR #24](https://github.com/FLIYP-KIC/penuelas-site-planner/pull/24). Primary spans and confirmed feeder portions are associated by distance. |
| Sanitary sewer | PS101, sheet 17, February 2014. | A lateral needs a single unambiguous lot tip and a join to an identified main. The reader checks opposing edges of the filled vector stroke and retains its path number. 160 lots have an identified drawing connection. |
| Storm drainage | SI402, sheet 12, February 2014, revision 1 of February 2016. Calle 4 pilot catchment on SI401, sheet 11, and street plan/profile on sheets 5 and 7. | Distance to the nearest mapped run or structure. For lots 53 and 54, the catchment and street grade identify the intended drainage direction. Actual driveway and curb flow paths remain open. |
| Potable water | PS102, sheet 18, February 2014. | Connect a single lot tip to a 4-inch main where the matched western area supports the assignment. The Calle 4 pilots also have direct sheet reads outside the map fit. |

The nearby screen uses a 15 m cutoff measured from the recovered lot edge. Each lot has a dedicated field-evidence record, currently empty. A dated field observation needs a location, date and source before it can be entered. All legal easement references remain open.

## Sheet 30 and water limits

- **T-01** follows the two visible outer edges of the right-of-way for 38 kV line 37300. Sheet 28 labels 100 ft (30.48 m) and calls the line and right-of-way existing. The map follows the source edges and end caps.
- **DG-01 through DG-10** follow the 10 hatched down-guy boxes, including the lighter box between lots 90 and 91. Sheet 28 specifies 10 × 30 ft. **E-01** is the triangular hatch across the street from lot 152, immediately east of the transmission right-of-way. Sheets 26 and 27 put pole P6 at its tip. The best planning interpretation is a reservation associated with P6. Sheet 28 uses similar single hatching for both the down-guy and primary aerial rights-of-way. The fragment has no dimension or identifying leader. The viewer keeps a dashed alignment and leaves its purpose and full width open.
- The outlines overlap 20 recovered project lots. Step 5's larger drawing-based home outline intersects down-guy areas on lots **28, 72, 78, 79, 90, 97, 132, 147, 191 and 203**. No modelled 3 m driveway lane intersects a mapped sheet 30 outline at the reporting threshold. The earlier massing rectangles had no home crossings; that result is superseded. See the [current overlap measurements](kahlua-validation.md#placement-access-and-earthwork). The selected lot’s overlap is emphasized on the map. Confirm placement, recorded rights and operating clearances before design decisions.
- The water layer clips west main routes to the convex hull of the 100 matched controls. It shows 1,429.6 m of 4-inch main and nine hydrants. This is the supported map portion of the sheet’s 1,781.9 m west takeoff and 11 west hydrants. East and unmatched west areas remain coverage gaps. The **112.7 m shared PR-132 approach** is a separate drawing quantity outside the match hull, with tapping scope and phase allocation open.

## Pilot checks

| Lot | Easement check | Power and sewer | Storm drainage and water |
| --- | --- | --- | --- |
| 53, Calle 4 | Sheet 30 shows no intersecting easement at the turnaround. | Sheet 27 service traces to a pedestal. Sheet 17 path 3371 joins the MH 17–7 main. | Sheet 11 places the lot in catchment 7A. Sheet 12 has no mapped facility within 15 m. Sheet 18 path 305 joins the turnaround main outside the map fit. |
| 54, Calle 4 | Same turnaround check on sheet 30. | Sheet 27 service traces to the same pedestal. Sheet 17 path 3373 joins the MH 17–7 main. | Same storm catchment and proximity result. Sheet 18 path 304 meets the rounded side of a 4-inch drilled cast-iron cap (paths 300–302). A takeoff for lot 54 is the likely design intent. Its internal connection and installed condition are unconfirmed. The frontage is beyond the map fit. |
| 187, Calle 11 | DG-08 overlaps 13.31 m² of the recovered lot. Concept home and driveway clear the outline. | Sheet 27 traces the arrow to a pedestal. Sheet 17 shows a lateral. | The nearest mapped storm facility falls outside the 15 m screen. PS102 registration has no east-section fit. |
| 188, Calle 11 | DG-08 overlaps 13.79 m² of the recovered lot. Concept home and driveway clear the outline. | Sheet 27 shows the arrow and confirmed service linework. Its supply endpoint remains unconfirmed. Sheet 17 shows a lateral. | The nearest mapped storm facility falls outside the 15 m screen. PS102 registration has no east-section fit. |

## Decisions for private review

- **Calle 4 drainage.** Sheet 11 encloses both pilots in the 4.63-acre catchment 7A. Sheet 12 connects inlet 7A to inlet 7 on the western system draining to the headwall at PR-132. Sheets 5 and 7 show the designed street centerline falling 2.25% toward Calle 1, from 101.39 m at station 0+00 to 100.53 m at 0+38.13. Street runoff is therefore expected to leave the turnaround toward Calle 1. The precise route from either driveway along the gutter still requires curb and driveway elevations.
- **Calle 4 water.** The D-shaped fitting matches the sheet 18 legend entry *tapón barrenado de hierro fundido de 4″*. Lot 53 meets the main directly. Lot 54 reaches the drilled cap. A utility service detail or as-built can confirm the actual tap. Both lot cards link to the design sheet even though their frontages lie outside the supported map area.
- **Shared water approach.** Sheet 18 marks the connection point and labels a 4-inch valve and a 4 × 4 × 4-inch tee on the approach. Carry 112.7 m once for both sections. The supplied drawing gives no contractual tapping scope or phase split. Additional survey or revised drawing control would be needed to extend the water overlay to unmatched west edges and the east section.
- **Electrical service.** Sheet 27 shows a service arrow for each project lot and a continuous path to a pedestal for 171. Retain the approach only for 27, 86, 87, 188, 189, 192 and 193. Pole P16 and transformer T-25 are visible beside 188 and 189. Their proximity does not establish which supply endpoint serves either lot. The 39 identifiable feeder stretches remain separate across ambiguous gaps. A legible circuit detail or utility as-built can settle the remaining endpoints and feeder continuity.
- **Easements and construction clearances.** Use the 100-ft existing transmission right-of-way and the ten 10 × 30-ft proposed down-guy boxes as drawn. E-01 remains an undimensioned P6-area hatch. Obtain the recorded instrument and utility clearance conditions before treating a plan outline or modeled clearance as controlling for construction.

The private implementation meets the expansion step 2 acceptance checks for all 178 lots. [PR 27](https://github.com/FLIYP-KIC/penuelas-site-planner/pull/27) merged into the electrical branch and reached main in [PR 24](https://github.com/FLIYP-KIC/penuelas-site-planner/pull/24). The drawing clarifications are in [follow-up PR 32](https://github.com/FLIYP-KIC/penuelas-site-planner/pull/32). The public transfer of accepted nonfinancial fields belongs to step 6.

Rebuild the evidence with `python scripts/read_lot_utilities.py` or use `--check` to compare it with the pinned record. On Windows, set `PYTHONUTF8=1` before the project commands. The separate public viewer is scheduled for step 6 after private review.
