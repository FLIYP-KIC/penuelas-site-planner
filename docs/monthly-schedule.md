# Monthly schedule: permits, construction batches and funding

Built November 26, 2026 for step 4 of the [six-step expansion plan](https://github.com/FLIYP-KIC/penuelas-site-planner/pull/25). It answers three questions month by month: what is scheduled, what evidence is still missing, and how a delay would change the funding. **Private.** It holds loan, funding and joint venture figures, so it stays out of the public build.

`scripts/monthly_schedule.py` writes `scripts/data/monthly-schedule.json`. `tests/test_monthly_schedule.py` pins the record, and `tests/schedule.test.cjs` checks the Money tab's own calculation against it. Run the script with `--check` to confirm the record is current.

| Source | Used for |
|---|---|
| The adopted loan models in `scripts/financing_workbooks.py`, with the November 12 and 19 decisions | Each month's draws, interest, closings and balances |
| `scripts/data/permit-register.json`, the document review of November 19, 2026 | Milestones, follow-ups and the two timing checks |
| `Penuelas_27_Homes_JV_Model.xlsx` and the November 18, 2026 JV proposal | The draft joint venture, as a separate scenario at the 3-month build the owner chose on November 30, 2026 |

## Each month, for each phase

Each month records the draws by cost group (land, site work, home construction, soft costs and the bank fee), the interest, the workbook's count of closings, the closing receipts and the month-end balance. Both phases reproduce the adopted month-end balances in `scripts/data/financing-workbooks.json` to the cent: 13 months for Phase 1 and 31 for Phase 2. The adopted figures don't change.

| Adopted model | Phase 1, 27 homes | Phase 2, 151 homes |
|---|---:|---:|
| Loan peak | $3,698,527, June 2027 | $6,341,621, September 2027 |
| Interest over the loan | $164,980 | $497,982 |
| Homes close | July to December 2027 (4, 4, 5, 5, 5, 4) | July 2027 to June 2029 (4 to 8 a month) |
| Last home-construction draw | October 2027 | June 2029 |
| Loan repaid | November 2027 | May 2028 |

Most owed on both loans at once: **$9,643,087 in June 2027**, as in the financing reconciliation.

## Milestones and follow-ups

Each register item becomes one milestone with its phase, planned month, what it is needed for, what must be in hand, the follow-ups, who follows up and the source document. Status is **historical** (a supplied document only), **owner-reported** (with the date of the owner's answer) or **verified** (with the date it was confirmed). Nothing has been independently verified, so no milestone has an actual date.

**Who follows up.** On November 30, 2026 the owner named the **land owner / developer** for every item. The name is in each item's `follow_up_by` entry in `scripts/data/permit-register.json`, and it shows on each milestone, on the timing checks and beside each open Phase 2 prerequisite. To hand an item to someone else, change the name there, then run `python scripts/monthly_schedule.py` and rebuild. A blank entry would show "not yet named".

| Item | Phase | Planned month | Needed for | Status |
|---|---|---|---|---|
| Development and construction permit | Both | January 2027 | Phase 1 and Phase 2 work start | Owner-reported, Nov 19, 2026 |
| Phase 1 PUI | 1 | June 2027 | Phase 1 work after the June 22, 2027 expiry | Owner-reported, Nov 19, 2026 |
| Phase 2 prerequisites (CFSE, 151-lot payment, PUI) | 2 | January 2027 | Phase 2 site work and home construction start | Owner-reported, Nov 19, 2026 |
| Phase 2 tree inventory and mitigation | 2 | January 2027 | Phase 2 clearing starts | Historical |
| Traffic study or waiver | 2 | January 2027 | Phase 2 work starts | Historical |
| Agency and municipal endorsements | Both | None in the workbooks | Service connection | Historical |
| Kahlua model in TIPS | Both | None in the workbooks | Building in TIPS | Owner-reported, Nov 19, 2026 |
| Lot registration plan | Both | July 2027 | The first homes close | Historical |
| Approved lot count | Both | None in the workbooks | Registration | Owner-reported, Nov 19, 2026 |

Every item still has open follow-ups. The script refuses to run if a register date no longer matches the adopted schedule, for example if the first closing moves and the register still says July 2027.

## Timing checks

**1. The Phase 1 PUI expires before Phase 1 work ends.** The April 20, 2025 permit summary gives June 22, 2027. The adopted Phase 1 model draws home construction through October 2027 and site work through July 2027. After June 2027 the loan still draws $795,125 for construction and $69,045 for site work, and all 27 homes close after the expiry. The draft JV, at the 3-month build the owner chose, would build the same homes through September 2027 (October 2027 at the proposal's 4 months). A PUI renewal, or written confirmation that work begun before expiry may continue, is needed.

**2. Phase 2 starts in January 2027 with five prerequisites open.** None of these is evidenced:

1. The 151-lot permit payment
2. The CFSE workers' compensation policy
3. The Phase 2 PUI
4. The Phase 2 tree inventory and mitigation
5. The traffic study, or a written waiver

That month the adopted model draws $83,579 of site work and $405,000 of home construction. The Money tab shows these follow-ups beside the planned start, so a planned start never hides an open item.

## Delaying the start of work

Phase 2 is planned to start in January 2027, and all five of its prerequisites are still open, so a later start is a realistic case. Choose **The start of work** and 1 to 6 months on the Money tab. The land closing stays in December 2026, because both workbooks buy the land then. Every later draw and closing moves the same number of months later. The loan carries the land through the wait, and only interest is added for it.

| Start delayed by | Phase's loan peak | Both loans at once | Extra interest | What else moves |
|---|---|---|---:|---|
| None (adopted) | Phase 1 $3,698,527, Jun 2027 · Phase 2 $6,341,621, Sep 2027 | $9,643,087, Jun 2027 | | |
| Phase 2, 1 month (Feb 2027) | $6,354,307, Oct 2027 (+$12,686) | $9,205,545, Jul 2027 (−$437,542) | $13,423 | Phase 2 prerequisites, tree inventory and traffic study needed by Feb 2027 |
| Phase 2, 3 months (Apr 2027) | $6,379,949, Dec 2027 (+$38,329) | $7,609,029, Sep 2027 (−$2,034,058) | $40,555 | Phase 2 closings from Oct 2027; loan repaid Aug 2028 |
| Phase 2, 6 months (Jul 2027) | $6,419,098, Mar 2028 (+$77,478) | $6,419,098, Mar 2028 | $81,978 | Phase 2 closings from Jan 2028 |
| Phase 1, 1 month (Feb 2027) | $3,704,012, Jul 2027 (+$5,485) | $9,779,993, Jul 2027 (+$136,906) | $5,682 | Phase 1 construction to Nov 2027 |
| Phase 1, 3 months (Apr 2027) | $3,715,100, Sep 2027 (+$16,573) | $10,056,721, Sep 2027 (+$413,634) | $17,168 | Phase 1 construction to Jan 2028, closings to Mar 2028 |

**In plain terms.** Each month Phase 2 waits costs about $13,500 in interest on the land, and pushes its closings and repayment back a month. It also lowers what the two loans owe at the same time, because Phase 2's heaviest borrowing no longer lands on top of Phase 1's. A later Phase 1 start does the opposite: Phase 1's peak then overlaps Phase 2's build-up, and its construction runs further past the PUI expiry.

The prerequisites move with the start, so a later start buys time on them. The development permit and the lot registration plan don't move, because the other phase still needs them in January and July 2027. In the JV draft, the land purchase stays in December 2026 and development and every batch move. Its peak funding doesn't change, only its timing.

## What a batch delay changes

Choose a batch and a delay of 1 to 6 months on the Money tab. A batch is one month's closings in the workbook. The workbooks draw home construction for the whole phase by a monthly completion percentage, not per home, so a batch is taken to draw its share of homes in every month (4 of 27 homes is 14.8% of each Phase 1 construction draw). A delay moves the batch's closings and that share of the construction draws later. The month-by-month interest and balances are then recalculated. Land, site work, soft costs and the bank fee stay in their workbook months.

| Delay | Phase's loan peak | Both loans at once | Interest | What else moves |
|---|---|---|---:|---|
| None (adopted) | Phase 1 $3,698,527, Jun 2027 · Phase 2 $6,341,621, Sep 2027 | $9,643,087, Jun 2027 | | |
| Phase 1, July 2027 batch (4 homes), 1 month | $4,087,541, Jul 2027 (+$389,014) | $10,163,521, Jul 2027 (+$520,434) | +$2,853 | First Phase 1 closing to Aug 2027; construction to Nov 2027, further past the PUI expiry |
| Phase 1, July 2027 batch, 3 months | $3,965,647, Jul 2027 | | +$8,996 | Construction to Jan 2028 |
| Phase 2, July 2027 batch (4 homes), 1 month | $7,133,932, Jul 2027 (+$792,312) | $10,382,497, Jul 2027 (+$739,410) | +$6,255 | Phase 2 construction to Jul 2029 |
| Phase 2, October 2027 batch (6 homes), 1 month | $7,674,899, Oct 2027 (+$1,333,279) | $9,615,688, Jun 2027 | +$9,125 | |
| Phase 1, December 2027 batch (4 homes), 1 month | $3,649,103, Jun 2027 (−$49,424) | | −$3,577 | Last Phase 1 closing to Jan 2028 |

**In plain terms.** Delaying an early batch raises the loan sharply. Its homes would have repaid the loan while construction draws were still large, so the loan keeps climbing a month longer. Delaying a late batch can lower the peak slightly, because its share of the early construction draws moves later, after other homes have repaid the loan. A Phase 1 delay doesn't buy time on the lot registration plan, because Phase 2's first homes still close in July 2027.

**Limits.**

- The completion-percentage share is an assumption the workbooks don't contradict, not a construction schedule. Delaying the last batch also moves some of its draws out of the first months. Read late-batch savings as optimistic.
- A delay adds no supervision, insurance or other monthly costs beyond the workbook's last month. Only interest is recalculated.
- The bank fees stay as typed, by decision, and are not recalculated on a new peak.

## The draft joint venture

The JV proposal of November 18, 2026 is a draft for discussion. On November 30, 2026 the owner decided to keep it as a separate scenario beside the bank loan model, which stays adopted with its $250,000 sale price, and chose the 3-month build. It funds the same 27 Phase 1 homes differently. The Developer funds land, development and construction draws, and the Builder puts in no capital. It is kept apart from the bank loan model, and its figures come before the Developer's own financing cost. Homes start in three batches of nine, in March, May and July 2027.

| Build time | Peak Developer funding | Last construction | Closings | Profit | Profit ÷ peak |
|---|---:|---|---|---:|---:|
| 3 months, chosen Nov 30, 2026, as the JV workbook is saved | **$2,520,000, May 2027** | Sep 2027 | Jun, Aug, Oct 2027 | $1,284,000 | 51% |
| 4 months, as the proposal states | **$2,685,000, June 2027** | Oct 2027 | Jul, Sep, Nov 2027 | $1,284,000 | 48% |

**The owner chose 3 months.** That needs **$165,000 less** at its peak than the 4-month build, and the last home closes in October 2027 rather than November. The JV workbook is already saved at 3 months and reproduces its cash flow exactly. The proposal's text still says four months and gives $2,685,000 in June 2027, so it should be updated to $2,520,000 in May 2027 before it is shared again. The Money tab's JV draft opens at 3 months, and the 4-month build stays in its menu for comparison.

A JV delay moves one batch's start, construction and closing together. At the 3-month build, delaying the March batch by one month raises the peak to $2,850,000 in June 2027 (+$330,000). Delaying the May batch by one month lowers it to $2,190,000. Delaying the July batch by one or two months leaves the peak unchanged and moves the last closing to November or December 2027.

## On the Money tab

The Schedule block sits below the loan peaks. Phase 1, Phase 2 and JV draft each show:

- A month timeline: draws as columns and the amount owed as a line on one dollar axis, with homes closing and permit follow-ups (⚑) marked below. Hovering a month shows its figures. With a delay, the delayed line is drawn in orange beside the adopted one in blue.
- A delay menu: nothing, the start of work, or one batch, by 1 to 6 months.
- What moved, in words: the start, the peak, both loans at once, interest, closings, construction end, each milestone whose needed-by month moves, and the PUI. The permit marks on the timeline move with the milestones.
- The timing checks and each milestone, with its follow-up mark visible in the closed summary line and who follows up.
- The JV draft opens at the 3-month build the owner chose. Its menu also offers the proposal's 4-month build.
- A month-by-month table, which also works as the accessible version of the chart.

The loan peaks, the bottom bar and the Summary/PDF are unchanged.

## Open

- Update the JV proposal's text to the 3-month build ($2,520,000 peak Developer funding in May 2027) before it is shared again.
- Record dated evidence in the register as it arrives. A verified entry with a date becomes the milestone's actual date.
- Confirm with the bank how a batch's construction draws are released, if it is not by the phase's completion percentage.
- After [PR 23](https://github.com/FLIYP-KIC/penuelas-site-planner/pull/23) merges, add `monthly-schedule` to its public privacy test.
