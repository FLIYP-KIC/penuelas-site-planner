# Six-step expansion plan for Sagrado Corazón II

November 21, 2026 · Proposed work for the 178-home Peñuelas viewer

Start on Calle 4. An engineer looking at lots 53 and 54 should be able to trace a route from the carport to the street, see how much ground the grading plan moves, and identify the measurements that would resolve a question. Use those same two lots to review the utility overlay and the first detailed Kahlua model. The first deliverable is a private map view and a one-page lot review that can go to a site meeting.

Anita endorsed the lot profiles and utility work, can supply updated pricing or identify the applicable existing source, and can develop the house in Blender or Unreal. Pricing and the house model can start alongside the pilot. The six numbers below refer to this expansion. The original roadmap and its division of work still identify who maintains each part of the project. [Original roadmap](roadmap.md) · [Agreed work split](https://github.com/FLIYP-KIC/penuelas-site-planner/issues/10) · [Original viewer specification](../mvp-spec-3d-site-plan-tool.md)

| Expansion step | Extends original roadmap step | First result to review |
| --- | --- | --- |
| [1. House-to-street profiles](#1-house-to-street-profiles-on-calle-4) | 2 · Home placement and grading | Two Calle 4 lot sheets with ground, pad and driveway in side view |
| [2. Easements and utilities by lot](#2-electrical-easements-and-utility-service-by-lot) | 3 · Infrastructure | Sheet 30 over the pilot lots and a service record with drawing references |
| [3. Phase 2 contractor pricing](#3-a-contractor-pricing-package-for-phase-2) | 3 and 4 · Quantities and costs | A bid sheet and a comparison using prices Anita selects |
| [4. Permits, batches and funding](#4-permits-construction-batches-and-monthly-funding) | 4 · Permit and financing evidence | A monthly private schedule showing what a delay changes |
| [5. Detailed Kahlua home](#5-a-detailed-kahlua-home-from-blender-or-unreal) | 2 and 5 · Home fit and presentation | One full-scale house that Anita can check against the drawings |
| [6. Public tour and lot links](#6-a-bilingual-public-tour-and-direct-lot-links) | 5 · Presentation | A bilingual tour and a link that opens the same lot on a phone or laptop |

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

**Acceptance.** Selecting 53 or 54 highlights the same section on the map, in the chart and in print. The displayed cut agrees with the lot record after rounding. If the curb elevation is missing, the slope field reads “Street elevation needed” and links to the relevant sheet. Once the two sheets are useful in review, extend the section generator to other streets with supported profiles and label coverage for the rest.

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

Prepare a quantity sheet with source, unit, quantity, unit rate, inclusions and extended amount. Give contractors space to identify omissions and bundled work. Record a missing price as **unpriced**. When an update covers house construction, record it in the separate per-home model. [Per-home reconciliation](financing-reconciliation.md)

Show the two Phase 2 storm outfalls on the bid plan and carry the detention question to the engineer. Sheet 12 routes Phase 1 runoff to the retention basin shown on the plan. [Storm drainage review](utility-layers.md#6-where-the-storm-water-goes)

**Acceptance.** Deliver a private bid sheet and a side-by-side estimate. Reproduce the published baseline, apply Anita's designated prices to the same quantities, then list quantity changes separately. Every revised amount traces to a price and a unit. Bundled excavation and shared items are counted once. Unpriced work remains visible beside the total.

## 4. Permits, construction batches and monthly funding

Build a private calendar that answers “What is scheduled this month, what evidence are we waiting for, and how would a delay affect funding?” Start from the reconciled monthly workbooks and the existing permit register. Keep the adopted bank model and the draft joint venture in separate scenarios. [Financing reconciliation](financing-reconciliation.md) · [Permit readiness](permit-readiness.md)

1. Give each milestone a phase or batch, planned month, prerequisite, person following up, and supporting document. Record actual dates only with their source. Where the workbook gives a count of starts or closings, show that count. Individual homes can be assigned when the team identifies the lots in a batch.
2. Test the calendar against two real timing questions. The April 2025 permit memo gives June 22, 2027 as the Phase 1 incidental permit expiry, while the workbook schedules construction through October. The Phase 2 workbook schedules a January 2027 start. Its evidence list includes the 151-lot permit payment, workers’ compensation policy, incidental permit, tree inventory/mitigation and traffic study or written waiver. Keep historical statements, owner reports and dated verification distinguishable. [Historical permit memo](../source-docs/permit-summary.pdf) · [Engineer’s letter](../source-docs/engineer-letter.pdf)
3. Start with the original monthly draws and closings. Add a scenario that shifts one batch by a month and recalculates the affected draws, closing receipts, interest and remaining balance. Show when the bank loan peaks, when developer funding peaks in the JV case, and which milestone moved. Keep the adopted baseline available for comparison.

**Acceptance.** At the adopted settings each phase reproduces its reconciled month-end loan balances to the cent. As a separate check, the draft 27-home JV uses three batches of nine. The workbook’s three-month build gives peak developer funding of **$2,520,000 in May 2027**. The proposal’s four-month build gives **$2,685,000 in June 2027**, a **$165,000** difference in that scenario. An outstanding permit has a visible follow-up even when the calendar shows a planned start. [JV sources and timing reconciliation](jv-proposal-intake.md)

## 5. A detailed Kahlua home from Blender or Unreal

**November 27, 2026.** The private planner now places the Kahlua exterior on all 178 lots. The editable Blender model includes the three-bedroom floor plan and a roof-off scene. Remaining drawing and field checks are tracked in the [Kahlua model review](kahlua-model.md).

Anita can start modelling one house while the Calle 4 work proceeds. The first useful review is a front view and an overhead view of that house on a real lot. The native Blender or Unreal project can stay with the model author. The viewer needs a lightweight export it can place repeatedly.

**Drawing basis.** Both archived Kahlua PDFs contain six pages with title blocks numbered **2 through 7**. Start with the visible floor plan, elevations and roof dimensions. Note which revision you used and identify sheet 1 if it becomes available. Record enclosed floor area, covered carport area and gross area separately. The model approval describes reinforced concrete and block. Identify a TIPS version as proposed while its approval is outstanding. [Kahlua drawings](../inputs/Plano_-_Casa_Modelo_Kahlua.pdf) · [February 2023 drawing file](../source-docs/originals/Penuelas_plans/PLANO%20-%202023.02.08%20MODELO%20KAHLUA%20ACTUALIZADO.pdf) · [Model approval](../source-docs/kahlua-approval.pdf)

| Handoff from Anita or the model author | How to use it |
| --- | --- |
| An initial exterior with the entrance, roof overhang, carport slab and columns, doors and windows | Check silhouette and frontage early. Use the floor plan to orient the entry and carport before spending time on finish materials. |
| One self-contained GLB with compact materials and any textures embedded | Import the same asset from either authoring tool. Include one known drawing dimension in metres for checking export scale. |
| A marked front view and plan view showing the carport side, floor level and model origin | Align the floor plane and reference point with the saved placement. In the viewer’s local frame the carport faces toward negative Z before the lot rotation is applied. |
| The drawing revision, measured outside width and length including overhangs, and any assumed finishes | Compare the export with the current **8.14 × 17.04 m** placement envelope. Resolve dimensional differences against the drawings before repeating the asset across the site. |

**Integration order.** Use a simple first export to check scale and orientation on a Phase 1 lot and on the turned home on lot 53. Add exterior finishes and a floor-plan view for the selected home. Use shared geometry and materials for the wider aerial view. If the source justifies a changed envelope, rerun placement, driveway and earthwork checks for affected lots. Keep the model’s display height distinct from the design pad value in the lot profile. [Home placement method](aligned-home-review.md) · [Blender GLB export](https://docs.blender.org/manual/en/latest/addons/scene_gltf2.html) · [Unreal GLB export](https://dev.epicgames.com/documentation/en-us/unreal-engine/exporting-unreal-engine-content-to-gltf)

**Acceptance.** Anita can compare the floor plan, front elevation and street-level view of the same house. A known length measures correctly in the browser, the carport faces the saved driveway, and the 30° rotation applies once on lot 53. Check all 178 placements, phase filters and the Homes switch. Record GLB size, time to first usable view and frame rate during the same orbit on a laptop and a phone, comparing each device with its current viewer baseline. Use the lightweight model for distant houses if the detailed version slows navigation.

## 6. A bilingual public tour and direct lot links

**December 1 integration handoff.** The private deliverables for steps 1–5 cover the 178 house-to-street profiles, lot utility and easement evidence, Phase 2 bid sheet, monthly schedule with the owner's November decisions, and drawing-scale Kahlua model. Open items include contractor rates, curb and utility measurements, permit evidence, drawing questions and physical device checks. [Bid sheet](bid-sheet.md) · [Utility evidence](lot-utility-evidence.md) · [Monthly schedule](monthly-schedule.md) · [Kahlua validation](kahlua-validation.md)

**Delivery order for Step 6**

1. Review the public baseline in [PR #23](https://github.com/FLIYP-KIC/penuelas-site-planner/pull/23) against the integrated private data. Agree which lot fields, utility evidence and Kahlua exterior assets can ship. Preserve drawing and field uncertainty in the public descriptions. Use the existing public builder and its explicit field list.
2. Implement **Share this lot** and **Español / English**. Start with lot 53. A link such as `#lot=53&lang=es` should select the house, frame it and open its card in Spanish. Keep the same lot on language change, reload and browser navigation. Give an invalid lot link a map and lot chooser.
3. Create three camera stops at the PR-132 entrance, the 27 Phase 1 homes and the 151 Phase 2 lots. Add a drainage toggle for the Phase 1 basin and the two Phase 2 outfalls. Translate tour text, legends, evidence qualifiers and the printable lot summary. Include site photos when the owner provides dated images cleared for public use. A flood overlay is a later addition with its own map sources.
4. Test the release package and the signed-out experience. Inspect HTML, embedded data, models, downloads and print output for private bid prices, funding and JV records, permit documents, source drawings and invite data. Verify the restricted viewer and its documents still require an authorized sign-in. Check both languages at 1440, 1024, 768 and 375 px and on an actual phone and laptop. Capture a shared lot opening, the tour, and the printed summary. Prepare the reviewed package for the existing public address.

A visitor should be able to send someone a specific lot, open it in English or Spanish, and understand where it sits in the development. Build on the existing public site's camera, layer controls and printable summary. Review the physical features in the private viewer first, then bring approved material to the same public address. [Public viewer](https://sagrado-corazon-ii.ablazefrost7.chatgpt.site) · [Public build and sharing plan in PR 23](https://github.com/FLIYP-KIC/penuelas-site-planner/pull/23)

1. Add **Share this lot** and a language selector. Use the lot number in the link so it survives a new build. For example, a proposed link ending in `#lot=53&lang=es` would open lot 53 with Spanish labels. Preserve the selection when switching languages. An unknown lot should offer the site map and a way to choose another.
2. Create three short tour stops. Start at the PR-132 entrance, show where the 27 Phase 1 homes fit, then cross to the 151 Phase 2 lots. Add a drainage stop or toggle showing the Phase 1 route to the basin and the two Phase 2 outfalls. Translate the legends, evidence qualifiers and print captions along with the controls. [Drainage evidence](utility-layers.md#6-where-the-storm-water-goes)
3. Add dated, owner-approved site photos where available, with a location and view direction. A later flood-screening overlay should identify the effective flood map and the advisory elevation map separately, with agency, map date, coverage and legend. Distinguish mapped information from a site-specific determination. [Puerto Rico Planning Board flood maps](https://portaldeinundacion.jp.pr.gov/mapas.html)

**Acceptance.** A signed-out visitor can follow a shared lot link, switch languages, reopen the tour and print a nonfinancial summary. Test that the public HTML, data, downloadable assets and print output contain only approved fields. Costs, profits, funding scenarios, bids, private source drawings and invite lists belong in the restricted workflow. Check private sign-in and test the public links at 1440, 1024, 768 and 375 px.

## First handoffs and review order

| When | Handoff | Review decision |
| --- | --- | --- |
| Start now | Assemble the Calle 4 profiles and the two one-page lot sheets. Review the sheet 30 symbols against those lots. | Are the section line, elevations and possible crossings clear enough to use at a site meeting? |
| Alongside the pilot | Anita can name the governing price source or share an update, and start the Kahlua exterior in her preferred tool. | Which items can be priced now? Does the first model export match the agreed dimensions and frontage? |
| After the pilot review | Expand supported utility associations and profiles. Compare contractor quantities and rates. Build the private monthly schedule from the adopted records. | Which discrepancies require a field measurement, a revised quote or a dated permit document? |
| After private review of each feature | Bring the approved geography, home model and bilingual content to the existing public site in reviewable PRs. | Can a visitor open and understand the same lot in either language, with only public material in the download? |

For each build, put the source revision, checked examples, unresolved questions and preview link in its PR. Use the project checks for the data or viewer affected. For layout changes, inspect all four agreed widths. Record engineer or field answers with the lot, sheet, date and measurement so a later revision can reproduce the decision.
