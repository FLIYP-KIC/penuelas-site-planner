# Peñuelas Site Planner

Private development workspace for Urb. Sagrado Corazón II, Peñuelas, Puerto Rico: 27 remaining east-side lots (181–207) plus 151 west-side lots (1–151).

## Run locally

```sh
python3 -m http.server 8765 --bind 127.0.0.1
```

Open http://127.0.0.1:8765/terrain-step13.html. This is the current reviewed baseline. It includes terrain, existing approximate lot polygons, editable phase economics, approximate street/sewer routes, original drawing-sheet previews and a permit-evidence register.

## What is in this repository

- `terrain-step1.html` through `terrain-step13.html`: preserved implementation history from Muse and continuation work.
- `project.json`, `lots-*.json`, `survey-boundary.json`: inherited project and geometry sources.
- `inputs/`, `source-docs/`: original plans, financial workbooks and permit evidence. These contain private project information.
- `infrastructure-review.json`: approximate route traces and their registration provenance.
- `docs/`: review, limitations and continuation plans.
- `build-notes/`: initial continuation scripts and notes; these still refer to the original workspace until the portable-build PR lands.

## Accuracy status

This is a planning and screening tool. Existing lots are not survey-grade. The latest area audit flags 28 of 178 lots above 20% discrepancy. Road widths and buried pipe elevations are not modeled. Permit summaries are historical evidence, not confirmation of current authorization. Monthly financing reconciliation is still pending; phase-block peak cash is distinct from the workbooks' monthly borrowing peaks.

See [the current review](docs/Step-13-review-and-next-steps.md) for verified behavior and outstanding work.

## Development workflow

Keep `main` as the baseline. Work in a descriptive branch, commit related changes, and open a PR with the problem, behavior change, validation and remaining uncertainty. Do not merge automatically. Preserve original sources and record provenance for any derived geometry. Do not enable public hosting or change repository visibility without explicit direction.

Initial baseline imported November 16, 2026. No public license is granted to project documents. Embedded third-party code retains its original license notices.
