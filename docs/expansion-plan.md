# Six-step expansion plan for Sagrado Corazón II

November 21, 2026 · Proposed work for the 178-home Peñuelas viewer

Start on Calle 4. An engineer looking at lots 53 and 54 should be able to trace a route from the carport to the street, see how much ground the grading plan moves, and identify the measurements that would resolve a question. Use those same two lots to review the utility overlay and the first detailed Kahlua model. The first deliverable is a private map view and a one-page lot review that can go to a site meeting.

Anita endorsed the lot profiles and utility work, can supply updated pricing or identify the applicable existing source, and can develop the house in Blender or Unreal. Pricing and the house model can start alongside the pilot. The six numbers below refer to this expansion. The original roadmap and its division of work still identify who maintains each part of the project. [Original roadmap](roadmap.md) · [Agreed work split](https://github.com/FLIYP-KIC/penuelas-site-planner/issues/10) · [Original viewer specification](../mvp-spec-3d-site-plan-tool.md)

| Expansion step | Extends original roadmap step | First result to review |
| --- | --- | --- |
| 1. House-to-street profiles | 2 · Home placement and grading | Two Calle 4 lot sheets with ground, pad and driveway in side view |
| 2. Easements and utilities by lot | 3 · Infrastructure | Sheet 30 over the pilot lots and a service record with drawing references |
| 3. Phase 2 contractor pricing | 3 and 4 · Quantities and costs | A bid sheet and a comparison using prices Anita selects |
| 4. Permits, batches and funding | 4 · Permit and financing evidence | A monthly private schedule showing what a delay changes |
| 5. Detailed Kahlua home | 2 and 5 · Home fit and presentation | One full-scale house that Anita can check against the drawings |
| 6. Public tour and lot links | 5 · Presentation | A bilingual tour and a link that opens the same lot on a phone or laptop |

## 1. House-to-street profiles on Calle 4

Open a lot and select **House to street**. A line on the map identifies the section being drawn. A profile below it shows distance along the driveway in metres and elevations at the carport, property line and street. A reviewer can see which elevations came from the drawings, which came from lidar, and where a measurement is still needed.

| Starting check | Lot 53 | Lot 54 |
| --- | ---: | ---: |
| Concept home's turn from frontage | 30° | 5° |
| Modelled side clearance | 1.23 m | 1.49 m |
| Estimated whole-lot cut | 4,674.6 m³ | 3,385.2 m³ |
| Usable sheet 4 grade labels | 2 | 4 |

Both driveways clear a 3.0 m lane in plan. Lot 53 also has a printed boundary length for the engineer to confirm. Keep whole-lot cut separate from the elevation change along one driveway. [Home and driveway review](aligned-home-review.md) · [Lot earthwork records](../src/data/aligned_earthwork.json) · [Lot registration review](sheet3-registration-review.md)

1. Take the section along the saved carport approach. Sample the 1 m lidar ground and the sheet 4 design surface. Locate the Calle 4 connection on sheet 5 and match its station to the street profile on sheet 7. Record the drawing revision, horizontal coordinate system and vertical reference used for each surface. The sheet 4 vertical reference still needs confirmation. [Earthwork method and elevation checks](earthwork-review.md)
2. Plot the two surfaces on labelled axes. Show a driveway slope only where the endpoint elevations and horizontal distance support it. Show a gap and a specific field question where a street or curb elevation is missing. Keep the owner's 3.5 m front allowance identified as a planning assumption.
3. Add a printable lot sheet with a north-up map, section line, profile, drawing references, and space for the actual curb and pad readings, date and reviewer.

**Acceptance.** Selecting 53 or 54 highlights the same section on the map, in the chart and in print. The displayed cut agrees with the lot record after rounding. A missing endpoint yields a question rather than a numeric slope. Once the two sheets are useful in review, extend the section generator to other streets with supported profiles and label coverage for the rest.

## 2. Electrical easements and utility service by lot

Sheet 30 gives the next layer for reviewing house and driveway placement. Begin with the easements as drawn, then use the private electrical preview to relate them to the overhead and underground systems. A proposed easement on the plan and a recorded easement are separate pieces of evidence. Attach a deed or recorded-plan reference when available. [Utility sheet registration](utility-layers.md) · [Electrical preview and coverage in PR 24](https://github.com/FLIYP-KIC/penuelas-site-planner/pull/24)

1. Trace the sheet 30 symbols using that sheet's existing survey alignment. Record the sheet feature and the basis for each width. Draw the full corridor where its edges or its width are legible. Keep a line and a width question where only the alignment can be read.
2. For a selected lot, list the mapped easements, primary and secondary electrical lines, sewer, storm drainage and potable water as applicable. Show how each was associated with the lot. A nearby main, a drawn service connection and a dated field observation each get their own description. Overlay the home and driveway on the easement so the reviewer can inspect a possible crossing.
3. Start the electrical comparison with lots 187 and 188. PR 24 traces 187 to a pedestal. The drawing trace for 188 stops before its supply endpoint. Keep this distinction for all seven unresolved endpoints. On water sheet 18, publish geometry only within the area supported by the alignment checks. Keep the 112.7 m approach shared by the two sections in its own record. [Water fit and quantities](utility-layers.md#potable-water-fit-and-quantities-sheet-18)

**Acceptance.** The easement switches independently of the electrical lines. Each pilot lot lists a source or an explicit coverage gap. A visible overlap identifies the features for review. With both pilots and the 187/188 examples checked against their sheets, carry the accepted nonfinancial fields into the separate public build under step 6.

## 3. A contractor pricing package for Phase 2

The November project estimate applies rates from the 27-home site workbook to quantities for the 151 Phase 2 homes. It gives **$2,906,703–$3,078,123**. The Phase 2 loan workbook carries **$3,095,500** for site work. The **$17,377** difference at the high estimate is before storm drainage, surplus-earth hauling and the shared water approach. Keep those sources and exclusions beside the comparison as prices change. [Phase 2 estimate and exclusions](site-estimate.md) · [Original site-rate intake](site-cost-intake.md)

**Anita's pricing handoff.** Either send the updated price sheet or quote, or identify the current file, tab and rows and say which work they cover. A short note such as “use these rates for storm excavation in Phase 2, hauling priced separately” is enough to begin. Record the source date or mark it unknown, the phase, unit, and what the rate includes. Keep the previous rate beside the selected rate so a contractor or partner can see what changed.

| First items to price | Quantity basis | Question for the bid sheet |
| --- | --- | --- |
| Storm pipe and structures | Sheet 12 assigns about 482 m of pipe, 15 inlets, one junction box and two outfall headwalls to Phase 2 | Break out pipe by diameter, structures and excavation. Flag the approximately 12 m whose diameter is unread. |
| Earthwork and hauling | The sheet 4 lot model puts Phase 2 at about 69,519 m³ net cut and Phase 1 at about 9,786 m³ net fill | Price excavation, placement, hauling and disposal with units. Evaluate reuse against timing, material suitability and compaction. Net cut alone does not establish haul quantities. |
| Shared water approach | Sheet 18 measures 112.7 m outside the western main takeoff | Show one shared amount with the tapping scope and phase allocation open until decided. |

Prepare a quantity sheet with source, unit, quantity, unit rate, inclusions and extended amount. Give contractors space to identify omissions and bundled work. Record a missing price as **unpriced**. Show the two Phase 2 storm outfalls on the bid plan and carry the detention question to the engineer. Sheet 12 routes Phase 1 runoff to the retention basin shown on the plan. [Storm drainage review](utility-layers.md#6-where-the-storm-water-goes)

**Acceptance.** Deliver a private bid sheet and a side-by-side estimate. Reproduce the published baseline, apply Anita's designated prices to the same quantities, then list quantity changes separately. Every revised amount traces to a price and a unit. Bundled excavation and shared items are counted once. Unpriced work remains visible beside the total.
