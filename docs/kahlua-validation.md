# Step 5 review record · November 27, 2026

The private planner places the drawing-based Kahlua exterior on all 178 recovered lots. The editable model also contains the interior and a roof-off scene. The initial branch was based on `main` at `193b0a6`; model/roof revision `d64ee4b` is the basis of this review. The final review correction hides raised map fills during the selected house's Street view. [Drawing assumptions and outstanding measurements](kahlua-model.md) · [Private PR #33](https://github.com/FLIYP-KIC/penuelas-site-planner/pull/33)

## Files and private preview

- [Editable Blender model](../models/kahlua/kahlua.blend), with complete-house and roof-off scenes.
- [Exterior GLB](../models/kahlua/kahlua.glb), 122,188 bytes; seven mesh/material groups, 2,204 triangles, no external resources or textures.
- [Marked front and plan](../models/kahlua/alignment-reference.svg), including floor datum, origin and carport side.
- [Exterior render](../models/kahlua/exterior.jpg) and [interior cutaway](../models/kahlua/interior-cutaway.jpg).
- Build with `python scripts/build.py`, then open `dist/index.html` directly for the offline private planner. A local review server can serve `dist` with `python -m http.server 8785 --bind 127.0.0.1 --directory dist`; open `http://127.0.0.1:8785/`. No new hosted deployment was published.

Before the initial geometry, the available local files and GitHub discussions were checked for a model handoff from Anita. None was found. Anita's bid sheet PR #31 and the public viewer PR #23 are separate; their branches were not edited. The model and review evidence are in the private repository.

## Drawing provenance

| File | SHA-256 |
| --- | --- |
| `inputs/Plano_-_Casa_Modelo_Kahlua.pdf` | `45c3ce1dc2d08623f0f1e946ea294bac1bce4977a34dfcd7319ba7f7ac93edb7` |
| `source-docs/originals/Penuelas_plans/PLANO - 2023.02.08 MODELO KAHLUA ACTUALIZADO.pdf` | `1dc909ce716cffa6744edb5fcfeb67991aa37523c6d5c9505db670ecfe7cd0fd` |

