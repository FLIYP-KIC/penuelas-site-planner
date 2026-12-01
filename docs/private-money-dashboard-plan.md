# Private Money dashboard plan

Turn **Money** into a full-page view in the private Sagrado Corazón II planner. The first screen should show the financial position of both phases and give the owner a clear way to explore a change. The dashboard will use the current planning assumptions, adopted loan schedules, separate JV scenario and Phase 2 contractor bid records. Source notes and monthly tables should stay within reach of the charts.

## Page layout

1. **Full-page cover.** Keep the project name, **Back to map**, and **English / Español** visible. Replace the narrow Money sidebar with a full-width page that starts with the adopted combined loan peak and its month, plus the Phase 1 and Phase 2 peaks. Put sales, costs and projected profit in a separate **Planning economics** section whose figures follow the editable assumptions. Let users jump to the monthly schedule, scenarios and Phase 2 site work.
2. **Focused navigation.** Open the dashboard from the existing Money button and support a direct private link such as `#view=money&lang=es`. Back to map and browser Back should restore the previous camera, selected lot and map layer settings. The dashboard's phase controls select financial views. Map phase controls stay with the map. Preserve the current financial inputs and selected scenario while switching views or languages.
3. **Readable at each size.** Give the timeline room to span the desktop page, and stack cards and charts on narrow screens. Put detailed assumptions and monthly figures in expandable sections. Give each chart a short takeaway, units, source and keyboard-accessible values, with a matching table as an alternative to the chart.

## Charts and scenario comparisons

| View | Visual | Decision it supports |
| --- | --- | --- |
| Monthly funding | Show the Phase 1, Phase 2 and combined month-end loan balances as lines. Label the highest combined balance and its month. Keep the existing draws and closings chart as the monthly detail. | See when the loans overlap and which phase drives the peak. |
| Phase economics | Group sales, costs and projected profit by phase. Provide Base, Downside −10% and Upside +10% controls, plus the existing editable assumptions. Break costs into land, site work, home construction and soft costs with the source category names available in the table. | See how sales assumptions affect projected profit and margin. |
| Start and batch delays | Compare the adopted and adjusted balance lines on a common monthly axis. Show differences in peak loan, interest, repayment and closing dates. Keep affected permit milestones and their evidence status next to the timeline. | See the funding consequence of moving a start or a batch. |
| JV developer funding | Compare the chosen three-month build with the four-month proposal. Mark the month and amount of each peak, and retain batch controls and closing dates. | See the difference in timing and developer funding within the separate JV scenario. |
| Phase 2 site-work budget | Use a range chart for the planning estimate and contractor bid estimate, with a marker for the Phase 2 workbook budget. Show the $51,000 addition for storm inlets, the unpriced items and the shared water approach as a separate line outside both phase totals. | See why the bid range differs from the planning estimate and how it compares with the budget. |

## Source and calculation rules

- Use the adopted loan workbook reconciliation and monthly schedule for bank funding. Compute the combined peak from the sum of both balances **in the same month**. Put phase-block cash exposure in the assumptions area and label it as a screening measure.
- Use the existing delay and JV calculations for the charts and tables. Keep the adopted bank baseline, sales assumptions, and JV developer funding distinct. Sales scenario controls affect planning economics. The delay controls affect only their selected schedule. Show actual, historical and owner-reported milestone evidence with its existing qualifications.
- Read the site-work comparison from the source-labelled estimate and the verified contractor bid record. Keep the range where cut-and-fill rates are unresolved. Display unpriced items as unpriced and show what the estimate excludes.
- Reuse the private planner's current build and financial calculation code. Feed cards, charts, tables and any financial print view from the same result. Keep the offline HTML usable with bundled assets and preserve the public builder's separate allowlist.

## Spanish version

Add **English / Español** to the dashboard and its shared navigation. Translate controls, headings, scenario names, chart labels, dates, units, tooltips, tables, source explanations and financial print content. Use Puerto Rico Spanish and consistent USD formatting. Preserve document titles as filed and explain their purpose in the selected language. The first Spanish release covers the Money page and shared navigation.

Keep the selected phase, assumptions, delay and JV build duration when changing languages. Keep private Money link parameters to the view and language. Use the same numeric values in both languages.

## Implementation order

1. Build the full-page shell, Money link, return-to-map behavior and responsive layout around the existing calculations.
2. Add the combined funding and phase economics charts. Move the current monthly timeline into the page and connect the delay and JV comparisons to it.
3. Add the Phase 2 budget comparison and unpriced-work breakdown. Add the Spanish copy and shared formatting as the views are built.
4. Test the private build, English and Spanish layouts, scenario transitions, print view, and public release boundaries. Attach desktop and phone-width previews to the implementation PR.

## Acceptance checks

- The adopted peaks still match the source records to the cent. The cards show **$3.70M in June 2027** for Phase 1, **$6.34M in September 2027** for Phase 2, and **$9.64M in June 2027** for the combined peak. Tables expose the exact monthly values.
- A three-month Phase 2 start delay shows the same peak, interest change and closing dates as the current schedule. Changing a sales assumption updates the economics chart, profit and table together. The adopted financing figures stay anchored to their workbook scenario.
- The owner-selected JV view defaults to **three months** and **$2.52M in May 2027**. Switching to four months shows **$2.685M in June 2027**. The difference is $165,000.
- The site-work view shows the **$2.91M–$3.08M** planning estimate, **$2.96M–$3.13M** contractor bid range and **$3,095,500** workbook budget. All 14 unpriced Phase 2 lines and the separately tracked shared tap remain visible.
- Test at 1440, 1024, 768 and 375 px in both languages. Check keyboard navigation, touch, chart tables, print and the return to the same map state.
- The private build works offline. The anonymous public build and its downloads exclude financial inputs, results, bid records and the Money route.

[Financing reconciliation](financing-reconciliation.md) · [Monthly schedule and delay assumptions](monthly-schedule.md) · [Phase 2 contractor bid](bid-sheet.md) · [Public and private build boundary](sharing.md)
