# Casa Modelo Kahlua at drawing scale

The [editable Blender house](../models/kahlua/kahlua.blend) uses one metre per Blender unit. The [exterior view](../models/kahlua/exterior.jpg) shows the entrance, carport and roof. The [roof-off view](../models/kahlua/interior-cutaway.jpg) shows the kitchen, laundry, three bedrooms and two bathrooms. The private planner repeats the exterior on 178 lots and embeds the cutaway for each selected home.

## How to review a house

- In Blender, use the scene selector to switch between **01 Kahlua | complete house** and **02 Kahlua | roof-off interior**. Numpad 0 switches to the scene camera. The second scene shares the actual walls, doors and fixtures. Its roof and overhead kitchen cabinet are hidden so the plan and sink are visible.
- In the private planner, select a surveyed lot, then choose **Floor plan**. Switch between **A101 drawing** and **Blender cutaway**. Both face the same way, with the rear bedrooms at the top and the entrance and carport at the bottom.
- Choose **Front**, **Overhead** or **Street** to review the exterior on its pad. The local rear-wall check reads **7.6962 m**. Compare the carport with the driveway on lot 201 and the turned house on lot 53. The planner applies the saved lot orientation once.

## Drawing and dimensional checks

The September 2021 A101 and A102 title blocks show June 10 and June 22, 2022 revisions. The archived February 2023 filename has the same visible drawings. Both packets contain sheets 2–7. Sheet 1 is missing. The historical approval describes reinforced concrete and block. The proposed TIPS system still needs separate approval evidence. [Kahlua drawings](../inputs/Plano_-_Casa_Modelo_Kahlua.pdf) · [February 2023 file](../source-docs/originals/Penuelas_plans/PLANO%20-%202023.02.08%20MODELO%20KAHLUA%20ACTUALIZADO.pdf) · [Model approval](../source-docs/kahlua-approval.pdf)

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
python scripts/build.py
```
