# Inputs Received — Urb. Sagrado Corazón II, Peñuelas

Date: 2026-11-12. All four kickoff inputs received from Brent and read against the MVP spec (§4).
Copies of the originals are in `inputs/`. Structured data is in `project.json`. Money loaded into `pro-forma-calculator.html` as presets.

## 1. Location ✓

- Address from the plan title sheet: **Carr. PR-132, Km. 11.0, Bo. Coto, Peñuelas, PR** — matches the "132" marker in Brent's screenshot.
- Brent's pin resolves to **18.068161, -66.730698** — north end of the existing (east/right) development street, by the unbuilt lots.
- Reference landmark confirmed on the plan and the screenshot: **Escuela Superior Josefa Vélez Bauza**, in a notch on the south side of the west land, fronting PR-132.
- Survey sheet 2 gives three NAD83 control points (converted):
  - STA.100 → 18.065091, -66.734111, elev 91.61 m
  - STA.101 → 18.064954, -66.733269, elev 90.29 m
  - STA.139 → 18.064592, -66.730977, elev 86.26 m
  These anchor the georeferencing in build step 2 — no guessing alignment.
- Surveyed mother parcel: **152,470.27 m² / 38.7926 cuerdas**.
- Still missing: **catastro (CRIM) number** — only item from §4A not supplied. Not blocking build step 1.

## 2. Lot plan ✓

- "Planos para la Construcción, Urb. Sagrado Corazón II" — 30 sheets (2014 set, doPDF 2016): survey/topography, lotification, grading, streets + profiles, stormwater + retention pond, entrance detail, PR-132 widening, sanitary, potable water, electrical.
- Lotification sheet (SI101, 1:2000) counts **215 lots, blocks A–P**:
  A 4, B 10, C 33, D 12, E 10, F 22, G 6, H 28, I 23, J 3, K 5, L 10, **M 27**, N 16, O 4, P 2.
- Typical lot 312.00 m² (≈3,358 sq ft ≈ 0.079 cuerda); range ≈300–1,374 m² in the area tables.
- Includes a FEMA FIRM flood map inset — flood flags per lot are in the plan set already.

### Count reconciliation — RESOLVED 2026-11-12 (Brent)

- **Blocks A–J sum to exactly 151** — the west/left side behind the school. Matches the Phase 2 model exactly. ✔
- East/right side (existing development) is blocks K–P = lots 152–215 (64 lots on the plan).
- **Brent: the remaining 27 are lots 181–207.** Cross-checked against the sheet 3 area table: M 181–193 (13 lots, 6,460.53 m²), O 194–197 (4, 1,405.31 m²), P 198–199 (2, 968.52 m²), N 200–207 (8, 2,502.74 m²) — **total 11,337.10 m² ≈ 2.88 cuerdas**. Brent called them "M, N, and P lots"; the plan table assigns 194–197 to Block O, and the count only reaches 27 with those 4 included, so they're in. Lots 152–180 and 208–215 are not part of this deal.

## 3. Home design ✓ — Casa Modelo Kahlua

- Plan set: 7 sheets (Sept 2021) — floor plan, elevations, sections, roof plan, structural/plumbing/electrical details.
- **Single story, 3 bed / 2 bath**: dormitorio principal + 2 dormitorios, cocina w/ island, sala/comedor, laundry, marquesina (2-car, 18'-1" × 20'-0"), storage. Flat roof, 8'-0" ceilings.
- **Footprint: 25'-3" × 54'-6" overall (7.70 m × 16.61 m)** incl. marquesina — this is the massing size for the 3D model.
- Area question: enclosed living reads ≈1,000 sq ft from the plan dims; the one-pager says 1,200 sq ft (probably counts the marquesina). Confirm which number to carry.
- Construction system per one-pager: TIPS Panel Technology.

## 4. Money ✓ — two phases, three sources each, and they don't all agree

### Phase 1 — 27 remaining units (land close Dec 2026, dirt Jan 2027, closings Jul–Dec 2027, out Dec 2027)

FEASIBILITY sheet (workbook basis — superseded on price by the one-pager, see below):
- Sale price **$235,000** → gross sales $6,345,000
- Land $600,000 ($22,222/lot) · hard costs $160,000/home (construction $135,000 + site $25,000) · soft $326,138 · financial $188,150
- **Total cost $5,434,288 → net profit $910,712** ($33,730/unit, 16.8% on cost), split 70% Developer / 30% Platinum Surfaces

Same workbook, CASH FLOW sheet: total cost $5,751,588 (site/infrastructure $917,695, incl. the $350,695 "in place"), loan $4,706,993 (81.8%), equity $1,044,595, **loan line peak ≈ $3.70M**, interest 8.5%. Its Review Notes put cash-flow profit at $503,595 and flag the feasibility gap.

One-pager (Oct 2025, Platinum Surfaces PR, $1.6M private-investor ask): sale price **$250,000**, cost $211,500/home, net $38,500/home, gross $6.75M. Different price and a different structure (developer paid $74,000/home at deed closing ≈ $2.0M total).

### Phase 2 — 151 units, blocks A–J (close Dec 2026, build Jan 2027–Jun 2029)

- Avg sale price **$275,000** → aggregate sales $41,525,000
- Land $3,246,500 ($21,500/unit) · new site improvements $3,095,500 · unit construction $15,000,000 ($99,338/unit) · site in place $350,695 · permits/engineering/admin/other ≈ $4.06M
- **Total cost $25,754,473 · loan $20,400,978 (79.2%) · equity $5,253,495 · loan line peak $6,470,678 (Oct 2027, per the workbook's own I39 — corrected 2026-11-12; the earlier ~$7.65M figure was wrong) · interest 8.5%**
- Sales − costs = $15.77M before the workbook's own flags (below).

## 5. Discrepancies flagged (from the files themselves, incl. both Review Notes tabs dated Nov 11, 2026)

1. **Phase 1 sale price — RESOLVED 2026-11-12: $250,000, one-pager basis (Brent).** The workbook's $235,000 feasibility is superseded; the calculator preset now loads the one-pager structure (sales $6,750,000, costs $5,710,500, profit $1,039,500).
2. **Phase 1 land/profit structure:** feasibility splits profit 70/30 Developer/Platinum with a $36,000 AJB consulting line; the SELLER tab shows AJB $27,000 consulting + 15% profit share. Both can't hold.
3. **Phase 2 land: $3,246,500 in the model vs $3,000,000 land price in the one-pager.**
4. **Construction cost per home: $135,000 (Phase 1) vs $99,338 (Phase 2)** for the same Kahlua model — drives Phase 2's much fatter margin (38% on sales vs 14%).
5. **$350,695 "site infrastructure in place" sits in both phases' workbooks** — double-count across phases if both close.
6. Phase 2 profit adds back the $622,875 sales commissions ("Received From Release Price") — profit ≈$14.9M, not ≈$15.5M, if commissions are actually paid out.
7. Lot counts — RESOLVED 2026-11-12: remaining 27 = lots 181–207 — see §2.
8. Kahlua area: 1,200 sq ft (one-pager) vs ≈1,000 sq ft enclosed (plan dims). Still open, cosmetic only.

None of the remaining items block build steps 1–2 (terrain + georeferenced lots).

## 6. Next (build order from the spec)

1. Terrain: clip the USGS 3DEP 1 m DEM at the parcel, satellite drape (F1).
2. Georeference the lotification sheet using STA.100/101/139 + plan geometry; digitize lot polygons w/ areas from the sheet 3 tables (F2).
3. Kahlua massing model from the dims above, placed per lot (F3).
