# Phase 2 site estimate

Prepared November 19, 2026 for step 4 of the [roadmap](roadmap.md). It prices site development for the 151 Phase 2 homes. **Rates** come from the 27-home site workbook described in the [site cost intake](site-cost-intake.md). **Quantities** come from the plan recovered in step 1, from step 2's lot earthwork, from step 3's sewer and potable water takeoffs, or are one per home. `scripts/site_estimate.py` writes the line-by-line result to `scripts/data/site-estimate.json`, and `tests/test_site_estimate.py` pins it. This is not a contractor quote.

## Result

| | Phase 2 estimate | Phase 2 workbook budget |
|---|---:|---:|
| Total | **$2,906,703 to $3,078,123** | $3,095,500 |
| Per home | **$19,250 to $20,385** | $20,500 |

The range comes from cut and fill alone, priced per home at the low end and by volume at the high end. No source prices cut and fill separately, so neither end is confirmed. See [cut and fill](#cut-and-fill-from-step-2s-volumes).

**Left out** because they can't be priced from what is on hand:
- Storm drainage. Sheet 12 is now read, but its quantities are not priced here (see open item 2).
- Any Phase 2 retention pond. None is drawn.
- The 112.7 m shared water approach from the PS102 connection toward PR-132.
- Items the Phase 1 workbook prices at about $0: materials, demobilization, the water tapping, and the storm pipe and its excavation.
- Hauling Phase 2's surplus earth: its lots have about 69,500 m³ more cut than fill, and Phase 1 has no line for hauling.

The workbook's **$20,500 per lot** is within 0.5% of Phase 1's **$20,587.52 per home** (0.6% of the $20,631.96 with the 27th pad the owner confirmed on November 30), so the Phase 2 budget appears to carry the Phase 1 figure across rather than come from Phase 2 quantities. The estimate leaves **$17,377 to $188,797** of that budget for the remaining work, including storm drainage, hauling and the shared water approach. The documents on hand can't show whether that is enough.

| Section | Phase 1 (27 homes) | Phase 2 estimate (151 homes) |
|---|---:|---:|
| Insurance and mobilization | $16,750 | $47,750 |
| Earthwork | $209,180 | $909,380 to $1,080,800 |
| Streets, sidewalks and curbs | $100,110 | $569,579 |
| Water | $28,041 | $201,358.50 |
| Sanitary sewer | $35,882 | $265,882 |
| Storm drainage | $3,400 | not estimated |
| Electrical and communications | $162,500 | $912,754 |
| **Total** | **$555,863** | **$2,906,703 to $3,078,123** |

## How each quantity was found

Each workbook line keeps its Phase 1 rate. Its Phase 2 quantity comes from one of these bases. Amounts and shares are at the high end of the range, with cut and fill priced by volume:

| Basis | Lines | Phase 2 amount | Share |
|---|---|---:|---:|
| **Measured** | Sidewalks and curbs by lot frontage. ADA ramps, light poles and utility trenching by street length. Sewer quantities from sheet 17. Water main, tape and hydrants from sheet 18. Cut and fill by step 2's lot volumes. | $1,441,275 | 47% |
| **One per home** | Insurance, clearing, pads, driveways, electrical and communication hookups. Transformers at Phase 1's 3 per 27 homes, rounded up to 17. | $1,155,200 | 38% |
| **Benchmark** | Additional fill at Phase 1's per-home price. Asphalt scaled by street length. Water fittings, restraints and excavation at the Phase 1 quantity per metre of main. Mobilization and the erosion-control plan once each. | $481,647 | 16% |

The biggest benchmark is now **asphalt at $260,176**, which needs a paving area from the street design.

### Cut and fill from step 2's volumes

Phase 1 prices cut and fill at $4,200 per home, $113,400 in all, with no volumes. Step 2's [earthwork review](earthwork-review.md) measures the earth each lot moves to reach the engineer's sheet 4 grades.

| | Cut m³ | Fill m³ | Moved (cut + fill) m³ | Fill minus cut m³ |
|---|---:|---:|---:|---:|
| Phase 1, 27 lots | 2,203 | 11,990 | 14,193 | +9,786 |
| Phase 2, 151 lots | 85,175 | 15,656 | 100,830 | −69,519 |

Spreading Phase 1's $113,400 over the 14,193 m³ its lots move gives **$7.99 per m³**. Phase 2's 100,830 m³ at that rate is **$805,620**. At Phase 1's $4,200 per home it is **$634,200**. **The estimate carries both, as a range from $634,200 to $805,620**, because neither price fits Phase 2 with confidence:

- **The two phases need opposite work.** Phase 1's lots are 84% fill by volume, and Phase 2's are 84% cut. Fill usually needs material and compaction, and cut needs excavation and hauling, so a price per m³ from a filling job may not suit a cutting job.
- **The workbook has one line for both.** Pricing cut and fill separately needs a contractor rate for each, and none is on hand.
- **The range is not a bound.** It lies between the two prices on hand. The real cost could fall outside it, and hauling Phase 2's surplus cut is priced by neither.

`scripts/data/site-estimate.json` records both prices on the cut and fill line (`phase2_cost_range`) and the range for the whole estimate (`phase2_range`).


- **What the volumes cover.** Lots only. Streets, the pond, common areas, walls, slopes, topsoil and rock are excluded, and the volumes are in place, with no allowance for swell.
- **Surplus cut.** Phase 2's surplus could cover Phase 1's fill, but hauling the rest is not priced.
- **Additional fill** stays at Phase 1's per-home price, to stay cautious, even though Phase 2's lots have more cut than fill overall.
- **The datum.** The earthwork review shows that a 0.15 m datum change moves the site's net cut by about 10,000 m³.

## Measurements

| | Phase 1 | Phase 2 | Ratio |
|---|---:|---:|---:|
| Lots | 27 | 151 | 5.59 |
| Street centreline within 15 m of the lots | 328.9 m | 1,901.6 m | 5.78 |
| Lot frontage, lot boundary within 8 m of a centreline | 595.9 m | 3,348.8 m | 5.62 |
| Traced sewer routes within 20 m of the lots, as a check | 316.6 m | 1,891.5 m | 5.97 |
| Sheet 17 sewer runs serving the phase | 356.4 m, 8 manholes | 1,799.6 m, 33 manholes | 5.05 |

- **Sidewalks and curbs.** Phase 1's measured frontage is 1,955 ft against the workbook's 1,872 ft, 4% higher because the measure also picks up the first metres of side lot lines. Phase 2 is scaled by the frontage ratio, so that bias cancels: 10,520 ft.
- **Potable water.** The [sheet 18 takeoff](utility-layers.md#potable-water-fit-and-quantities-sheet-18) uses PS102 at its printed scale. It gives **1,781.9 m of 4-inch main and 11 hydrants** for lots 1–151. At the Phase 1 site workbook rates this costs **$201,358.50**, up from $162,928 using street-length scaling (1,515 m and 6 hydrants).
  - Pipe and detectable tape follow the main length. The pipe rate ($35/m) bundles 4-inch pipe and 1/2-inch copper service pipe. Each drawn west-side hydrant uses the $2,479 hydrant and valve assembly rate.
  - Mechanical-joint fittings, thrust blocks and excavation keep the workbook quantities per metre of its 262 m of main (8 in the workbook’s `ml` unit, 3 each, and 99 m³). The fitting unit still needs confirmation.
  - The 112.7 m approach from the PR-132 connection serves both sections and is listed separately, pending a decision on phase allocation. The workbook carries the tapping rate at about $0.
- **Sewer.** Rows 32–37 take the network read from sheet 17 (see [utility layers](utility-layers.md)). A run serves the phase whose lots lie within 20 m of most of it, and of at least a quarter of it, so no run is counted twice.
  - Phase 2's outlet run toward PR-132 (37 m) connects only to Phase 2's runs and counts for Phase 2.
  - The east trunk to PR-132 (7 runs, 371 m) also carries the 37 east-section lots outside the deal, so it is kept apart.
  - The 12.7 m unlabelled link is counted, to stay cautious.
  - Pipe and detectable tape follow run length, and manholes the count: **1,800 m and 33 manholes**. Excavation, misc parts and air vents keep the workbook's amount per metre of its 262 m of pipe (181 m³, 24 parts and 1 vent), because the workbook gives no other basis for them.
  - **Calibration.** Sheet 17 draws 356 m and 8 manholes past Phase 1's lots, against the workbook's 262 m and 4. The workbook therefore prices only part of what the drawing shows there. Phase 1's streets also serve east-section lots outside the deal, which may explain part of the gap. Phase 2's west section has no lots outside the deal, so its drawn runs are used in full.
- **Ramps and light poles** are scaled by street length and rounded up.

## Open items

1. **Earthwork.** Cut and fill now use step 2's lot volumes. Still open:
   - A contractor rate for cut and one for fill. These would replace the range.
   - Street and common-area earthwork, hauling Phase 2's surplus cut, and whether Phase 2 needs any imported fill.
   - The sheet 4 datum and the stacked-pair question. When the engineer answers, regenerate the earthwork and then this estimate, in the order given under [Reproduce](earthwork-review.md#reproduce) in the earthwork review.
2. **Storm drainage and retention.** The stormwater sheet is now read (see [utility layers](utility-layers.md#6-where-the-storm-water-goes)).
   - **Phase 2 does not drain to the retention basin.** Its streets drain to two outfalls of their own, one at PR-132 and one east of the entrance road. Only the line that takes Phase 1's runoff reaches the basin.
   - **No second pond is drawn.** The catchments draining to Phase 2's outfalls total 21.4 acres on sheet 11, against 9.40 acres for the basin. Whether those outfalls need detention is for the engineer; the drawings do not say.
   - **Phase 2's quantities from sheet 12:** 15 inlets, a junction box, 2 outfall headwalls and 482 m of pipe (24 m of 18-inch, 124.5 m of 24-inch, 68 m of 30-inch, 253 m of 36-inch and 12 m of unread size). Pipe is ADS N-12 or equivalent, per the notes on sheet 14.
   - **Phase 1's workbook prices one inlet** and carries the pipe and its excavation at about $0. The line into the basin has 6 inlets and 212 m of pipe, but it drains the whole 64-lot east section, so Phase 1's share is not settled.
3. **Traced pipe lengths.** Measurements now come from sheets 17 and 18 (see [Measurements](#measurements)). Still open:
   - Phase allocation for the 112.7 m shared water approach and pricing for the tapping.
   - Phase 1's sewer budget: the workbook prices 262 m and 4 manholes, but sheet 17 draws 356 m and 8 past its lots, plus the 371 m east trunk it shares with the rest of the east section.
4. **The Phase 1 workbook's open items** from the site cost intake carry over:
   - 26 pads priced for 27 homes. **Resolved November 30, 2026:** the owner confirmed 27. At the workbook's own rates, Phase 1's site total is $557,063, against the $555,863 typed (see the [site cost intake](site-cost-intake.md)). This estimate already uses one pad and one additional fill per Phase 2 home, so it does not change.
   - Near-zero prices.
   - Unconfirmed unit codes. M.J. pieces, for example, are listed in `ml` at $1,000 each.
5. **Contractor pricing.** None of the rates has been confirmed for Phase 2's scope, timing or location. The [Phase 2 bid sheet](bid-sheet.md) reproduces this estimate line by line, adds the storm drainage, hauling and shared water quantities left out here, and applies prices Anita designates with their source and date.
