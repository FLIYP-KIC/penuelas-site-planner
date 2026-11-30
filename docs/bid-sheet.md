# Phase 2 contractor bid sheet

Prepared November 26, 2026 for expansion step 3, "A contractor pricing package for Phase 2" ([six-step plan](expansion-plan.md#3-a-contractor-pricing-package-for-phase-2)). **Private.** It holds pricing, so none of it belongs in the public build.

The bid sheet takes the [Phase 2 site estimate](site-estimate.md) apart line by line, so the team that builds the site work can price the same work. Anita has said the owner's own team will be that contractor, so no outside quotes are expected. It adds the work the estimate left out (storm drainage, hauling Phase 2's surplus earth and the shared water approach) as quantities from the drawings. Every line shows where its quantity and its rate came from. Work nobody has priced yet says **unpriced** and stays listed beside the total.

`scripts/bid_sheet.py` writes four files. `tests/test_bid_sheet.py` pins them.

| File | What it is |
|---|---|
| `scripts/data/bid-sheet.csv` | The side-by-side sheet. Each line has its quantity and source, the previous rate beside the selected rate, inclusions, the amount, and blank columns for the contractor's prices. Opens in Excel. |
| `scripts/data/bid-form.csv` | The pricing sheet for the owner's team: the same lines, without the workbook's rates or amounts. |
| `docs/bid-plan.svg` | The bid plan: Phase 2's storm drainage, its two outfalls and the questions for the engineer. |
| `scripts/data/bid-sheet.json` | The full record, including totals, changes and the storm takeoff. |

Prices Anita designates go in `scripts/data/bid-prices.json`, each with its source.

## Anita's answers, November 30, 2026

| Question | Her answer | What it means here |
|---|---|---|
| Which prices should the bid sheet use? | The 27-home site workbook, sent again unchanged | Its rates price two items the published estimate left out (below). |
| Should row 10's $4,200 per home close the cut-and-fill range? | "Keep the range as an estimate" | **The range stays: $634,200 to $805,620.** Neither end is designated. |
| The workbook prices 26 house pads and 26 additional fills for 27 homes. Which is right? | "27" | Recorded in the [site cost intake](site-cost-intake.md): Phase 1 becomes $557,063. **Phase 2 doesn't change**, because it already counts one pad and one fill per home. |
| Who will price the site work? | "We would be the contractor" | The owner's own team builds and prices it. **No outside quotes are coming**, so the unpriced lines wait on the team's prices. |

Anita confirmed that the **27-home site workbook is the current price source**. The copy she sent is byte-identical to `inputs/CONSTRUCTION COST - SITE (1).xlsx`, so it brings no new prices. The bid sheet now uses its rates in two places the published estimate had left out:

| Line | Work | Workbook row | Rate | Quantity | Amount |
|---|---|---|---:|---:|---:|
| W40 | Storm inlets | 40, "Pocetos de 4.5 (H)" | $3,400 each | 15 | $51,000.00 |
| WS-1 | Shared approach main | 24, 4-inch pipe and copper | $35 per m | 112.73 m | $3,945.55 |
| WS-2 | Detectable tape | 29 | $1 per m | 112.73 m | $112.73 |
| WS-3 | Trench excavation | 28 | $70 per m³ | 42.6 m³ | $2,982.00 |

Each is recorded with its row and cell. The source date is "unknown" because the workbook is undated. It was received November 17, 2026 and confirmed current on November 30. The rates were quoted for **Phase 1**, the 27 remaining homes, and the workbook states no scope qualifications. Two caveats travel with them:

- **Inlets.** The workbook prices a "4.5 (H)" inlet without saying 4.5 of what. Phase 2's 15 inlets are 0.51 to 2.10 m deep from top to invert, so the rate may not fit them all.
- **Shared main.** The $35 rate includes copper service pipe. No lots front the approach, so it may not need any.

**Still unpriced, because the workbook has no usable rate:**
- Storm pipe and storm trench (rows 41 and 42 are about $0), the junction box and the outfall headwalls.
- Hauling for reuse, hauling off site and disposal.
- The 4-inch tap (row 23 is about $0), materials (row 3) and demobilization (row 5).

These wait on the owner's team. The pond (W13) stays "not estimated" until the engineer answers. **Cut and fill stays a range by Anita's decision**, so the total stays a range too.

## Result

**The published estimate is reproduced to the cent: $2,906,703 to $3,078,123.** With the inlets added, the **bid sheet is $2,957,703 to $3,129,123**, or $19,587 to $20,723 per home. That is +$51,000 of quantity change (the inlets are new work in the estimate) and no price change.

Against the Phase 2 workbook's **$3,095,500**, the high end is now **$33,623 over** and the low end **$137,797 under**. That is before storm pipe, the junction box and headwalls, hauling, any pond and the tap, so the unpriced work would add to the total.

| Section | Published estimate | Bid sheet now | Price changes | Quantity changes | Unpriced lines |
|---|---:|---:|---:|---:|---|
| Insurance and mobilization | $47,750 | $47,750 | $0 | $0 | Materials, demobilization |
| Earthwork | $909,380 to $1,080,800 | $909,380 to $1,080,800 | $0 | $0 | Hauling for reuse, hauling off site, disposal, detention pond |
| Streets, sidewalks and curbs | $569,579 | $569,579 | $0 | $0 | |
| Water | $201,359 | $201,359 | $0 | $0 | |
| Sanitary sewer | $265,882 | $265,882 | $0 | $0 | |
| Storm drainage | not estimated | $51,000 | $0 | +$51,000 | 8 lines: junction box, headwalls, pipe in 5 sizes, trench |
| Electrical and communications | $912,754 | $912,754 | $0 | $0 | |
| **Phase 2 total** | **$2,906,703 to $3,078,123** | **$2,957,703 to $3,129,123** | **$0** | **+$51,000** | **14 lines** |
| Shared water approach, outside both phases | not estimated | $7,040 | | | The tap |

**Price changes** are new rates on work the published estimate already priced, at its quantities. **Quantity changes** are work added to the estimate or a revised quantity. Every changed amount is the line's quantity times its rate, in the line's unit.

## Pricing the rest: the owner's team

The owner's team will build the site work, so its own prices fill the unpriced lines. `scripts/data/bid-form.csv` is the team's pricing sheet. It lists every line with its quantity, unit and quantity source, without the workbook's rates. It has columns for the team's rate, what the rate includes, any line it already covers, and work left out. The team can price any line, including one that now uses a workbook rate. A short note is enough, for example "storm pipe at these rates per metre, trench included; hauling priced separately".

**For each price, record:**
- The source date, or "unknown".
- The phase it was quoted for.
- The unit.
- What it includes, for example whether a pipe price covers the trench.

House construction prices go in the separate per-home model (`scripts/home_economics.py`, see the [per-home reconciliation](financing-reconciliation.md#cost-sale-and-profit-per-home)), not in this site sheet.

Each price becomes one entry in the `prices` list of `scripts/data/bid-prices.json`. The W40 entry there is a worked example. This template has a blank for the rate:

```
{"line": "W41-36in", "rate": <rate per metre from the source>, "unit": "ml",
 "source": "The team's price sheet: file, tab and rows", "source_date": "unknown",
 "phase": "Phase 2", "inclusions": "Supply and lay; trench and backfill included",
 "includes": ["W42"]}
```

The script refuses a price with no source, a zero rate, a date that isn't YYYY-MM-DD or "unknown", or a unit that doesn't match the line. It also refuses a line that isn't on the sheet. `includes` names other lines the price already covers, so that work is counted once. A revised quantity goes in `quantity_revisions` with its own source and date, and is reported as a quantity change.

## Storm drainage from sheet 12

Sheet 12 (SI402, February 2014, revised 20/02/16) assigns these to Phase 2. They are everything that drains to the two outfalls nearest Phase 2's lots. The lengths are drawn centre to centre, as read in [utility layers](utility-layers.md#5-the-storm-drainage-network-from-sheet-12). None is field verified.

| Line | Work | Quantity |
|---|---|---:|
| W40 | Inlets (pocetos), at the workbook's $3,400 each: $51,000 | 15 |
| ST-1 | Junction box, Registro "A" | 1 |
| ST-2 | Outfall headwalls | 2 |
| W41-18in | 18-inch pipe, ADS N-12 or equal | 24.32 m |
| W41-24in | 24-inch pipe | 124.50 m |
| W41-30in | 30-inch pipe | 68.17 m |
| W41-36in | 36-inch pipe | 253.00 m |
| W41-unread | Pipe whose size label is unread | 11.96 m |
| W42 | Storm trench, in the workbook's unit (metres of pipe) | 481.95 m |

- **About 12 m has no size.** Two short links have no diameter read: Poceto 7A to 7 (6.01 m) and Registro "A" to Poceto 13 (5.95 m).
- **Printed lengths differ on two runs.** Poceto 18 to 19 prints 31.58 m but is drawn 27.45 m. Poceto 15 to 16 prints 67.10 m against 68.17 m drawn.
- **Inlet depth.** The depth from the top to the printed invert runs from 0.51 m to 2.10 m. The workbook's inlet rate, now used for W40, is for one "4.5 (H)" inlet.
- **The trench is a separate line, W42.** If a pipe price includes trenching and backfill, record it with `"includes": ["W42"]` so the trench is not paid twice.

**The two Phase 2 outfalls** are on the [bid plan](bid-plan.svg). Neither reaches the retention basin, which takes only Phase 1's line.

| Outfall | Where | Drains | Lots nearest | Sheet 11 catchment (by eye) |
|---|---|---|---:|---:|
| West, below Poceto 13 | A headwall at PR-132, south-west of block A, 572 m from the basin | 8 inlets and Registro "A", 290 m of pipe | 113 | 10.15 acres |
| Centre, below Poceto 19 | A headwall east of the entrance road, 336 m from the basin | 7 inlets, 192 m of pipe | 38 | 11.26 acres |

**Questions for the engineer.** The pond line (W13) stays "not estimated" until these are answered:

1. Do Phase 2's two outfalls need detention? Their catchments total 21.4 acres, against 9.40 acres for the basin, and no second pond is drawn.
2. What size are the two links whose label is unread (about 12 m)?
3. Which Registro "A" inverts are right? On sheet 12 they rise 0.90 m toward the outfall, and sheet 13 prints different ones.
4. Is the run from Poceto 18 to 19 31.58 m (printed) or 27.45 m (drawn)?
5. Where does the centre outfall's water go? Sheet 12 doesn't show it.

## Earthwork and hauling

Step 2's lot earthwork gives Phase 2 **85,174.5 m³ of cut and 15,655.9 m³ of fill**, which is **69,518.6 m³ more cut than fill**. That surplus is not a haul quantity, so the haul lines have no quantity:

- It covers the lots only. Street and common-area earthwork is not measured.
- It is in place. Hauled earth swells, and compacted fill shrinks. No factor is on hand for either.
- Some of it may be reusable. Phase 1's lots need about 9,786 m³ more fill than cut, if the timing and the material suit.

The earthwork section therefore asks for:

| Line | Work | Quantity |
|---|---|---|
| W10-m3 | Lot cut and fill, one price per m³ of cut plus fill | 100,830.4 m³ |
| EW-1 and EW-2 | Or itemized: excavate lot cut, and place and compact lot fill | 85,174.5 and 15,655.9 m³ |
| EW-3 | Haul surplus cut for reuse on the site | Contractor to state, with distance and bank or loose volume |
| EW-4 | Haul surplus cut off the site | Contractor to state, as for EW-3 |
| EW-5 | Disposal or tipping charge | Contractor to state |

**Cut and fill is counted once.** The published range keeps row 10 at $4,200 per home ($634,200, the low end) and at $7.99 per m³ moved ($805,620, the high end). On November 30 Anita decided to keep that range as the estimate. If the team later prices one of them, that price replaces both ends and the range closes. If EW-1 and EW-2 are both priced, they replace row 10 at both ends. Pricing W10-home and W10-m3 together is refused.

## Shared water approach

Sheet 18 measures **112.7 m** of 4-inch main from the west/east tee to the PR-132 connection, outside the western main takeoff. Both sections use it, so it is listed once, under "Water: shared approach", and kept out of both phase totals. Its phase allocation is open. At the workbook rates it comes to **$7,040.28** before the tap: $3,945.55 for the main, $112.73 for the tape and $2,982.00 for the trench.

The 4-inch tap at PR-132 (workbook row 23) moves here from Phase 2, because the tap is on this approach. The tapping scope is open too. Phase 1's workbook also lists a tap at about $0, so make sure the tap is priced once when the allocation is decided. The trench quantity (42.6 m³) uses the workbook's 99 m³ per 262 m of main, a benchmark.

## Rules the sheet follows

- **The published estimate is the baseline.** Its lines keep their quantity, rate and amount to the cent. The previous rate is the published one, so it stays beside any new rate.
- **Rates come only from a source.** A line with no designated price shows **unpriced**. A workbook rate the published estimate didn't use is shown as the previous rate, marked "not used in the published estimate". It is never selected automatically, only when Anita designates it, as she did for W40 and the shared approach.
- **Price changes and quantity changes are separate.** The Phase 2 total is the published total, plus the price changes, plus the quantity changes. The script stops if they don't add up.
- **Bundled and shared work is counted once.** That covers `includes`, the cut-and-fill alternatives and the shared approach.
- **Whole dollars round half up**, as the viewer's `dollars()` does.

## Regenerate and check

```sh
PYTHONUTF8=1 .venv/Scripts/python.exe scripts/bid_sheet.py           # after editing bid-prices.json
PYTHONUTF8=1 .venv/Scripts/python.exe scripts/bid_sheet.py --check   # fails if any of the four files is stale
PYTHONUTF8=1 .venv/Scripts/python.exe -m unittest tests.test_bid_sheet -v
```

Use `.venv/bin/python` outside Windows. The bid sheet reads the saved site estimate, so after a change to the estimate, run `scripts/site_estimate.py` first.
