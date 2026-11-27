# Casa Modelo Kahlua at drawing scale

The [editable Blender house](../models/kahlua/kahlua.blend) uses one metre per Blender unit. The [exterior view](../models/kahlua/exterior.jpg) shows the entrance, carport and roof. The [roof-off view](../models/kahlua/interior-cutaway.jpg) shows the kitchen, laundry, three bedrooms and two bathrooms. The private planner repeats the exterior on 178 lots and embeds the cutaway for each selected home.

[Self-contained exterior GLB](../models/kahlua/kahlua.glb) · [Marked front and plan](../models/kahlua/alignment-reference.svg) · [Paired lot views, performance and validation](kahlua-validation.md) · [Private review PR #33](https://github.com/FLIYP-KIC/penuelas-site-planner/pull/33)

## How to review a house

- In Blender, use the scene selector to switch between **01 Kahlua | complete house** and **02 Kahlua | roof-off interior**. Numpad 0 switches to the scene camera. The second scene shares the actual walls, doors and fixtures. Its roof and overhead kitchen cabinet are hidden so the plan and sink are visible.
- In the private planner, select a surveyed lot, then choose **Floor plan**. Switch between **A101 drawing** and **Blender cutaway**. Both face the same way, with the rear bedrooms at the top and the entrance and carport at the bottom.
- Choose **Front**, **Overhead** or **Street** to review the exterior on its pad. The local rear-wall check reads **7.6962 m**. Compare the carport with the driveway on lot 201 and the turned house on lot 53. The planner applies the saved lot orientation once.

## Drawing and dimensional checks

The September 2021 A101 and A102 title blocks show June 10 and June 22, 2022 revisions. The archived February 2023 filename has the same visible drawings. Both packets contain sheets 2–7. Sheet 1 is missing. The historical approval describes reinforced concrete and block. The proposed TIPS system still needs separate approval evidence. [Kahlua drawings](../inputs/Plano_-_Casa_Modelo_Kahlua.pdf) · [February 2023 file](../source-docs/originals/Penuelas_plans/PLANO%20-%202023.02.08%20MODELO%20KAHLUA%20ACTUALIZADO.pdf) · [Model approval](../source-docs/kahlua-approval.pdf)

A101 (sheet 2/7) supplies the floor plan, front/elevations and door/window schedule. A102 (3/7) supplies roof, sections and kitchen/bath details. S101, S102, P101 and E101 are sheets 4–7. The visible revisions read **10/JUN/22: cocina, laundry y fachadas** and **22/JUN/22: fregadero, estufa**. All six paired pages have identical extracted text and identical 72 dpi rendered pixels, despite different PDF file hashes. The approval's 1,462 ft² is listed as gross and occupancy area; it is not a statement of enclosed usable area. It is a historical model approval, not a construction permit for these placements.

| Feature | Drawing or measured model dimension |
| --- | --- |
| Rear exterior wall | 25 ft 3 in, or 7.6962 m |
| Roof width × length | 9.5504 × 16.6116 m |
| Overall width × length including entrance projection | 10.3124 × 16.6116 m |
| Roof drainage | 3 in (76.2 mm) of rise from each of ten 0.00 in edge spots to the central ridge |
| Hall bath and primary bath | Each has 8 ft 4 in × 5 ft clear floor and a 2 ft 6 in shower |
| Kitchen island | 3 ft × 5 ft 6 in worktop, 3 ft high, with a 3 ft 6 in aisle to the sink counter |
| Interior hinged doors | Five A101 type 3 leaves, 3 ft wide × 7 ft 11 in high |

A101 locates the three bedrooms, hall, closets and laundry. Door types 4, 5 and 6 are modelled as sliding fronts. A102 supplies the kitchen and bathroom layouts. The refrigerator and range occupy their drawn locations and carry the drawings’ N.I.C. designation (not in contract). Fixture profiles, finishes, glazing and appliance shapes are schematic.

The A102 roof plan gives a +3 in ridge, ten 0.00 in edge spots and crease lines guiding water around the parapets. The native roof mesh has vertex groups for the ridge and the ten spots. The model follows the drawn crease lines and interpolates their unmarked heights. The drain detail shows a typical 2 in pipe in a wall or column. Its concealed routing needs confirmation.

The exterior-wall polygon encloses 93.45 m², with 36.72 m² of covered carport and 6.92 m² of covered entrance. Together these give 137.09 m² in roof projection before the entrance blade. The historical approval lists 135.82 m² gross. The difference is 1.27 m². Confirm the approval's area definition and the missing sheet before adopting a gross or net floor area. [Model outlines](../models/kahlua/model.json)

The covered categories are plan/roof-projection estimates, not surveyed floor areas. The A101 left porch floor ends at 50 ft while the A102 roof reaches 51 ft, preserving a 0.3048 m overhang. The roof plus upper entrance band projects 137.2062 m²; including the full-height wing gives 137.3223 m². The latter union drives the placement and utility screens.

## Coordinates and floor datum

The GLB uses metres, +Y up and the carport facing −Z before the saved lot rotation. Blender uses +Z up and +Y toward the carport. The marked reference projects the actual exported mesh, not a separately scaled drawing. The origin is the total envelope centre in X and the retained placement datum in Z; it is **not** the geometric centre in depth. Front Z is −8.51 m and rear Z is +8.1016 m. The carport front centre is (−2.2733, −0.1524, −8.51) m. Enclosed finished floor is Y=0. Native empties identify origin, floor and dimension endpoints.

The viewer measures the actual GLB concrete-floor vertices at (4.3942, 0, 8.1016) and (−3.3020, 0, 8.1016): 7.6962 m after placement. It applies each saved yaw once, with unit scale. Lot 53 retains its −30° frontage adjustment and final yaw −1.5741701576 radians. No additional 30° is baked into the model.

Visual seating uses the maximum sampled terrain height at the outline vertices and centre, plus 0.35 m for display. Terrain exaggeration affects that seating, not the model's dimensions. The engineering pad remains the separate sheet 4 value shown in House to street. Neither visual gaps beneath slabs nor raised boundary/street overlays represent a finished grading design. House **Street** hides filled map surfaces that mask the façade at eye level, retaining boundary lines and the saved approach; **Front**, **Overhead**, changing lots or closing the lot card restores those fills.

## Outstanding drawing checks

1. Resolve the 1 ft difference between the A101 entry wing and A102 upper band. Both projections count in the lot-fit check.
2. Confirm the floor-to-carport step, roof edges and scheduled openings. The model interprets the carport floor as 6 in below the enclosed floor. Confirm intermediate roof elevations and the outlets and discharge paths with the designer.
3. Review the visible structural, plumbing and electrical sheets for the next modelling pass. Reinforcing, concealed services and manufacturer-specific fixtures are outside the current geometry.
4. Review driveway access on lots 34, 53 and 54 and the front allowance on lots 9, 52, 181, 183 and 192. The footprints fit all 178 recovered lots. Field levels and engineer review are still needed for access and grading decisions.

## Rebuild and check

From the repository root with Blender on the path, these commands rebuild the editable file, exterior GLB and cutaway, then measure the saved Blender geometry.

```sh
blender -b --factory-startup --python-exit-code 1 --python scripts/build_kahlua_model.py -- --render-exterior --render-cutaway
blender -b models/kahlua/kahlua.blend --python-exit-code 1 --python tests/blender_kahlua_interior.py
```

For a changed exterior, refresh the placement and dependent records before rebuilding the offline viewer.

```sh
python scripts/check_kahlua_placements.py
python scripts/calculate_earthwork.py
python scripts/compare_grading_sheet.py
python scripts/read_lot_utilities.py
python scripts/lot_profiles.py
python scripts/site_estimate.py
python scripts/render_kahlua_reference.py
python scripts/build.py
```