Both six-page packets match in text and rendered content. Visible A101/A102 revisions, missing sheet 1, construction type, opening assumptions and area reconciliation are detailed in the [model review](kahlua-model.md#drawing-and-dimensional-checks). The historical approval describes reinforced concrete and block. Any TIPS alternative remains proposed.

## Matching views

Lot 201 is an ordinary Phase 1 placement; lot 53 is the turned Phase 2 placement. Both use the same Front camera offset and north-up Overhead framing. Each Street camera sits at its own saved street endpoint, 1.65 m above displayed terrain. Their different apparent heights reflect visual seating and terrain, not a verified curb-to-pad design. All desktop captures use Chrome at 1440 × 900, DPR 1.

| View | Lot 201 · Phase 1 | Lot 53 · saved 30° turn |
| --- | --- | --- |
| Front | [View](../models/kahlua/previews/lot201-front.png) | [View](../models/kahlua/previews/lot53-front.png) |
| Overhead | [View](../models/kahlua/previews/lot201-overhead.png) | [View](../models/kahlua/previews/lot53-overhead.png) |
| Street | [View](../models/kahlua/previews/lot201-street.png) | [View](../models/kahlua/previews/lot53-street.png) |

[Selected-home drawing](../models/kahlua/previews/lot201-floor.png) · [Selected-home cutaway](../models/kahlua/previews/cutaway-1440.png) · [375 px layout](../models/kahlua/previews/responsive-375.png) · [Lot 9 worksheet](../models/kahlua/previews/lot9-worksheet.pdf) · [Lot 53 worksheet](../models/kahlua/previews/lot53-worksheet.pdf)

The source-to-model review corrected the full-height entrance wing, separated glazed leaf and sidelights, represented both exterior aluminum-and-glass doors, retained the roof recess and raised perimeter, butted the perimeter strip corners, and separated the 50 ft porch floor from the 51 ft roof. The later A102 roof pass adds its marked 3 in ridge and ten zero-height edge points. Unmarked intermediate elevations and concealed discharge routes remain assumptions.

## Placement, access and earthwork

The original 8.14 × 17.04 m massing rectangle is retained in `aligned_homes.json` for history and reproducibility. The actual envelope is 10.3124 × 16.6116 m including the entrance projection: **2.1724 m wider and 0.4284 m shorter**. The active `kahlua_homes.json` record uses the polygon union rather than its enclosing rectangle. No recovered lot, saved home centre or yaw moved.

| Screen | Current result |
| --- | --- |
| Outlines inside their lots | 178 / 178; zero overlapping pairs |
| Owner's 3.5 m front allowance | Review: 9, 52, 181, 183, 192; the assumption stays 3.5 m, never 0 |
| 3.0 m driveway lane | 175 clear; review: 34, 53, 54 |
| Full 5.7658 m carport-width corridor | Conflicts: 33, 34, 53, 54, 183, 192; only 33, 183, 192 clear at one lane |
| Driveway skew at lot line | Review: 192, 193 |
| Orientation | Lot 53 retains its 30° adjustment, applied once |
| Nearest lot boundary under 1 m | 35 lots; this measures any boundary, not only side lot lines |

The 35 nearest-boundary flags are lots 4, 10, 22, 28, 34, 42, 53, 56, 63, 64, 67, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 99, 124, 125, 131, 136, 181, 183, 190, 192, 194, 197, 198, 200 and 207. The small clearance is a review screen, not a legal setback test. Summary and printed lot sheets use **nearest lot boundary** for the detailed model.

The revised footprint crosses mapped down-guy areas on ten lots. These are document-based intersections, not independently established legal easements or operating clearances. Mapped driveway intersections remain zero at the 0.05 m² reporting threshold.

| Lot | Mapped area | Home overlap, m² |
| --- | --- | ---: |
| 28 | DG-01 | 0.27 |
| 72 | DG-05 | 2.08 |
| 78 | DG-06 | 0.22 |
| 79 | DG-06 | 3.68 |
| 90 | DG-04 | 1.90 |
| 97 | DG-03 | 1.83 |
| 132 | DG-02 | 1.64 |
| 147 | DG-07 | 0.62 |
| 191 | DG-09 | 2.40 |
| 203 | DG-10 | 1.81 |

Placement, carport access, earthwork, lot sections, utility intersections and grading comparison were regenerated. Whole-lot cut/fill is unchanged because the lot boundaries and grading surface did not move: Phase 1 **2,203.3 / 11,989.7 m³**, Phase 2 **85,174.5 / 15,655.9 m³**, site **87,377.8 / 27,645.6 m³** (cut / fill). Sampling the new outline changes the generated pad values by at most 0.03 m. The site's estimate amounts are unchanged; only the earthwork provenance hash was refreshed. The December 1 integration regenerated the bid record against the merged estimate and verified the bid totals and contractor sheets.

## Browser and native verification

The flow under test is: private planner loads → select a surveyed lot → Front / Overhead / Street / Floor plan → check the exterior, approach, dimension and drawing/cutaway → Homes and phase filters → offline reopen.

Browser plugin not available; used the installed Playwright runtime with local Chrome 158, without adding project dependencies. Actual hardware: **Mac mini Mac16,10, Apple M4, 16 GB, macOS 26.5.2**, ANGLE Metal Apple M4 GPU. No physical phone or laptop was tested. Responsive layout widths: 1440, 1024, 768 and 375 px. The performance phone profile is explicitly viewport/touch/DPR emulation on this Mac.

| Check | Evidence / outcome |
| --- | --- |
| Identity and nonblank page | Expected Sagrado Corazón title and primary controls at the local preview route |
| Error overlays / console | No application exceptions, framework error overlay or relevant console warning; the local server's optional `/favicon.ico` returns 404 |
| Scale / orientation | Actual loaded GLB floor vertices measure 7.6962 m; lot 53 rendered yaw equals saved −1.5741701576 rad; approach starts at the drawn carport centre |
| All placements / reuse | 178 instances; seven unique geometries and seven shared materials in 14 phase batches |
| Homes / phase filters | Homes off/on; Phase 1 = 27, Phase 2 = 151, All = 178 |
| Selected-home controls | Front / Overhead / Street; A101 / Blender cutaway switch, decoded 1000 × 1400 cutaway; drawing resets on reopening |
| Street correction | Filled lot and street overlays hidden only in house Street mode; lines retained; Front / Overhead / new lot / close restore fills without changing switches |
| Responsive / offline | No horizontal overflow at four widths; embedded GLB and cutaway load; file URL works with all 178 houses and no external app requests |
| Print | Lots 9 and 53 remain one A4 landscape page; 3.5 m review wording, nearest-boundary caption and failed access are visible |
| Automated checks | 380 Python tests, 344 JavaScript tests; 17 compiled viewer scripts; all 178 lot triangulations pass |
| Native Blender | Two scenes, shared editable interior, room/door dimensions, closed roof mesh, +3 in ridge and ten A102 low points measured in Blender 5.2.3 LTS |

Blender authoring and measurements ran in background/new processes to preserve existing open scenes. The full local workflow and GitHub validation passed for model revision `d64ee4b`; final PR checks also validate the review changes. [Model-revision CI](https://github.com/FLIYP-KIC/penuelas-site-planner/actions/runs/46017135239)

## Performance comparison

See [raw samples and build hashes](../models/kahlua/previews/performance.json). Baseline is `main` at `193b0a6` with its procedural massing and no GLB. Each profile alternates baseline/current order across three fresh browser contexts. Both use the same localhost server, initial aligned view and six-second 360° aerial orbit after a 500 ms warmup. No CPU or network throttling. Usable means loaded terrain image, at least three rendered frames, and the detailed asset ready for the new viewer; wall time includes the same polling overhead. This is a local benchmark, not network download timing.

| Profile | Baseline usable, median (range) | Kahlua usable, median (range) | Orbit fps baseline / Kahlua |
| --- | --- | --- | --- |
| Desktop | 381.2 ms (373.5–389.9) | 394.2 ms (387.4–405.8) | 60.0 / 60.0 |
| Phone emulation | 381.6 ms (372.8–381.8) | 390.4 ms (384.0–398.6) | 60.0 / 60.0 |

The GLB adds 122,188 bytes (baseline has none). The complete offline HTML grows from 21,603,655 to 22,336,749 bytes, +733,094 bytes (3.39%), including the floor drawing and cutaway. Desktop draw calls at the sampled orbit frame fall from 1,809 to 577; triangles increase from 258,303 to 635,663. Median frame time is 16.7 ms; per-run p95 is 16.7–16.8 ms. Shared geometry/materials and phase instancing contain the draw-call cost.

The desktop profile is 1440 × 900 at DPR 1. Phone emulation is 375 × 812 with touch and DPR 3, capped by the renderer at DPR 2. The 60 fps ceiling limits what this test can distinguish. Actual laptop and physical phone acceptance checks remain outstanding; the Mac/emulation results do not establish mobile GPU performance.

## Reproduction and remaining review

Use the [model rebuild sequence](kahlua-model.md#rebuild-and-check), followed by the checks in `.github/workflows/validate.yml`. To check native geometry without changing an open scene:

```sh
/Applications/Blender.app/Contents/MacOS/Blender -b models/kahlua/kahlua.blend --python-exit-code 1 --python tests/blender_kahlua_interior.py
python scripts/check_kahlua_placements.py --check
python -m unittest discover -s tests -p 'test_*.py'
node tests/validate-viewer.cjs
node --test tests/*.test.cjs
```

The offline loader is the unmodified Three.js r128 `examples/js/loaders/GLTFLoader.js`, matching the bundled r128 viewer; its [MIT licence](../vendor/three-LICENSE.txt) is included. Blender exports one self-contained GLB in metres with Y up. [Three r128 source](https://github.com/mrdoob/three.js/blob/r128/examples/js/loaders/GLTFLoader.js) · [Blender glTF documentation](https://docs.blender.org/manual/en/4.0/addons/import_export/scene_gltf2.html)

Remaining acceptance is physical laptop/phone performance, model-author resolution of the missing sheet/entry offset/area definitions/floor step/roof outlets/openings, and engineer/field review of flagged placement, access, utilities and levels. Concealed structure and services and manufacturer-specific fixtures are outside this review model. The December 1 integration carries those checks forward for the project team. No change to approval status or public publication is implied.
