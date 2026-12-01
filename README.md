# Peñuelas Site Planner

Private planning workspace for Urb. Sagrado Corazón II, Peñuelas, Puerto Rico: **178 proposed homes**, comprising 27 remaining east-side lots (181–207) and 151 west-side lots (1–151).

We are building an interactive 3D site and development planning tool that brings together terrain, lots, planned streets, utility routes, original drawing sheets, permit evidence and editable development economics. Its purpose is to make the project easier to understand, compare scenarios and identify decisions that need better evidence.

## Build and run

The viewer build uses Python's standard library; it requires no npm install or network downloads.

```sh
python3 scripts/build.py
python3 -m http.server 8765 --bind 127.0.0.1 --directory dist
```

Open http://127.0.0.1:8765/. The output is a self-contained HTML viewer plus three linked permit PDFs. Keep the generated `dist/source-docs/` directory alongside `dist/index.html` when sharing the build privately. Generated files are ignored by Git.

To view the preserved baseline directly, serve the repository root and open `/terrain-step13.html`.

## What is in this repository

- `src/index.html`, `src/styles.css`, `src/viewer.js`, `src/review.js`, `src/registered-preview.js`: editable viewer source. The HTML and JavaScript contain build tokens, so run the build before opening them.
- `src/outline.js`, `src/interaction.js`, `src/loans.js`: small helpers with no browser dependencies (outline geometry, click-versus-drag, lot-number visibility, Money tab loan figures). They are unit-tested in Node.
- `src/data/`: extracted viewer data; `src/build-manifest.json` maps source and binary assets into the standalone build.
- `assets/embedded/`, `vendor/`: extracted imagery, terrain data and the original bundled Three.js/OrbitControls, with their existing license notices.
- `terrain-step1.html` through `terrain-step13.html`: preserved implementation history from Muse and continuation work.
- `project.json`, `lots-*.json`, `survey-boundary.json`, `infrastructure-review.json`: inherited project data and traced infrastructure evidence. Changes must be synchronized with the viewer data; validation checks compare lots, parcel coordinates and infrastructure.
- `inputs/`, `source-docs/`: original drawings, financial workbooks and permit evidence. These contain private project information.
- `scripts/`, `tests/`, `.github/workflows/`: portable build, geometry audit and automated checks.
- `docs/`: review, decision records and continuation plans.
- `build-notes/`: historical continuation scripts. These refer to the earlier workspace; use `scripts/` for the portable workflow.

## Validate and audit

