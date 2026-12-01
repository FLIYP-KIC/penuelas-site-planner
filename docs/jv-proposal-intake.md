# 27-home joint venture documents

Received November 18, 2026, for later use when per-home cost and investment detail is added to the viewer. **Nothing in the viewer changes yet.** The Money tab still uses its existing Phase 1 and Phase 2 inputs.

| Document | Status | Location |
|---|---|---|
| `Penuelas_27_Homes_JV_Model.xlsx` | New | `source-docs/originals/More_Penuelas_Investment_model_and_permits/` |
| `Updated_Penuelas_27_Homes_JV_Proposal.docx` | New. Dated November 18, 2026, marked draft for discussion | Same folder |
| `CONSTRUCTION COST - SITE (1).xlsx` | Already archived; byte-identical | `inputs/`, see [site cost intake](site-cost-intake.md) |

File hashes are recorded in `scripts/data/jv-proposal-sources.json`. On November 30, 2026 the owner sent all three files again as the most up to date. They are byte-identical to the copies above, so no figure changes.

## What the proposal sets out

The Developer buys the land, funds development and construction, and carries financing. The Builder builds at open-book direct cost plus 10% overhead and puts in no capital.

| Per-home waterfall | Per home | 27 homes |
|---|---:|---:|
| Sale price | $229,000 | $6,183,000 |
| Builder price: $100,000 direct + 10% overhead | ($110,000) | ($2,970,000) |
| Developer lot credit returned | ($50,000) | ($1,350,000) |
| Closing and fees | ($10,000) | ($270,000) |
| Developer guaranteed return (50% of lot credit) | ($25,000) | ($675,000) |
| Profit pool split 50/50 | $34,000 | $918,000 |

| Result | Per home | 27 homes |
|---|---:|---:|
| Developer total, including $150,000 of lot savings | $47,556 | $1,284,000 |
| Builder total | $27,000 | $729,000 |
| Total project profit | $74,556 | $2,013,000 |

Land is $600,000 and development and fees are $600,000, or $44,444 per lot. These results come before the Developer's financing cost.

## Items to reconcile before use

**1. The model and the proposal use different build times.** The workbook's `Inputs!B27` is 3 months. The proposal says four months. Profit is the same in both, but timing is not. An independent recalculation reproduces each document at its own setting:

| Build time | Peak Developer funding | Peak month | Last closing | Profit ÷ peak |
|---|---:|---|---|---:|
| 3 months (workbook as saved) | $2,520,000 | May 2027 | October 2027 | 51% |
| 4 months (proposal) | $2,685,000 | June 2027 | November 2027 | 48% |

**Decided November 30, 2026: 3 months.** The owner chose the 3-month build, as the workbook is saved. The proposal's text (four months, $2,685,000 in June 2027) should be updated to $2,520,000 in May 2027 before it is shared again. The Money tab's JV draft opens at 3 months; see the [monthly schedule](monthly-schedule.md#the-draft-joint-venture).

**2. These terms differ from the inputs now in the viewer and from earlier proposals.** They should be treated as separate scenarios until the governing deal is confirmed. **Decided November 30, 2026: kept separate.** The JV stays a separate scenario. The bank loan model, with its $250,000 sale price, stays adopted.

| Item | JV proposal (Nov 18, 2026) | Viewer Phase 1 today |
|---|---:|---:|
| Sale price per home | $229,000 | $250,000 |
| Vertical cost per home | $100,000 direct, $110,000 with overhead | $125,000 turnkey |
| Land | $600,000 | $1,998,000 ($74,000 per home deed allocation) |
| Development and fees | $600,000 | Not itemized |
| Closing, fees or soft cost per home | $10,000 | $12,500 |

The earlier $235,000 allocation summary and the January 2026 term sheet remain separate proposals. The project instructions keep the $250,000 sale price as the approved Phase 1 assumption until the owner replaces it.

**3. The site estimate fits inside the development budget, with little room.** The site workbook totals $555,863 against $600,000 for development and fees, which leaves $44,137 for fees and anything the estimate omits. That estimate still has the open items in the [site cost intake](site-cost-intake.md), including several near-zero prices. **Decided November 30, 2026: 27 pads.** The owner confirmed 27 house pads and 27 additional-fill units, where the workbook lists 26. At the workbook's own rates the 27th adds $1,200 ($550 pad, $650 fill), which makes the site estimate $557,063 and leaves $42,937 of the $600,000. The workbook is kept as received.

## Planned use

When the per-home breakdown is built, add this waterfall as a labelled scenario beside the existing inputs. Show the source and date, keep Developer and Builder results separate, and use the monthly cash flow for peak funding rather than the viewer's phase-block peak.
