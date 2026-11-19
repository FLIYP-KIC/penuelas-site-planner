# Presentation

Started November 19, 2026 for step 5 of the [roadmap](roadmap.md) (issue #9). The aim is to make the viewer easier to present to investors and partners on a laptop or projector without hiding where each figure comes from.

The owner agreed the split on November 19, 2026:

| Item | Where |
|---|---|
| 1. North-up plan view with a north arrow and scale bar | PR 16 |
| 3–4. Summary/PDF for the reviewed geometry, with step 4's financial outputs, and the Money panel at 375 px | PR 17 |
| 2. Simpler layer navigation | PR 20 groups lots, utilities and context and shows a legend for each active layer. |
| Sewer and storm run tables on narrow screens | PR 20 adds sideways scrolling and a hint when columns extend past the panel. |

## 1. North-up plan view

**Plan view** in the top bar shows the map from straight above at one scale everywhere, with north at the top. A key in the bottom right holds a north arrow and a scale bar. The bar is the longest 1, 2 or 5 × 10ⁿ m length that fits in 120 px (80 px on phones), labelled in metres and feet. It is redrawn as you zoom, so it stays true.

- **Moving around.** Drag to pan, and scroll or pinch to zoom. The map can't tilt or turn. Clicking a lot inspects it as before. Choosing a lot from the list centres the plan on it.
- **Leaving.** Aerial, Entrance, Street level and Orbit return to the 3D camera, as does pressing Plan view again. Elevation colours can be shown in plan view.
- **Saving.** Screenshot PNG and the survey-aligned Summary/PDF image, taken in plan view, include the north arrow, the scale bar and the note "North-up plan view · scale true for horizontal distances · document-based, not field verified".
- **Layout.** The key sits clear of the readout, the lot card, both panels and the Money tab's bottom bar at 320, 375, 768, 1024 and 1440 px, and in short windows such as 1024 × 560. On phones it is hidden under the full-width Money panel, which covers the map there anyway.

### Method

An orthographic camera looks straight down from 5,000 m above the orbit controls' target. Its visible height is what the 55° perspective camera sees at the target from the same distance, 2 × distance × tan 27.5°. Zooming therefore feels the same in both views, and lot numbers appear at the same zoom as before. Metres per pixel is that visible height divided by the view's height in CSS pixels.

An orthographic view draws every point straight down, so terrain height and vertical exaggeration don't move anything in plan. The scale holds across the whole view, not only at ground level.

The helpers are in `src/plan-view.js`; `src/viewer.js` switches the camera and controls.

### Source and accuracy

- **Direction.** The viewer frame (`src/data/meta.json`) is linear in longitude and latitude, with x east and z south, so up on screen is true north. Grid north in EPSG:32161, the coordinate system of the registered lots, differs by 0.094° at the site.
- **Scale.** North-south, the frame uses 110,681.14 m per degree, matching the WGS84 ellipsoid at the site's latitude. East-west, it uses 105,831.13 m per degree against the ellipsoid's 105,865.22, so east-west distances read 0.032% short: 3 cm per 100 m. This is smaller than the 5 cm registration of sheet 3 and far smaller than the 1 m imagery pixels. These figures were computed with pyproj.
- **Check against a printed dimension.** On sheet 3, lot 197 prints 13.50 × 27.00 m. Its recovered shape measures 13.515 m and 26.981 m in the plan view, under 2 cm from the print. The scale bar gives the same lengths to the millimetre.
- **What the plan shows.** It shows the same document-based geometry as the 3D view: lots from sheet 3 (March 2014) registered to the 2013 survey on sheet 2, conceptual homes, and traced streets. It is not a survey or staking plan, and nothing in it is field verified. The plan view changes no geometry, homes, earthwork or money figures.

### Tests

- `tests/plan-view.test.cjs` (18 tests) covers:
  - Scale-bar lengths and labels.
  - North-up orientation, for both the plan camera and the 3D camera the controls pan with.
  - The bar matching on-screen distances in both directions, with the key and the camera sharing one scale.
  - Height having no effect on plan position.
  - Fitting the parcel on wide and tall screens.
  - The image key.
- `tests/test_project.py` checks:
  - The 11 viewer scripts, with the helpers loaded before the viewer.
  - Plan view's pressed state.
  - That rendering and lot picking use the active camera.

## 2. Summary/PDF and step 4's financial outputs

**Summary/PDF always reports the survey-aligned review.** The older summary built from the inherited traces is retired, because its pads, cut and fill can't be regenerated. If the survey-aligned preview is off, the button switches it back on before writing the summary.

The summary now runs as follows:

1. **Plan.** A north-up plan of the whole parcel, always 1,600 × 1,000 px, with the north arrow, scale bar and "not field verified" note. It is taken from the plan camera alone, so the view on screen doesn't change. The page shows it whole; the old layout cropped the image to a 205 px strip. It shows the layers that are on in the viewer, and its caption says so.
2. **Homes, earthwork and sheet 4**, unchanged.
3. **Sanitary sewer (sheet 17).** Step 3's network summary: 48 manholes and 48 runs (2,527 m), how many printed lengths and slopes agree, and the 13 runs marked for the engineer. Labelled as the planned network drawn in February 2014, not field verified.
4. **Money.** Unchanged: the workbook loan peaks first. The phase-block figure stays a screening figure, "not a loan or equity requirement".
5. **Phase 2 site estimate (screening estimate).** From `scripts/data/site-estimate.json`:
   - The range, $2,906,703 to $3,078,123 ($19,250 to $20,385 per home), including the sewer from sheet 17 and potable water from sheet 18 at the Phase 1 site workbook rates. Right beside it: "This leaves out hauling Phase 2's surplus cut and 8 other items listed below."
   - The budget, with its source: the Phase 2 cash-flow workbook (`Cash_Flow_Projection_-_Phase_2_151_units__Dec_2026_start.xlsx`) budgets $3,095,500 for site improvements ($20,500 per lot). The summary says the two are not yet comparable like for like, because the estimate leaves those items out. It doesn't price the hauling, because no record gives a rate for it.
   - The record's own note on why it is a range.
   - Items not yet estimated, named as in the record: "Retention Pond" and "Pocetos de 4.5 (H)".
   - Other unpriced items include the 112.7 m shared potable water approach and hauling Phase 2's surplus cut.
   - Its source workbook, labelled a screening estimate, not a contractor quote, and not a loan or equity figure.
6. **Permit timing against the loan schedule.** From `scripts/data/permit-register.json`:
   - Each dated item, earliest first, with when it is needed and what no supplied document shows complete. An expiry names the document that states it. The Phase 1 PUI row reads "Expires June 22, 2027, per the Permits and endorsements summary memo of April 20, 2025; Phase 1 closings run to December 2027".
   - Every row reads "Not verified", because the register has no independently verified status. A verified entry would show its date and how it was confirmed, and the footnote would change to match. Undated open items are listed after the table.
   - The note keeps the register's distinction between what documents state, owner answers, and verified status.
7. **Accuracy and limits.** Adds what the plan can be trusted for: true north, and a scale true for horizontal distances to within 0.04%.

**Money table in the PDF.** The table shows the current Money tab inputs. Its caption identifies the Phase 1 one-pager and owner's TIPS estimate and the Phase 2 cash-flow workbook as the starting assumptions.

**Money tab.** A read-only block under the loan peaks shows the same range, what it leaves out, the budget with its source, and the labels. It has no inputs, and the Money tab's inputs and figures are unchanged.

**Building the summary.** The page is built before its window opens, and the renderer is restored in a `finally` block. A drawing failure can't leave an empty tab or a resized view.

**Money panel on phones.** At 550 px and narrower, the panel now ends 8 px above the bottom bar, whose height the viewer measures. At 375 px the bar used to cover the panel's last 21 px. Checked at 320, 375, 768, 1024 and 1440 px with no sideways scrolling.

### Tests

- `tests/summary-outputs.test.cjs` (21 tests) runs against the real site estimate, permit register and sewer network records. Expected figures are read from the records rather than typed in. It covers:
  - The range, with what it leaves out beside it.
  - The budget's source, with no like-for-like comparison.
  - The Money block having no inputs.
  - Permit rows sorted by date and worded as sentences.
  - Expiry rows citing their document.
  - Schedule ranges and month-only dates.
  - Verified entries and the footnote that follows them.
  - Escaping of register text.
  - The sewer counts and date.
  - The uncropped, captioned plan image.
  - The accuracy note.
  - The phase-block label.
- `tests/plan-view.test.cjs` adds the fixed-size framing of the summary plan.
- `tests/test_project.py` checks:
  - Summary/PDF can't fall back to the inherited summary.
  - The summary image is the fitted plan.
  - Both records are embedded from `scripts/data/`.