Python 3.12 and Node 22 are used in CI. Only the geometry audit and the sheet extraction need extra Python packages. The extraction reads the drawing PDF with PyMuPDF, which is AGPL-licensed; it is used here as a private analysis tool and is not part of the viewer build.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-audit.txt
.venv/bin/python scripts/build.py
.venv/bin/python -m unittest discover -s tests -p 'test_*.py' -v
node tests/validate-viewer.cjs
node --test tests/*.test.cjs
.venv/bin/python scripts/audit_geometry.py
.venv/bin/python scripts/extract_sheet_lots.py
.venv/bin/python scripts/identify_sheet_lots.py
.venv/bin/python scripts/register_sheet_lots.py
.venv/bin/python scripts/financing_workbooks.py --check
.venv/bin/python scripts/site_estimate.py --check
.venv/bin/python scripts/monthly_schedule.py --check
```

The audit writes `reports/geometry/audit.json`, `repair-queue.csv`, `homes-outside-lot.csv` and `lots-review.geojson`. Besides lot areas, overlaps and parcel containment, it compares each modeled home with its own lot, measures how much traced street centerline runs inside lots, and totals drawn against plan area per phase. It does not change boundaries. The current baseline contains known geometry problems; tests record these counts so changes require review. A successful check means the recorded baseline is reproducible, not that the lots are survey-accurate.

`extract_sheet_lots.py` recovers candidate lot shapes from the vector linework of the lotification sheet and writes `reports/sheet3/candidate-shapes.geojson` and `summary.json`. The shapes are in sheet coordinates, with no lot numbers and no ground position, and nothing in the inherited lot files changes. It currently recovers 188 lot-sized shapes, 145 of which match a deal-lot plan-table area within 1%. That count ignores which lot is which.

The source migration was verified byte-identical to preserved Step 13 at commit `75a65d6`. The viewer has changed intentionally since then, so `python3 scripts/build.py --verify-baseline` now reports a difference; it is kept only for checking that historical commit.

Layout, map interaction and rendering are not covered by the automated checks. They are verified by hand in a browser at 1440, 1024, 768 and 375 px wide; record what was checked in each PR.

## Accuracy and next work

The page now opens with **Survey-aligned preview**: 178 lots recovered from the engineer's lotification sheet and registered to documented survey corners. All 178 are within 1% of their printed area and none overlap. Lot 197 uses its printed dimensions (361.87 m²). The area table prints 351.87 m², so the engineer should confirm which is intended. In Overview, **Plan overlay** shows the March 2014 sheet 3 drawing over the aligned map, with an opacity slider. **Homes** toggles concept Kahlua placements on these lots and opens on by default. **Summary / PDF** reports the recovered lots, home placement, driveway access, earthwork to the engineer's grades and accuracy limits. The original layout also retains the older plan image and its own Summary/PDF.

The seven-point fit is checked against 49 held-out survey corners: 4.6 cm RMS **document agreement, not field accuracy**. No field check is available. Seven southern corners remain unlocated on the lotification sheet. Printed dimensions are read directly from the sheet: 609 of 623 labelled straight lot edges match within 15 cm, every edge that differs has a recorded explanation, and three lots (33, 53, 189) have printed lengths for the engineer to confirm. Streets run midway between the printed lot frontages. Sewer traces remain approximate. See [the registration review](docs/sheet3-registration-review.md) for provenance and remaining checks.

The inherited-geometry audit finds **43 lots needing review**, including 28 with area differences above 20%, 21 overlapping pairs and one lot extending outside the modeled parcel. Those groups overlap. Plan areas and coordinates are inherited and need independent verification. See the [prioritized geometry review](docs/geometry-repair-queue.md).

The audit also reports disagreements between layers: 24 of 178 modeled homes extend beyond their own lot, 29% of the traced street centerline runs through lot polygons, and Phase 1 lots are drawn 21% smaller in total than their plan-table areas. These show that the layers disagree, not which one is wrong. The measurements and their limits are in [the roadmap](docs/roadmap.md#findings-from-the-november-16-2026-review).

Streets are approximate traces. In the survey-aligned view, the sewer and storm drainage networks are read from sheets 17 and 12 and drawn at the surface. Road widths and buried pipe elevations are not modeled. Water and electrical drawings are available in the sheet reader but their networks are not yet traced. Permit summaries distinguish historical documents from open requirements; they do not establish current authorization. The Money tab's loan peaks come from both monthly loan workbooks, rebuilt month by month by `scripts/financing_workbooks.py` (see the [financing reconciliation](docs/financing-reconciliation.md)). Its phase-block cash exposure is a screening figure, not a borrowing requirement.

The next implementation sequence is documented in [the roadmap](docs/roadmap.md). The [Step 13 review](docs/Step-13-review-and-next-steps.md) contains the detailed source review and limitations.

## Development workflow

Keep `main` as the baseline. Work in a descriptive branch, commit related changes, and open a PR with the problem, behavior change, validation and remaining uncertainty. Preserve original sources and record provenance for derived geometry. PRs remain open for review until merging is requested. Do not enable public hosting or change repository visibility without explicit direction.

Initial baseline imported November 16, 2026. No public license is granted to project documents. Embedded third-party code retains its original license notices.

## Initial PR 4 follow-up: identify the recovered lots

Run `.venv/bin/python scripts/identify_sheet_lots.py` to decode the circled lot numbers directly from the sheet's vector glyphs and associate them with candidate shapes. The script writes `reports/sheet3-identified/lot-identification.svg` (a self-contained, zoomable comparison with the original drawing), `lot-identification.csv`, and `identified-lots.sheet.json`.

The initial conservative pass decodes all 215 circled labels; 139 of the 178 deal lots have a one-to-one candidate, including 136 within 1% of the inherited table area. Lots 182, 183 and 197 need area review; another 39 deal lots have no recovered closed candidate. Two faces contain multiple labels and 14 have none, so they are left unassigned. See [the identification review](docs/sheet3-identification-review.md).

These outputs use local PDF points, **not geographic coordinates**. Use the SVG for visual comparison. Do not load the sheet JSON or legacy candidate GeoJSON as longitude/latitude, or use these candidates as corrected viewer boundaries before ground registration and dimensional checks.

## Current PR 5 continuation: recover and register all project lots

Run `.venv/bin/python scripts/register_sheet_lots.py` for reproducible review outputs under `reports/registered/`: `registration-review.json`, `registered-lots.geojson` (longitude/latitude, EPSG:4326) and `recovered-lots.svg` (source-sheet coordinates and nominal-scale areas). This second pass retains short edges, follows two explicitly reviewed curved frontages, and joins only documented consecutive parcel corners. It resolves all 178 project lots.

To deliberately refresh the separate checked-in preview after reviewing the outputs:

```sh
.venv/bin/python scripts/register_sheet_lots.py --viewer-data src/data/registered_candidates.json
python3 scripts/build.py
```

Tests fail if checked-in preview data differ from the current source/configuration/scripts, allowing only a 1e-10 absolute tolerance for numeric roundoff across platforms. The generator stops on changed source documents, ambiguous project labels, excessive registration residuals, invalid polygons or material lot overlaps. Source files and inherited home/earthwork data remain preserved.

The checked-in aligned overlay can be refreshed with `.venv/bin/python scripts/render_aligned_plan.py`. CI runs the same script with `--check` to verify the source and texture provenance. The offline viewer build still uses the Python standard library.

The active [remaining work order and Muse crosswalk](docs/roadmap.md#remaining-work-order) tracks geometry, home/grading, infrastructure, permits/financing and presentation. The [site-cost intake](docs/site-cost-intake.md) records the newly received 27-home site-development estimate and the planned quantity-based Phase 2 costing.

The aligned home overlay uses the drawing-based Kahlua exterior from the [editable Blender model](models/kahlua/kahlua.blend). Its overall envelope is 10.3124 × 16.6116 m including the entrance projection, compared with the earlier 8.14 × 17.04 m massing rectangle. All 178 actual outlines fit their recovered lots with no overlaps; saved positions and rotations are unchanged. The owner's 3.5 m front allowance needs review on lots 9, 52, 181, 183 and 192. The 3.0 m driveway screen clears 175 homes and flags lots 34, 53 and 54. Ten outlines cross mapped down-guy easements. Amber marks review, not approval. Select a lot for Front, Overhead, Street and Floor plan, including the Blender interior cutaway. See the [model and drawing notes](docs/kahlua-model.md), [paired views and validation](docs/kahlua-validation.md), and [earthwork review](docs/earthwork-review.md). The [earlier massing review](docs/aligned-home-review.md) remains as placement history.
