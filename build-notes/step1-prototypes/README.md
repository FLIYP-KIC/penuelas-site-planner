# Step 1 prototypes

Working experiments from November 18, 2026. **They are not part of the build and have not changed the viewer.** They need porting into `scripts/` with tests. Run from the repository root with the audit requirements, numpy and `SP` set to a scratch folder on `PYTHONPATH`.

- `rec.py`: recovers the lots with selected drawing paths left out.
- `repair.py`: removes dimension ticks and arrowheads from lot corners while keeping true arcs.
- `midline.py`, `mid_run.py`: place each street midway between lot frontages.
- `dims.py`, `dims3.py`, `dims4.py`: read printed dimension labels from their vector glyphs. `dims4.py` expects `clusters.pkl`, a 16-cluster k-means of the digit images whose clusters were named by eye.
- `cmp.py`, `cmp2.py`: compare lot edges with the printed labels.
