> UPDATE — November 14, 2026: Full build recovered after initial review. This update supersedes the missing-file blocker below. Steps 1–11, terrain assets, JSON geometry, original intake/specification and corrected workbook draft are now present. Hidden generation scripts referenced by project.json are not included in the recovered inventory. Step 11 was opened and rendered successfully; step 12 was created preserving all originals.
>
> Intake records prior user decisions: $250,000 Phase 1 sale price and deal lots 181–207. Lots 152–180 and 208–215 are outside this deal, resolving the 27-versus-64 scope issue. The separately cited 248-lot approval still requires source reconciliation.
>
> Steps 10–11 already add decorative trees/cars, floating labels, price-only ±10% scenarios and four-stage visibility timeline. Monthly cash scheduling, timeline playback, authoritative flood/zoning checks, detailed GLB and multi-project support remain unfinished.
>
> Step 12 changes: scenario-linked floating labels and lot-card prices; synchronized Homes button/checkbox; accurate terrain-elevation label replacing misleading utilities label; explicit phase-block cash naming; narrow-window panel layout improvements. Runtime checked in the in-app browser: meaningful terrain renders, Money tab works, Downside updates sales to $43,447,500 and profit to $11,982,527, floating phase label follows price, no captured error/warning logs. These verify existing calculator behavior, not investment accuracy. Export, lot-card selection, full mobile/desktop coverage and financial workbook reconciliation remain untested. Next: establish reproducible asset generation and reconcile monthly financial fixtures before expanding the timeline.

# Peñuelas project review and continuation plan
Prepared November 14, 2026

The November 21, 2026 continuation starts with a Calle 4 lot review and links six further builds to the development roadmap. [Six-step expansion plan](expansion-plan.md)

## What we are building
A browser-based 3D site planning and underwriting tool for Urb. Sagrado Corazón II, Peñuelas, Puerto Rico. It combines real terrain, the subdivision plan, clickable lots, positioned Kahlua houses, construction phases, estimated earthwork, financial assumptions and partner-facing exports. The initial development scope is 27 remaining Phase 1 homes and 151 Phase 2 homes: 178 proposed homes. The software helps compare development choices; the physical project is the subdivision and its infrastructure.

## Evidence and current state
The supplied folder contains 12 files: Muse’s November 13 HTML handoff, seven PDFs, two Word documents, and two Excel workbooks. The handoff was read completely. Text was extracted from all other documents; the large subdivision plan has mostly graphical content and unusable text encoding, so a complete visual engineering-plan review remains outstanding. Spreadsheet cached values were extracted; this is not an independent formula recalculation. No current permit validity or current field-construction status has been established.

Muse reports a working standalone Three.js viewer, terrain-step9.html, with a 1 m DEM, satellite imagery, survey boundary, school parcel, all 178 clickable lots, house massing, phase filtering, editable financial assumptions, cut/fill, measurement, screenshots and printable summaries. These are handoff claims, not independently tested functionality. None of the executable build, project JSON, lot geometry JSON, DEM, generation scripts, or corrected financial draft is in the supplied folder. Filename searches in Documents, Downloads and .codex, Spotlight, and exact viewer searches in connected Dropbox and Drive found no viewer. Preserve the existing implementation when recovered; do not recreate it from screenshots.

## Source inventory
- Sagrado-Corazon-II-Build-Handoff.html: architecture, demo analysis, build inventory, geometry accuracy, financial discrepancies and expansion order.
- PLANO - URBANIZACION PH-1-2.pdf: 30-sheet subdivision drawing set; survey, lotification, grading, roads, drainage, retention, entrance/highway improvements, sewer, water and electrical per handoff. Detailed visual review outstanding.
- Two Kahlua plan PDFs: both extract the same text; byte-level or drawing revision equivalence has not been established.
- Permiso - Casa Modelo Kahlua.pdf: model approval 2021-APS-003847; states 1,462 sf gross/occupancy area and reinforced concrete/block construction. Reconcile approved details with proposed TIPS system and enclosed/carport area definitions.
- Permits & Endorsements - Summary.pdf: April 20, 2025 historical status memo and outstanding Phase 2 prerequisites.
- Gomez Pinero Assoc - Fonseca Letter (1).pdf: February 7, 2025 historical permit letter and commencement prerequisites.
- Penuelas_27Lot_OnePager_1.6M investor.pdf: October 2025 investor proposal, $250,000/home, $1.6M funding request, $3M Phase 2 land indication.
- Penuelas_27_Lot_Phase1_Investment_Summary_Branded (2).docx: $235,000/home allocation structure, December 2026 closing and January 2027 launch proposal.
- Term_Sheet_Penuelas_27_Homes_John_Quinlan_REVISED.docx: January 5, 2026 nonbinding proposal, $2M commitment ($800K initial plus $1.2M revolving line), $95K/home minimum investor distribution, $5K/home builder participation, alternative 18% preferred return or 60% profit participation. January 2026 funding dates conflict with later December 2026 planning. Acceptance and governing terms unknown.
- Proposed Structure - 27 Units (Dec 2026 land, Dec 2027 close out).xlsx: Phase 1 feasibility, funding and distributions.
- Cash Flow Projection - Phase 2 151 units (Dec 2026 start).xlsx: Phase 2 budget and monthly loan/cash-flow model.

