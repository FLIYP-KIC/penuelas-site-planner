# Site development cost intake

Received November 17, 2026. The owner identified this as the site estimate for the 27 remaining Phase 1 homes. The workbook was moved from Downloads into `inputs/CONSTRUCTION COST - SITE (1).xlsx`. Its bytes are preserved, with the SHA256 and cell values/formulas recorded in `scripts/data/site-cost-source.json`.

The worksheet is named `Descripcion  site`. This estimate covers site development across earthwork, streets and utilities. The workbook supplies quantities and rates but gives no estimate date, contractor approval, scope qualifications or volume basis for its per-home cut/fill price.

| Section | Source cells | Cost |
|---|---|---:|
| Insurance, materials and mobilization | G6 | $16,750 |
| Earthwork, including retention pond | G14 | $209,180 |
| Driveways, sidewalks, curbs, asphalt and ADA ramps | G21 | $100,110 |
| Water distribution | G30 | $28,041 |
| Sanitary distribution | G38 | $35,882 |
| Storm drainage | G43 | $3,400 |
| Electrical and communications | G53 | $162,500 |
| Total original contract | D54 | $555,863 |
| Site development per home (27) | D55 | $20,587.52 |

The earthwork subtotal includes Plan CES $3,380, clearing/grubbing $16,200, cut/fill $113,400, house pads $14,300, additional fill $16,900 and retention pond $45,000. The per-home benchmark for that section is $7,747.41.

**With 27 pads, as the owner confirmed on November 30, 2026.** D11 and D12 count 26 house pads and 26 additional-fill units, but the owner says both should be 27. At the workbook's own rates, the 27th pad ($550) and additional fill ($650) add $1,200. The workbook itself is an original, so it stays as typed:

| | As typed in the workbook | With 27 pads and fills |
|---|---:|---:|
| Earthwork subtotal (G14) | $209,180 | $210,380 |
| Total original contract (D54) | $555,863 | **$557,063** |
| Site development per home (D55) | $20,587.52 | $20,631.96 |

The Phase 2 [site estimate](site-estimate.md) already counts one pad and one additional fill per home (151), so its figures do not change.

## Items to reconcile before financial integration

- D11 and D12 allow for **26** pads and additional-fill units, while the project comprises 27 homes. **Resolved November 30, 2026:** the owner confirmed 27. The corrected total is above.
- F3, F23, F41 and F42 contain prices around $0.000000001. Confirm materials, tapping and storm-pipe/excavation coverage. These near-zero entries should carry an explicit scope allowance when prices are supplied.
- D9 lists 27 units with `ls` as the unit. Confirm whether this clearing allowance is per home, per lot or for another scope. Retain the original unit codes `pl` and `ml` until their intended measures are confirmed.
- D10/F10 price cut/fill at $4,200 per home. The sheet gives no associated cubic metres. A defensible $/m³ rate requires the priced volumes, haul distance, soil assumptions and compaction factors.
- Retention pond and asphalt are lump sums. Their Phase 2 allowances should follow the drawings and quantities. Confirm whether any work serves both phases and how it is allocated.
- Reconcile this estimate with the existing finished-pad and infrastructure allowances in the financial workbooks before adding costs, to avoid duplicating the same work.

## Planned Phase 2 implementation

Carry the verified line-item rates into a quantity-driven estimate for 151 homes. Use measured pad counts, clearing area, cut/fill/import/export volumes, road and sidewalk lengths, pipe lengths, structures and utility quantities. Price mobilization, CES and shared facilities by their actual scope. Record source sheet, quantity basis, unit and price confirmation alongside each row.

For an initial comparison only, scaling the **entire** Phase 1 cost by 151/27 gives $3,108,715.30. Scaling the earthwork subtotal by the same factor gives $1,169,858.52. These are proportional benchmarks with the Phase 1 quantities and exclusions carried through. They are stored here for the later financial reconciliation. The live financial model still needs the Phase 2 quantity estimate and the scope checks above.

**Started November 19, 2026.** The [Phase 2 site estimate](site-estimate.md) applies these rates to measured frontage and street lengths and one-per-home counts: $2,813,038 to $2,984,458 ($18,629 to $19,765 per home), with cut and fill from step 2's lot volumes priced per home or by volume, before storm drainage, any Phase 2 pond and hauling Phase 2's surplus cut. Traced pipe lengths from step 3 will replace its street-length scaling.
