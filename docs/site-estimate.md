# Phase 2 site estimate

Prepared November 19, 2026 for step 4 of the [roadmap](roadmap.md). It prices site development for the 151 Phase 2 homes. **Rates** come from the 27-home site workbook described in the [site cost intake](site-cost-intake.md). **Quantities** come from the plan recovered in step 1, or are one per home. `scripts/site_estimate.py` writes the line-by-line result to `scripts/data/site-estimate.json`, and `tests/test_site_estimate.py` pins it. This is not a contractor quote.

## Result

| | Phase 2 estimate | Phase 2 workbook budget |
|---|---:|---:|
| Total | **$2,813,038** | $3,095,500 |
| Per home | **$18,629** | $20,500 |

**Left out** because they can't be priced from what is on hand:
- Storm drainage.
- Any Phase 2 retention pond.
- Items the Phase 1 workbook prices at about $0: materials, demobilization, the water tapping, and the storm pipe and its excavation.

The workbook's **$20,500 per lot** is within 0.5% of Phase 1's **$20,587.52 per home**, so the Phase 2 budget appears to carry the Phase 1 figure across rather than come from Phase 2 quantities. The estimate leaves **$282,462** of that budget for storm drainage, any Phase 2 pond and the unpriced items. The documents on hand can't show whether that is enough.

| Section | Phase 1 (27 homes) | Phase 2 estimate (151 homes) |
|---|---:|---:|
| Insurance and mobilization | $16,750 | $47,750 |
| Earthwork | $209,180 | $909,380 |
| Streets, sidewalks and curbs | $100,110 | $569,579 |
| Water | $28,041 | $162,928 |
| Sanitary sewer | $35,882 | $210,648 |
| Storm drainage | $3,400 | not estimated |
| Electrical and communications | $162,500 | $912,754 |
| **Total** | **$555,863** | **$2,813,038** |

## How each quantity was found

Each workbook line keeps its Phase 1 rate. Its Phase 2 quantity comes from one of these bases:

| Basis | Lines | Phase 2 amount | Share |
|---|---|---:|---:|
| **Measured** on the recovered plan | Sidewalks and curbs by lot frontage. Water and sewer pipe, fittings, excavation, manholes, hydrants, ADA ramps, light poles and utility trenching by street length. | $651,932 | 23% |
| **One per home** | Insurance, clearing, pads, driveways, electrical and communication hookups. Transformers at Phase 1's 3 per 27 homes, rounded up to 17. | $1,155,200 | 41% |
| **Benchmark** | Cut and fill and additional fill at Phase 1's per-home price, with no volumes. Asphalt as Phase 1's lump sum scaled by street length. Mobilization and the erosion-control plan once each. | $1,005,906 | 36% |

The biggest benchmark is **cut and fill: $634,200**, which is $4,200 per home with no cubic metres behind it. Step 2's grading will supply the volumes. Asphalt at $260,176 needs a paving area from the street design.

## Measurements

| | Phase 1 | Phase 2 | Ratio |
|---|---:|---:|---:|
| Lots | 27 | 151 | 5.59 |
| Street centreline within 15 m of the lots | 328.9 m | 1,901.6 m | 5.78 |
| Lot frontage, lot boundary within 8 m of a centreline | 595.9 m | 3,348.8 m | 5.62 |
| Traced sewer routes within 20 m of the lots, as a check | 316.6 m | 1,891.5 m | 5.97 |

- **Sidewalks and curbs.** Phase 1's measured frontage is 1,955 ft against the workbook's 1,872 ft, 4% higher because the measure also picks up the first metres of side lot lines. Phase 2 is scaled by the frontage ratio, so that bias cancels: 10,520 ft.
- **Pipe.** Phase 1's water and sewer pipe are each 262 m against 328.9 m of street. Scaling by street length gives Phase 2 1,515 m of each. This assumes Phase 2 needs pipe along the same share of its streets.
- **Counted items** (manholes, hydrants, ramps, light poles) are scaled the same way and rounded up. The water and sewer drawings govern the real counts.

## Open items

1. **Earthwork volumes.** They replace the per-home cut and fill and additional fill prices once step 2 rebuilds the grading.
2. **Storm drainage and retention.** Phase 1 prices one inlet and carries the storm pipe at about $0. The one retention basin on the plan lies beside Phase 1, 18 m from its lots and 188 m from Phase 2's. The stormwater sheet decides whether Phase 2 needs its own.
3. **Traced pipe lengths.** Step 3 replaces street-length scaling with measured water and sewer routes and counts from the drawings.
4. **The Phase 1 workbook's open items** from the site cost intake carry over:
   - 26 pads priced for 27 homes. Phase 2 uses one per home.
   - Near-zero prices.
   - Unconfirmed unit codes. M.J. pieces, for example, are listed in `ml` at $1,000 each.
5. **Contractor pricing.** None of the rates has been confirmed for Phase 2's scope, timing or location.
