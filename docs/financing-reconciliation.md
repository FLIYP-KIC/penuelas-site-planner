# Financing reconciliation

Started November 19, 2026 for step 4 of the [roadmap](roadmap.md). It covers the two monthly loan workbooks in `inputs/`, which are byte-identical to the originals in `source-docs/originals/`. **The workbooks are not changed.**

`scripts/financing_workbooks.py` reads each workbook's monthly sheet. It rebuilds every month's interest and loan balance from the draws and closings alone, and fails if any month differs from the workbook by more than a cent. Both workbooks reproduce exactly. The script then applies the decisions below to produce an **adopted** model for each phase. Results, budget variances and scenarios are recorded in `scripts/data/financing-workbooks.json`, and `tests/test_financing_workbooks.py` pins them.

## Adopted figures

These apply the decisions below to each workbook's monthly schedule. Every month's interest is recalculated.

| | Phase 1, 27 homes (lots 181–207) | Phase 2, 151 homes (lots 1–151) |
|---|---:|---:|
| **Loan peak** | **$3,698,527, June 2027** | **$6,341,621, September 2027** |
| Workbook profit | $907,620 | $15,903,048 |
| Phase 2 profit without the sales-commission add-back | | $15,280,173 |

| Both phases together | |
|---|---:|
| **Most owed on both loans at once** | **$9,643,087, June 2027** ($3,698,527 + $5,944,560) |
| Equity, with the existing site work counted once | $5,947,395 |

The loan peak is the most the bank has lent at any month end. Each phase has its own loan, so the combined figure adds what is owed on each and doesn't offset one phase's surplus against the other's balance. It assumes both phases start in December 2026, as both workbooks do.

The viewer's Money tab used to headline a "peak cash" of $24.7M. That figure comes from its phase-block model, which spends both phases' full costs before any home sells, and it is not a loan or equity requirement. The Money tab, bottom bar and Summary/PDF now show the loan peaks above, read from `scripts/data/financing-workbooks.json` at build time. The phase-block figure remains in the panel, labelled as a screening estimate.

## Decisions

| Date | By | Decision |
|---|---|---|
| Nov 12, 2026 | Owner, recorded in `project.json` | Phase 1 sells at the one-pager's $250,000. The workbook still uses $235,000. |
| Nov 19, 2026 | @anita6483 | Phase 2's typed April–June 2027 site draws ($235,691 a month in J9:L9) are intentional. The site line keeps its $2,785,950 loan total, so later months draw less. |
| Nov 19, 2026 | @anita6483 | Phase 2 consultant fees stay at the $75,000 budget. The workbook draws $5,000 a month, $150,000 in all. |
| Nov 19, 2026 | @anita6483 | Phase 2 land stays at the workbook's $3,246,500 ($21,500 × 151). The one-pager's $3,000,000 is superseded. |
| Nov 19, 2026 | @anita6483 | The $350,695 "site infrastructure in place" is intentional equity for existing work. It is the same work in both workbooks, so a combined total counts it once. |
| Nov 19, 2026 | @anita6483 | The fees labelled "Loan Peak × 1.5%" stay as typed in the workbooks: Phase 2's bank commission at $110,250 and Phase 1's financing fee at $48,450. |

How the decisions are applied:

- **Site draws.** The workbook's months up to June 2027 are kept exactly, including the typed April–June draws. Every later month is multiplied by the same factor, 0.820250, so the site line totals its $2,785,950 loan allocation. As saved, it totals $3,186,568.50.
- **Consultant fees.** $2,500 a month for 30 months, $75,000 in total.
- **Phase 1 price.** $250,000, with the workbook's 1.25% commission and 10% retainage unchanged. The June 2027 peak doesn't move, because it comes before the first closing.

The November 13 corrected draft (`Cash_Flow_Projection_-_Phase_2_151_units__corrected-draft.xlsx`) is not adopted: it replaced the April–June site draws with the formula.

## The workbooks as saved

| | Phase 1 | Phase 2 |
|---|---:|---:|
| Workbook | Proposed Structure – 27 Units | Cash Flow Projection – Phase 2 |
| Total cost | $5,751,588 | $25,754,473 |
| Loan | $4,706,993 | $20,400,978 |
| Equity | $1,044,595 | $5,253,495 |
| Loan peak | $3,698,527, June 2027 | $6,470,678, September 2027 |
| Total advanced | $4,717,498 | $20,859,097 |
| First closing | July 2027 | July 2027 |
| Loan repaid | November 2027 | May 2028 |
| Sale price | $235,000 | $275,000 average |
| Workbook profit | $503,595 | $15,412,408 |

Each workbook computes profit as its final cash surplus, less equity, plus amounts held back from loan repayment:

- **Phase 1** adds back 10% retainage on each closing, which is paid out after the loan is repaid.
- **Phase 2** adds back $622,875 of 1.5% sales commissions. If those commissions are actually paid, profit is lower by that amount, as in the "without the add-back" figures.

As saved, Phase 2 advances $458,118.50 more than its loan. That is the site overdraw (+$400,618.50) and the consultant overdraw (+$75,000), less a bank inspections underdraw (−$17,500). With the decisions applied, the adopted Phase 2 model advances $20,368,457, within its loan.

## Scenarios

