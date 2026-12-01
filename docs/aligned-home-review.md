# Concept home overlay on the survey-aligned preview

**Historical massing review.** Step 5 replaces this rectangular envelope in the active viewer with the drawing-based Kahlua. Saved positions and turns are retained, but front-allowance, driveway and nearest-boundary results change. Use the [current model review](kahlua-model.md) and [Step 5 validation](kahlua-validation.md) for current results. The results below describe the earlier `aligned_homes.json` massing record, which remains reproducible.

The viewer opens with 178 concept Kahlua massing models fitted to the recovered lots. Homes toggles them without switching layout. The plan overlay, phase filters, lot inspection and vertical exaggeration work with this layer.

The existing body, roof and carport meshes are reused at new positions and rotations. The placement check uses an 8.14 × 17.04 m rectangle covering roof overhang and the carport. Every envelope is contained by its own lot. No pair overlaps by more than 0.01 m². The footprint check uses the same metre-coordinate frame as the viewer.

## How homes are placed

The first version aligned each home to the street nearest the lot's center. That turned corner homes sideways, and some faced a neighboring lot. Thirty homes were marked for review. The search now starts from each lot's own street frontage:

1. **Find the frontage.** Points around the lot boundary count as frontage when they look onto a traced street within 16 m with no other lot in the way.
2. **Choose one frontage on corner lots.** The home follows the direction of the neighboring homes in its row. Without that signal it fronts the lot's short side.
3. **Face the street.** The home is set square to the frontage, with its carport toward the street and its center line meeting the frontage.
4. **Set it back.** It takes the most forward position that keeps the 3.5 m front allowance, centered between the side lot lines. It may move back up to 5 m to keep 1.5 m off the side lines. That 1.5 m is a layout preference, not a setback rule.
5. **Keep a metre from the side lines.** If the centered position leaves under 1 m, the home moves off-center. If that is not enough, it turns by the smallest step that clears 1 m while its center line still meets the frontage. The 1 m is also a layout preference.

## Results

| Check | Result |
|---|---|
| Homes placed with the 3.5 m front setback | 178 of 178 |
| Square to their frontage | 174 |
| Turned 5° | 2 (lots 54 and 193) |
| Turned 15° | 1 (lot 192) |
| Turned more than 15°, marked for review | 1 (lot 53, 30°) |
| Homes whose front looks into another lot | 0 |
| Side clearance under 1 m | 0. The smallest is 1.00 m on lot 187 |
| Driveways that reach their street with a 3.0 m lane | 178 of 178 |
| Driveways that also clear at the full 5.91 m carport width | 176. Lots 53 and 54 fit one lane |

## Review of the seven tight homes, November 18, 2026

Only these seven homes moved in this review. The other 171 placements are unchanged.

| Lot | Street | Turn from frontage | Side clearance | Moved | Driveway on lot | Result |
|---|---|---|---|---:|---:|---|
| 53 | Calle 4 | 25° → 30° | 0.34 → 1.23 m | 0.64 m | 6.07 m | Engineer to confirm orientation. One lane only |
| 54 | Calle 4 | 0° → 5° | 0.61 → 1.49 m | 2.24 m | 7.39 m | One lane only |
| 181 | Calle 11 | 0° | 0.89 → 1.24 m | 0.90 m | 5.62 m | Clear |
| 183 | Calle 11 | 0° | 0.91 → 1.34 m | 1.25 m | 3.60 m | Clear |
| 187 | Calle 11 | 0° | 0.49 → 1.00 m | 2.00 m | 4.22 m | Clear. Meets the lot line 18° off square |
| 192 | Calle 12 | 10° → 15° | 0.49 → 1.37 m | 1.12 m | 8.31 m | Clear. Meets the lot line 21° off square |
| 193 | Calle 12 | 5° | 0.93 → 1.62 m | 0.90 m | 4.70 m | Clear. Meets the lot line 26° off square |

**Lot 53.** The lot is a wedge whose short street edge is cut across its tip, so no home set square to that edge fits. With its center line meeting that edge, a home keeps the 3.5 m front allowance only when turned at least 24°. At 30° the home keeps 1.23 m from the side lines and its driveway meets the cul-de-sac almost square, 1.4° off. It stays amber because the turn is a layout choice that the engineer has not reviewed.

These seven placements were compared with sheet 3 in the viewer. Placements were earlier compared by eye with sheet 3 in the northwest, southwest and east parts of the site. Lots 114–123 and 136–151 were checked against the lot and street map only.

**Viewer correction, November 18, 2026.** The placement data was correct, but the viewer drew 100 homes turned away from their street. Each model kept part of the rotation from the older layout. The viewer now applies the saved rotation in full, and a test covers it.

## Driveway access

`scripts/driveway_access.py` runs a corridor forward from the center of each carport's front edge.

- The driveway must stay clear of every other lot from the carport to 2 m past the lot line.
- From the point where it leaves the lot, a 3.0 m lane must reach the home's own street centerline within 16 m without crossing a lot. Measured distances run from 5.33 to 7.40 m.
- The check uses a 3.0 m lane, then repeats at the 5.91 m carport width. Both widths are planning assumptions, because the supplied drawings give no driveway rule.

The check is geometric only. It does not test driveway slope, curb cuts, sight distance, utilities or spacing between driveways.

## Limits

Amber homes mark lot 53. The owner accepted the 3.5 m front setback as the planning assumption on November 18, 2026. It is not a verified legal setback. A text search of the Kahlua plans and permit documents found no setback rule, and the 30-sheet plan set has no searchable text. Side and rear setbacks, building coverage and utilities still need source review.

For rendering, models sit above the maximum terrain sample at their envelope corners and center, with a small visualization lift so lot fills remain readable. This is visual seating and differs from the engineer's pad elevations in the [earthwork review](earthwork-review.md). The original pad slabs and decorative cars are excluded from the aligned layer.

The script records the selected street, frontage length, angle, envelope, allowance, side clearance and driveway result per home in `src/data/aligned_homes.json`. Source hashes make geometry changes invalidate the stored placements.

## Summary/PDF

**Summary / PDF** works again in the aligned view. It lists the recovered lots, placement and driveway results, earthwork to the engineer's grades, the Money tab's current figures and the accuracy limits. It never reuses the earthwork from the old lot traces.

## Reproduce

```
python scripts/place_aligned_homes.py
python scripts/build.py
python scripts/place_aligned_homes.py --check
python -m unittest discover -s tests -p 'test_*.py'
node tests/validate-viewer.cjs
node --test tests/*.test.cjs
```

Validation checks source hashes, all 178 lot IDs, rendered yaw/envelope agreement, containment of the home and front-allowance envelopes, preservation of geometry flags, frontage records, overlap and orientation reporting, side clearance, driveway results, and that no home front looks into another lot. CI also regenerates placements for comparison, allowing 1e-8 absolute numerical roundoff in metre coordinates and 1e-11 degrees in latitude/longitude.
