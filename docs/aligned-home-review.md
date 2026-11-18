# Concept home overlay on the survey-aligned preview

The viewer opens with 178 concept Kahlua massing models fitted to the recovered lots. Homes toggles them without switching layout. The plan overlay, phase filters, lot inspection and vertical exaggeration work with this layer.

The existing body, roof and carport meshes are reused at new positions and rotations. The placement check uses an 8.14 × 17.04 m rectangle covering roof overhang and the carport. Every envelope is contained by its own lot. No pair overlaps by more than 0.01 m². The footprint check uses the same metre-coordinate frame as the viewer.

## How homes are placed

The first version aligned each home to the street nearest the lot's center. That turned corner homes sideways, and some faced a neighboring lot. Thirty homes were marked for review. The search now starts from each lot's own street frontage:

1. **Find the frontage.** Points around the lot boundary count as frontage when they look onto a traced street within 16 m with no other lot in the way.
2. **Choose one frontage on corner lots.** The home follows the direction of the neighboring homes in its row. Without that signal it fronts the lot's short side.
3. **Face the street.** The home is set square to the frontage, with its carport toward the street and its center line meeting the frontage.
4. **Set it back.** It takes the most forward position that keeps the 3.5 m front allowance, centered between the side lot lines. It may move back up to 5 m to keep 1.5 m off the side lines. That 1.5 m is a layout preference, not a setback rule.

## Results

| Check | Result |
|---|---|
| Homes placed with the 3.5 m front allowance | 178 of 178 |
| Square to their frontage | 176 |
| Turned 10° to fit | 1 |
| Turned more than 15°, marked for review | 1 (lot 53) |
| Homes whose front looks into another lot | 0 |
| Side clearance under 1 m | 14 lots: 79, 183, 193, 187, 137, 54, 86, 181, 192, 188, 190, 83, 131, 182 |

Lot 53 is a wedge whose short street edge is cut across its tip, so its home turns along the lot toward the cul-de-sac. Placements were compared by eye with sheet 3 in the northwest, southwest and east parts of the site. Lots 114–123 and 136–151 were checked against the lot and street map only.

Amber homes mark lot 53 and the six outstanding lot geometry findings. The frontage search relies on the street traces, which remain approximate at outer bends. Containment and an assumed front allowance do not establish legal setback compliance. A text search of the Kahlua plans and permit documents found no setback rule. The 30-sheet plan set has no searchable text and has not been checked for one. Side/rear setbacks, building coverage, driveway access, utilities and the six geometry findings still need source review.

For rendering, models sit above the maximum terrain sample at their envelope corners and center, with a small visualization lift so lot fills remain readable. This is visual seating. Design pad elevations, grading tie-ins and cut/fill require a separate calculation. The original pad slabs and decorative cars are excluded from the aligned layer.

The script records the selected street, frontage length, angle, envelope, allowance and side clearance per home in `src/data/aligned_homes.json`. Source hashes make geometry changes invalidate the stored placements.

## Reproduce

```
python scripts/place_aligned_homes.py
python scripts/build.py
python scripts/place_aligned_homes.py --check
python -m unittest discover -s tests -p 'test_*.py'
node tests/validate-viewer.cjs
node --test tests/*.test.cjs
```

Validation checks source hashes, all 178 lot IDs, rendered yaw/envelope agreement, containment of the home and front-allowance envelopes, preservation of geometry flags, frontage records, overlap and orientation reporting, and that no home front looks into another lot. CI also regenerates placements for comparison, allowing 1e-8 absolute numerical roundoff in metre coordinates and 1e-11 degrees in latitude/longitude.
