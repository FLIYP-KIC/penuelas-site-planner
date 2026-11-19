# Pads and earthwork handoff

Updated November 18, 2026. This is the open part of step 2 in the [roadmap](roadmap.md#next-step-2-home-placement-and-grading). The viewer is ready to show the results. No pad or cut/fill figure exists yet for the recovered lots.

## Open work

1. **Pads and earthwork.** Rebuild the pad elevation and cut/fill calculation in this repository for the 178 recovered lots.
2. **Grading sheet comparison.** Compare the pads with page 4 of `inputs/PLANO_-_URBANIZACION_PH-1-2_0_wch2.pdf`. Record where they agree, where they differ and what could not be read.

## Owner decisions, November 18, 2026

- **Terrain:** download the USGS 1 m data. This sends the site's map coordinates to the public USGS elevation service, and the owner approved that. Record the retrieval date and the resolution actually returned, because the service mixes resolutions.
- **Pad elevation:** use the median existing ground under each home, then compare with sheet 4. The volumes will not reflect the engineer's design grades, so the results must say so.
- **Status:** these are screening estimates, not a grading design.

## What the repository holds today

| Source | Grid | Notes |
|---|---|---|
| `terrain/heightmap.png` | 700 × 550, about 2.1 × 2.2 m | 16-bit, elevation in metres = value / 100. Covers every recovered lot. Retrieved November 12, 2026 |
| Viewer heights in `dist/index.html` | 300 × 349, about 4.2 × 4.4 m | Display only, with nearest-cell lookup |
| `project.json` earthwork figures | Not reproducible | The scripts under `hidden_files/terrain_work/` are missing, and the figures belong to the old lot traces. Do not reuse them |

**Sheet 4 (SI101, Plano de Nivelación, February 2014, revised March 2, 2016 for Phase 1 levels).** The page is vector linework at 1:1000 with no text layer, so numbers must be read from their shapes or by eye. It prints design elevations along lot lines. Rear lines often carry two values, whose meaning should be confirmed when they are read. The sheet also includes a retaining wall detail.

## Data contract

Write the results to `src/data/aligned_earthwork.json`. Until then the file has `"status": "pending"` and the viewer states that nothing has been calculated.

```json
{
  "status": "screening_estimate",
  "method": "How pads and volumes were calculated.",
  "dem": {"source": "USGS 3DEP", "resolution_m": 1.0, "retrieved": "YYYY-MM-DD"},
  "assumptions": ["Each assumption as one sentence."],
  "exclusions": ["Each exclusion as one sentence."],
  "source_sha256": {"src/data/aligned_homes.json": "hash of the placements used"},
  "totals_m3": {
    "phase_1": {"cut": 0, "fill": 0},
    "phase_2": {"cut": 0, "fill": 0},
    "site": {"cut": 0, "fill": 0}
  },
  "lots": [{"lot": 1, "pad_elevation_m": 95.2, "cut_m3": 12.4, "fill_m3": 30.6}]
}
```

`scripts/validate_earthwork.py` enforces this contract, and `tests/test_aligned_earthwork.py` runs it in CI. It rejects figures for older home placements, missing lots, negative volumes, totals that do not match their lots, and files that omit the terrain resolution, assumptions or exclusions. Rerun the calculation whenever `src/data/aligned_homes.json` changes.

Once the file is complete, the lot cards, map readout and Summary/PDF show the figures without further viewer changes.
