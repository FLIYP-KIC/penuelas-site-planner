# Sagrado Corazón II — plan, geometry and infrastructure review
November 16, 2026

## Delivered
Step 13 extends the recovered Step 12 viewer. Steps 1–12 and the original project JSON/lot files remain unchanged. The running entry point is http://127.0.0.1:8765/terrain-step13.html; terrain-step13.html also opens locally. Keep source-docs alongside the HTML for the three permit-document links. All 30 drawing-sheet previews are embedded and work without a server.

- Fixed polygon fill triangulation, including the old four-corner terrain-height indexing error. Both concave and multi-vertex outlines now use their actual polygon vertices.
- Added approximate traces of Avenida Valdivieso and Calles 1–12, including neighborhood loops and cul-de-sac approaches. The ribbons are schematic route indicators, not surveyed pavement or right-of-way widths.
- Added an optional sanitary-sewer route layer traced from PDF page 17. It is projected onto the terrain for orientation; it does not represent buried pipe elevations, complete service laterals, verified manholes, diameters, flow or hydraulic capacity.
- Added optional park, play-area and retention-basin outlines.
- Added all 30 original drawing sheets with a sheet selector and fit/full-resolution/150% zoom. Water, stormwater, electrical and easement sheets are available here; these have NOT been converted into separate 3D networks.
- Added lot selection/focus, plan-versus-drawn area cards, an area-discrepancy color layer, and an audit of all 178 lot polygons.
- Added a permits/readiness register with source documents, historical dates and missing completion evidence.
- Reduced clutter: decorative cars, trees, floating phase labels, control markers and home massing start hidden; lot numbers are optional; selected lot stays labeled; panels can collapse; financial totals appear in the Money context; vertical exaggeration starts at 1×; top-down view is available.

## Accuracy finding
28 of 178 existing polygons differ from their stated plan-table areas by more than 20%. The audit recomputes area from geographic polygon vertices transformed to EPSG:32161. It does not simply trust the previous area_drawn_m2 field.

Example: lot 187 has a table area of 760.29 m² and current polygon area of 268.54 m², a -64.7% difference. This is a boundary-tracing problem, not a rounding problem.

The map now exposes this difference, but the geographic lot boundaries themselves have NOT been corrected. Stretching each polygon to match its area would not establish location and could create overlaps, fill road corridors or cross the parcel boundary. The current cut/fill and house placements remain tied to the inherited approximations.

The new infrastructure registration is an approximate affine fit from five visually identified lot centers on page 3 to the existing viewer polygons. Internal residual RMS is 5.31 m; this measures fit to existing traces, not independent ground accuracy. Sewer page 17 was aligned to page 3 with a visually estimated translation. Source pages remain available separately at their original proportions so the schematics can be checked.

The PDF has usable vector artwork, but labels and linework are largely outlines rather than searchable text. An exploratory extraction of enclosed shapes produced incomplete/merged regions; these candidates were not applied. Existing source-registration notes also contain uncertainty and must not substitute for independent horizontal control. Agreement between DEM and survey elevations alone does not validate horizontal alignment.

## Plan coverage
| PDF pages | Content | Viewer treatment |
|---|---|---|
| 1–3 | Title/location, survey, lotification | Original sheets; source for geometry review |
| 4 | Grading and retaining-wall detail | Original sheet; no engineered surface model yet |
| 5–10 | Streets, profiles, intersections | Approximate route ribbons plus all source sheets |
| 11–14 | Catchments, storm drainage, profiles/details | Original sheets; drainage network still to digitize |
| 15–16 | Entrance, PR-132 widening and details | Original sheets; not a complete roadway construction model |
| 17 | Sanitary distribution PS101 | Approximate route layer plus original sheet |
| 18 | Potable-water distribution PS102 | Original sheet; separate 3D water network pending |
| 19–24 | Sewer profiles, manholes, water details | Original sheets; invert/depth data not transcribed |
| 25–30 | Electrical notes, primary/secondary, details/easements | Original sheets; individual 3D utilities/easements pending |

