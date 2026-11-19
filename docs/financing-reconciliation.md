# Financing reconciliation

Started November 19, 2026 for step 4 of the [roadmap](roadmap.md). It covers the two monthly loan workbooks in `inputs/`, which are byte-identical to the originals in `source-docs/originals/`. **The workbooks are not changed.**

`scripts/financing_workbooks.py` reads each workbook's monthly sheet. It rebuilds every month's interest and loan balance from the draws and closings alone, and fails if any month differs from the workbook by more than a cent. Both workbooks reproduce exactly. Results, budget variances and scenarios are recorded in `scripts/data/financing-workbooks.json`, and `tests/test_financing_workbooks.py` pins them.

## The workbooks as they stand

| | Phase 1, 27 homes (lots 181–207) | Phase 2, 151 homes (lots 1–151) |
|---|---:|---:|
| Workbook | Proposed Structure – 27 Units | Cash Flow Projection – Phase 2 |
| Total cost | $5,751,588 | $25,754,473 |
| Loan | $4,706,993 | $20,400,978 |
| Equity | $1,044,595 | $5,253,495 |
| **Loan peak** | **$3,698,527, June 2027** | **$6,470,678, September 2027** |
| First closing | July 2027 | July 2027 |
| Loan repaid | November 2027 | May 2028 |
| Sale price used | $235,000 | $275,000 average |
| Workbook profit | $503,595 | $15,412,408 |

The loan peak is the most the bank has lent at any month end. Each workbook computes profit as its final cash surplus, less equity, plus amounts held back from loan repayment:

- **Phase 1** adds back 10% retainage on each closing, which is paid out after the loan is repaid.
- **Phase 2** adds back $622,875 of 1.5% sales commissions. If those commissions are actually paid, Phase 2 profit is $14,789,533.

The viewer's Money tab headlines a "peak cash" of $24.7M. That figure comes from its phase-block model, which spends both phases' full costs before any home sells, and it is not a loan or equity requirement. The monthly peaks above are the borrowing figures. Replacing that headline is the next pull request.

## Decisions, November 19, 2026

Answered by @anita6483:

- **Phase 2's April–June 2027 site draws are intentional.** Cells J9:L9 are typed in at $235,691 a month, where the other months use the completion-percentage formula. The November 13 corrected draft, which restored the formula and gave a $6,014,123 peak, is therefore not adopted.
- **The $350,695 "site infrastructure in place" is intentional.** It is equity representing existing work already done.
- **Phase 2 land is $3,246,500** ($21,500 × 151), as in the workbook. The one-pager's $3,000,000 is superseded.

## Still open

1. **Phase 2 consultant fees.** The workbook draws $5,000 a month for 30 months, $150,000 in total, against a $75,000 budget. Either the budget should be $150,000, or the draws should be $2,500 a month, which lowers the peak to $6,447,530.
2. **Phase 2 site draws exceed the site loan budget by $400,618.50.** The front-loaded April–June draws replace three formula months, but the remaining months still draw their full share, so site improvements total $3,186,568.50 against a $2,785,950 loan allocation. If front-loading was the intent but the cost is unchanged, the later months should draw less. Otherwise the site budget and the loan need to rise. With the consultant overdraw (+$75,000) and the bank inspections underdraw (−$17,500), the workbook advances $20,859,097, which is **$458,118.50 more than its $20,400,978 loan**.
3. **The $350,695 appears in both phase workbooks.** Each workbook is consistent on its own. If it is the same existing work, a combined total for both phases should count it once ($350,695, not $701,390).
4. **The fees based on the loan peak are typed in.** A live formula would be circular, so each workbook types in a fixed amount:
   - Phase 2's bank commission is $110,250, which is 1.5% of a stale $7.35M peak. At 1.5% of its own peak it would be $96,850.
   - Phase 1's financing fee is $48,450. At 1.5% of its own peak it would be $55,590.
5. **The Phase 1 workbook still sells at $235,000.** The approved price is $250,000. At that price the June 2027 peak is unchanged, because it comes before the first closing, and the workbook's profit rises to $907,620. The workbook's costs also differ from the one-pager's: for example, $135,000 per home for construction against the one-pager's $125,000 turnkey.
6. **Smaller budget variances.** Phase 1 draws $60,680 of municipal taxes against a $50,175 loan allocation, an extra $10,505 typed into J20 and M20. Phase 2 draws $22,500 of bank inspections against a $40,000 budget.

## Scenarios

Each change is applied to the monthly model on its own and then together. Every month's interest is recalculated.

| Phase 2 | Loan peak | Month | Workbook profit | Without the commission add-back |
|---|---:|---|---:|---:|
| As saved, with the decisions above | $6,470,678 | Sep 2027 | $15,412,408 | $14,789,533 |
| Consultant fees held to budget | $6,447,530 | Sep 2027 | $15,489,904 | $14,867,029 |
| Bank commission at 1.5% of the peak | $6,456,699 | Sep 2027 | $15,427,199 | $14,804,324 |
| Both | $6,433,183 | Sep 2027 | $15,505,085 | $14,882,210 |

| Phase 1 | Loan peak | Month | Workbook profit |
|---|---:|---|---:|
| As saved | $3,698,527 | Jun 2027 | $503,595 |
| Approved $250,000 sale price | $3,698,527 | Jun 2027 | $907,620 |
| Financing fee at 1.5% of the peak | $3,705,976 | Jun 2027 | $495,879 |

## Corrections to earlier notes

- **The Phase 2 peak of $6,470,678 falls in September 2027,** not October as stated in §9 of `Sagrado-Corazon-II-Build-Handoff.html` and in the corrected draft's Review Notes. It sits in column O, the ninth month, dated 2027-09-01. The corrected draft's own peak is also in September.
- **The handoff's "consultant-only" figures** ($6,433,183 peak, $15,505,085 profit) also reset the bank commission to 1.5% of the peak. They match the "Both" row above. Changing the consultant fees alone gives $6,447,530.

## Next

- Show these monthly peaks on the Money tab in place of the phase-block headline, with their sources.
- The remaining step 4 work: permits, and the 151-home site estimate from the [site cost intake](site-cost-intake.md).