Each decided change on its own, then together.

| Phase 2 | Loan peak | Month | Workbook profit | Without the commission add-back |
|---|---:|---|---:|---:|
| As saved | $6,470,678 | Sep 2027 | $15,412,408 | $14,789,533 |
| Consultant fees at budget | $6,447,530 | Sep 2027 | $15,489,904 | $14,867,029 |
| Site draws at budget | $6,364,769 | Sep 2027 | $15,825,552 | $15,202,677 |
| **Adopted (both)** | **$6,341,621** | **Sep 2027** | **$15,903,048** | **$15,280,173** |
| For reference, not adopted: bank commission at 1.5% of the peak | $6,325,590 | Sep 2027 | $15,920,010 | $15,297,135 |

| Phase 1 | Loan peak | Month | Workbook profit |
|---|---:|---|---:|
| As saved | $3,698,527 | Jun 2027 | $503,595 |
| **Adopted ($250,000 sale price)** | **$3,698,527** | **Jun 2027** | **$907,620** |
| For reference, not adopted: financing fee at 1.5% of the peak | $3,705,976 | Jun 2027 | $899,904 |

## Cost, sale and profit per home

Added November 19, 2026 at the owner's request, for the lot card: click a lot to see its phase's cost lines, sale price and profit per home. `scripts/home_economics.py` writes `scripts/data/home-economics.json`, and `tests/test_home_economics.py` pins it.

- **Method.** The cost lines come from the adopted monthly models' equity contributions, loan draws and interest. For Phase 1, the script scales construction equity and draws to the owner's $100,000 TIPS build estimate and recalculates interest month by month. Each phase's costs are shared equally among its homes.

- **Reconciliation.** The Phase 1 workbook alternative and the Phase 2 figures reproduce their adopted workbook profits to the cent. The rounded cost lines add up to the displayed totals.

| Per home | Phase 1 (lots 181–207) | Phase 2 (lots 1–151) |
|---|---:|---:|
| Construction basis | Owner's TIPS build estimate (Nov 19, 2026) | Adopted Phase 2 loan workbook |
| Sale price | $250,000 | $275,000 |
| Real estate commission | −$3,125 (1.25%) | not deducted (added back) |
| Land and site | $56,211 | $44,322 |
| Home construction | $100,000 | $99,338 |
| Soft costs | $13,811 | $21,845 |
| Financing (including interest) | $6,827 ($4,700 interest) | $4,177 ($3,298 interest) |
| **Total cost** | **$176,849** | **$169,682** |
| **Profit** | **$70,026 (28.0% of the price)** | **$105,318 (38.3%)** |

- **Phase 1 financing.** At the owner's TIPS estimate, the modeled loan peaks at $3,042,444. TIPS approval is still being sought. The bank's loan model uses the workbook's $135,000 build budget. That alternative gives $213,259 cost and $33,616 profit per home (13.4%), with an adopted loan peak of $3,698,527.
- **Equal shares.** Every home in a phase gets the same figures, because the workbooks don't price lots individually. Lot-to-lot differences, such as each lot's earthwork, aren't separated.
- **Money tab prices.** The lot card notes when the Money tab's scenario price differs from the adopted one, and uses the sale price shown in the card.

## Still open

1. **Phase 2 bank inspections** draw $750 a month, $22,500 in all, against a $40,000 budget.
2. **Phase 1 municipal taxes** draw $60,680 against a $50,175 loan allocation, an extra $10,505 typed into J20 and M20.
3. **Construction cost per home differs between sources.** The Phase 1 workbook has $135,000, the one-pager $125,000 turnkey, the JV proposal $100,000 direct plus 10% overhead, and the Phase 2 workbook $99,338. On November 19 the owner gave $100,000 per home as the TIPS build estimate, and the Money tab's Phase 1 vertical cost now uses it in place of the one-pager's $125,000. TIPS approval is still being sought (see [permit readiness](permit-readiness.md)). The workbooks are unchanged and still carry their own figures.
4. **Phase 2 marketing** is budgeted at $100,000 ($662 a home), but the workbook neither draws it from the loan nor funds it from equity. The workbook's profit therefore leaves it out.

The fees labelled "Loan Peak × 1.5%" were open until November 19. Phase 2's bank commission ($110,250) is 1.5% of a stale $7.35M peak, and Phase 1's financing fee ($48,450) is below 1.5% of its peak. Both stay as typed, by decision. The 1.5% versions remain in the scenario tables for reference.

## Corrections to earlier notes

- **The Phase 2 peak of $6,470,678 falls in September 2027,** not October as stated in §9 of `Sagrado-Corazon-II-Build-Handoff.html` and in the corrected draft's Review Notes. It sits in column O, the ninth month, dated 2027-09-01. The corrected draft's own peak is also in September.
- **The handoff's "consultant-only" figures** ($6,433,183 peak, $15,505,085 profit) also reset the bank commission to 1.5% of the peak. The script reproduces them exactly with both changes. Changing the consultant fees alone gives $6,447,530.

## Next

- The remaining step 4 work: permits, and the 151-home site estimate from the [site cost intake](site-cost-intake.md).
- The [monthly schedule](monthly-schedule.md) shows these adopted models month by month, with permit milestones, batch delays and the draft 27-home JV as a separate scenario.
