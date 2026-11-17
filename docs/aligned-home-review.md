# Concept home overlay on the survey-aligned preview

The viewer opens with 178 concept Kahlua massing models fitted to the recovered lots. Homes toggles them without switching layout. The plan overlay, phase filters, lot inspection and vertical exaggeration work with this layer.

The existing body, roof and carport meshes are reused at new positions and rotations. The placement check uses an 8.14 × 17.04 m rectangle covering roof overhang and the carport. Every envelope is contained by its own lot. No pair overlaps by more than 0.01 m². The footprint check uses the same metre-coordinate frame as the viewer.

The search first aligns to the nearest street tangent and tests rotations and translations inside the lot. A 3.5 m front allowance comes from the Muse handoff’s placement assumption. All 178 envelopes can fit with that allowance, but thirty solutions differ by more than 25 degrees from the initial street orientation. Those locations require frontage and driveway-access review. The script records the selected road, angle, envelope and allowance per home in `src/data/aligned_homes.json`. Source hashes make geometry changes invalidate the stored placements.

Amber homes mark those orientation checks and the six outstanding lot geometry findings. Containment and an assumed front allowance do not establish legal setback compliance. Side/rear setbacks, building coverage, driveway access, utilities and the six geometry findings still need source review.

For rendering, models sit above the maximum terrain sample at their envelope corners and center, with a small visualization lift so lot fills remain readable. This is visual seating. Design pad elevations, grading tie-ins and cut/fill require a separate calculation. The original pad slabs and decorative cars are excluded from the aligned layer.

## Reproduce

```
python scripts/place_aligned_homes.py
python scripts/build.py
python scripts/place_aligned_homes.py --check
python -m unittest discover -s tests -p 'test_*.py'
node tests/validate-viewer.cjs
node --test tests/*.test.cjs
```

Validation checks source hashes, all 178 lot IDs, rendered yaw/envelope agreement, containment of the home and front-allowance envelopes, preservation of geometry flags, overlap and orientation reporting. CI also regenerates placements for comparison, allowing 1e-8 absolute numerical roundoff in metre coordinates and 1e-11 degrees in latitude/longitude.