## Permit review
Sources copied unmodified into source-docs: April 20, 2025 summary, February 7, 2025 engineer letter, and Kahlua model approval 2021-APS-003847.

The register distinguishes documentary statements from current verified status. It does not declare the project ready to start construction.

- The engineer letter reports development permit 2013-210390-PCU-38703 and lists CFSE payment, the Phase 2 permit payment and Phase 2 PUI application as prerequisites.
- The summary reports June 22, 2027 as Phase 1 PUI expiry; the underlying issued permit and subsequent changes have not been verified here.
- Phase 2 tree inventory was not commissioned according to the summary. A traffic-study waiver was anticipated, not supplied as an issued waiver.
- Water, electrical, telecom and municipal endorsements are historical statements in the summary; current capacity and installation are not demonstrated by drawn lines.
- The Kahlua document expressly states that model-plan approval is not permission to begin construction. It lists 1,462 sf gross/occupancy area and reinforced concrete/block construction. The proposed TIPS design and the marketing/enclosed/carport area definitions still need reconciliation.
- Deal scope is 27 lots (181–207) plus 151 west lots. The summary's separate statement of 248 approved lots still requires reconciliation to the actual approval record.

## Recommended next accuracy work
1. Obtain PENUELES.DWG or the current engineer-issued lotification CAD/survey deliverable, including coordinate system, units, revision and reference controls. CAD still requires validation; it is not automatically ground truth.
2. Use at least three well-distributed independent horizontal control points across east, west and north; record residuals and check additional points not used in fitting. Existing owner pins are approximate and should not be treated as exact stakes.
3. Rebuild the 28 flagged boundaries first, using shared edges, curved street frontages and printed bearings/dimensions. Check closure, area, overlap, parcel containment and reserved corridors. Do not force clipped polygons to match a table area.
4. Validate house footprints against the corrected lot/buildable envelopes, then recompute pad placement and cut/fill. Existing earthwork estimates should not silently survive geometry changes.
5. Digitize street edges/rights-of-way separately from centerlines; model curves and design profiles. Connect sewer manholes using printed invert elevations, sizes and slopes, rather than draping buried pipes on the surface.
6. Digitize stormwater outfalls/catchments and the retention basin, potable water, and electrical easements as separate sourced layers. Track plan revision and installation status per feature.

## Further readability improvements
- Add scale-dependent labels and hover street names after geometry is validated; avoid showing all 178 labels at once.
- Add a comparison mode with synchronized plan/terrain views and visible control residuals.
- Offer focused presets: Site overview, Lot review, Infrastructure, Construction readiness, Finance.
- Use a dedicated muted plan background for infrastructure work and imagery for field context.
- Add orthographic north-up plan mode and a calibrated scale bar. Current top-down mode still uses the existing perspective camera.
- Persist view/layer choices per user and separate historical permit evidence from verified present-day completion.

## Verification
Passed: JavaScript syntax; triangulation area conservation for all 178 polygons (14 non-quadrilateral); viewer renders; selected lot 187 shows both areas and its discrepancy; original lotification and sewer sheets load (2,592 px source width); permits panel opens; all three source PDF links return HTTP 200; 178 audit rows and 28 flagged lots; Downside scenario updates; financial base reset; panel/layer collapse; 390×844 and 1440×900 visual checks; no captured warnings/errors in the final clean browser session.

A missing lot-card container found during QA was repaired before final verification. Earlier errors from that intermediate build do not reflect the tested final file.

Not verified: current permit validity, survey-grade location, underground utility design, completeness of all lateral connections, full engineering dimensions across all sheets, cross-browser behavior, or the inherited financial Summary/PDF export. That legacy export still uses its earlier summary image and does not contain this audit; use this review and lot-area-audit.csv for geometry findings.