## Material decisions before relying on outputs
1. Select governing economics. The $235K allocation summary, $250K one-pager, feasibility workbook and Quinlan term sheet are distinct proposals. Model them separately until a governing agreement is identified. Distinguish return of principal, financing cost and profit distributions to avoid double counting.
2. Reconcile Phase 2 profit. Muse lists $15,770,527 calculator profit, $15,412,408 workbook profit with commission add-back, and $14,789,533 excluding that add-back. These cannot be silently combined.
3. Preserve the Phase 2 original and proposed correction separately. Handoff reports original monthly loan peak $6,470,678 (October 2027), corrected draft $6,014,123 (September 2027). The correction depends on whether site-work and consultant draws were intentional. Corrected draft absent. These figures remain handoff-reported, not adopted underwriting.
4. Keep monthly loan balance, peak equity need and the viewer’s coarse phase-block peak cash separate. The handoff's $24,714,973 phase-block metric is not a bank borrowing requirement.
5. Resolve Phase 2 land $3,246,500 versus $3M; construction $135K versus $99,338 per home; potential duplicate $350,695 infrastructure equity; Phase 1 seller/developer/builder distribution conflicts.
6. Reconcile lot inventory: 178 current proposed homes versus 215 planned units, 64 Phase 1 units and 248 approved lots cited in the historical permit memo. Muse reports 24 already built plus 27 remaining in its working Phase 1 scope; that does not explain all 64 units.
7. Resolve house area definitions: 1,200 sf marketing, approximately 1,000 sf enclosed per handoff, and 1,462 sf gross in model approval. This affects cost-per-square-foot comparisons.

## Physical development readiness
Historical documents describe approvals, not verified present-day authorization. The February letter lists CFSE workers compensation, payment for Phase 2's 151-lot construction-permit portion, and Phase 2 Permiso Unico Incidental application. The April memo additionally identifies the missing Phase 2 tree inventory/mitigation work and a traffic-study condition whose waiver is only anticipated. It states Phase 1 PUI expiry June 22, 2027 and discusses continuous inactivity. Verify actual permit records, work history, utility capacity/conditions, tree requirements and any written traffic waiver before scheduling construction. The software should track documentary evidence, dates and unresolved conditions.

The field execution sequence should be finalized with the responsible project team: validate survey and approved design revisions; settle financing and budget; clear commencement prerequisites; stake lots and infrastructure; execute access, drainage and utilities with inspections; establish pads; build and inspect homes; complete utility connections and closing requirements. No current field progress beyond Muse's historical account has been verified.

## Software continuation sequence and completion criteria
### 1. Recover and establish baseline
Recover terrain-step9.html, pro-forma-calculator.html, project.json, both lot JSONs, survey-boundary.json, DEM/imagery, original specifications/intake, scripts/templates and corrected workbook draft. Open viewer locally, verify 27 + 151 unique lots, coordinate conventions, selection, phase filters, house placement, exports and console errors. Record original hashes and make a versioned working copy. Completion: reproducible build plus known-good viewer baseline.

### 2. Establish trustworthy data and financial fixtures
Record source, date, units, coordinate system, confidence and approval state. Preserve plan-table area separately from traced area. Create explicit financial bases for each source version; reconcile workbook cells and formulas against independent calculations. Completion: matching totals for selected source assumptions, transparent unresolved differences, distinct monthly debt/equity/cash metrics.

### 3. Detailed Kahlua house
Import the user's GLB into existing lot placements, maintaining rotation, pad elevation and metre scale. Verify footprint including carport and performance across 178 instances. Until model received, retain massing. Completion: correct dimensions and orientation without altering approved lot geometry.

### 4. Scenarios and monthly timeline
Add saved Base/Downside/Upside assumption sets, source-labelled baseline, monthly construction starts/completions/closings, draw and repayment rules, interest and fees. Drive both financial curves and Today/Plat/Pads/Finished playback from the same schedule. Completion: monthly roll-forward reconciles, no hidden hardcoded peaks, scenario reset/export works.

### 5. Constraints and lot screening
Obtain current authoritative flood, wetlands and soil layers; store vintage/coverage and flag unavailable data as unknown. Load verified project-specific setbacks and coverage rules. Check house footprints within buildable envelopes; return pass/fail/unknown plus governing source. Completion: boundary cases verified and trace uncertainty visible. Traced lots cannot justify survey-grade compliance claims.

### 6. Per-home economics and reporting
Allocate land, vertical work, lot-specific site costs, soft costs, overhead/contingency, financing and selling costs with traceable rules. Separate project profit from investor/builder/developer distributions. Add per-lot sheets, phase summaries and exports containing assumption version, geometry limitations and source dates. Completion: per-home totals reconcile to phases and project totals.

### 7. Optional layout experiments and multiple projects
Only after the approved-plan baseline is stable, create alternate Phase 2 layouts as separately labelled experiments. Add project loading/switching with schema validation, isolated scenario persistence and portable project packages. Completion: switching projects does not leak geometry, assumptions or saved state.

## Accuracy and boundaries
Muse reports a transcribed survey parcel boundary but it has not been independently validated here. Lot traces have approximately 2–5 m typical uncertainty and up to 5–10 m in the northwest; some overlaps and wedge-area discrepancies remain. DEM earthwork is screening only, and terrain may predate grading. Obtain authoritative CAD/survey controls for precision work; even CAD needs coordinate and revision validation. No messages to third parties were sent and no original files were modified.

## Immediate next action
Recover Muse's build package. Until then, executable implementation changes would risk replacing an existing functioning system without its source. The review and backlog are ready; runtime verification, full drawing review, workbook reconciliation and feature implementation remain outstanding.
