# MVP Spec — 3D Site Plan + Underwriting Tool (Brent's Version)

Date: 2026-11-11
Reference: @custom_ai_systems (Jarred Bonica) reel DfkKydsxHFE — the 1st video he DM'd Brent — plus his longer demo reel DfYE63vuPa9.
Purpose: one real home development, supplied by Brent, turned into an interactive 3D site plan with live profit numbers — the same job Jarred's tool does in his video.

---

## 1. What the MVP proves

Input: one development location + Brent's own lot plan + Brent's own home design.
Output: a browser page where you can orbit the development in 3D on its real terrain, click any lot for its data, toggle phases, change cost/price assumptions, and watch per-phase and total profit, peak cash in, and cut/fill update live.

If that works on Brent's real project, the system is real. Everything else is expansion.

## 2. What Jarred's video showed (evidence the MVP is copying)

- Browser app on a laptop (not a desktop 3D program)
- 3D subdivision on terrain: roads, trees, house models
- View tabs: Aerial, Entrance, Street level, Utilities, Orbit
- Layer toggles: trees, cars, streets/utilities; a two-click measuring tool; an Assumptions panel
- Phase pop-up: "Phase 1: 12 homes, $5.62M sales, $468K each," total profit $2.10M, peak cash in $3.89M, costs split land / paper lots / finished pads / building homes
- Click a lot: size, zoning, floodplain, elevation
- LiDAR terrain view with cut/fill
- Video 2 adds: inputs are LiDAR, topography, flood zones, wetlands, utilities; cost sliders (e.g. septic, well, power); downside/base/upside scenarios and a month-by-month timeline appear in his Sullivan Ave reel

Not seen anywhere (video, captions, comments): any tool name, code, or "AI model." The buildable core is GIS data + 3D viewer + a pro forma engine. That is what this spec builds.

## 3. Scope

**In (MVP):** one project at a time, loaded from a project file; supplied lot plan used as-is (lots are NOT auto-generated); one home design placed on every lot; terrain from public LiDAR; phases, assumptions, pro forma, cut/fill, measuring, shareable screenshot + one-page summary.

**Out (later):** automatic lot/layout generation, multiple home designs, multi-project library, user accounts, photoreal renders (Unreal pass), zoning/comps automation, any REA use (only relevant if a live demo URL of Jarred's app ever becomes available).

## 4. Inputs Brent supplies

### A. Location (required)
- Address or lat/long pin of the development
- Catastro (CRIM parcel) number if known
- Parcel boundary if he has it (survey, KMZ, or marked-up map) — if not, boundary comes from the lot plan + CRIM lookup

### B. Lot plan (required)
- The plan itself: PDF, DWG/DXF, or a clear plan image — any one of these
- Per lot, if shown on the plan or in a list: lot number, dimensions/area, phase assignment
- Roads/entrance, setbacks, easements, utility corridors — whatever the plan shows
- Pad or finished-floor elevations if the plan has them (improves cut/fill; optional)

### C. Home design (required)
- Best: a 3D model (Blender, SketchUp, GLB/glTF, FBX) — Brent already builds in Blender/Unreal
- Or: floor plan + elevations as PDFs, plus footprint width × depth, stories, roof type — a simple massing model gets built from these
- Target sale price per home (can also live in Assumptions)

### D. Money assumptions (required, can start rough)
| Input | Unit |
|---|---|
| Land cost (total, or per phase) | $ |
| Paper lot cost | $ / lot |
| Finished pad cost | $ / lot |
| Vertical build cost | $ / home or $ / sq ft |
| Soft costs (permits, engineering, fees) | $ or % |
| Sale price | $ / home |
| Earthwork cost (optional, for cut/fill $) | $ / m³ |

Defaults are Brent's real numbers for this development — no placeholder/demo numbers in the MVP.

## 5. Public data pulled automatically (verified 2026-11-11)

- **Terrain/LiDAR:** USGS 3DEP Puerto Rico LiDAR DEM — the 2023–2025 PR/USVI project delivers 1 m bare-earth DEM tiles (GeoTIFF); the 2018 post-Maria survey has a 0.5 m DEM. Free, open, via USGS / NOAA Digital Coast. This is the "remote LiDAR" in Jarred's video.
- **Parcel check:** CRIM Catastro Digital (catastro.crimpr.net) — parcel number, municipality, area. Caveat: CRIM is tax-record data, not the Property Registry; Brent's supplied plan wins any conflict.
- **Floodplain:** FEMA flood / PR advisory base flood elevation layers — lot flagged in/out, shown as an overlay.
- **Imagery:** satellite tiles draped over the terrain mesh.

## 6. Pipeline

1. Clip the DEM to the parcel + a buffer; build the terrain heightmap.
2. Georeference Brent's lot plan onto the terrain (control points from the plan + parcel corners; human-verified once, not auto-parsed in the MVP).
3. Convert lots/roads to polygons in one `project.json` (schema in §9).
4. Place the home model on each lot, oriented per plan, seated at pad elevation.
5. Scatter trees outside lots/roads; add roads and entrance from the plan.
6. Wire every number to the pro forma formulas in §7-F7. Nothing hard-coded.

## 7. Features (with acceptance)

- **F1 Terrain:** 3D terrain from the real DEM, satellite-draped, correct location and scale. *Acceptance: entrance and lot corners land where the plan says, checked against known points.*
- **F2 Lots:** every lot from the plan, clickable. Pop-up: lot #, area (m², sq ft, and cuerdas), elevation range, flood status, phase, assigned home + sale price. *Acceptance: lot count and areas match the plan.*
- **F3 Homes:** the supplied design on every lot, correct footprint and orientation.
- **F4 Views:** Aerial, Entrance, Street level, Orbit camera presets (Utilities view = utility lines from the plan, if supplied; otherwise the tab shows roads/drainage only and is labeled as such).
- **F5 Layers:** toggles for Trees, Cars (simple placed cars, optional), Streets & utilities, Homes, Flood overlay.
- **F6 Phases:** phase selector highlights that phase's lots; totals switch to per-phase.
- **F7 Money engine (Assumptions panel):** edit any §4D input → all figures recalc live.
  - Sales (phase) = homes × price
  - Costs (phase) = land share + (paper lot + pad + vertical) × homes + soft costs
  - Profit = sales − costs; Margin % = profit ÷ sales
  - Peak cash in = deepest cumulative negative when phases are spent in order (land + phase costs before that phase's sales, per the phase order Brent gives)
  - *Acceptance: every output reproduces Brent's spreadsheet/hand math for the same inputs, to the dollar.*
- **F8 Cut/fill:** per lot, pad elevation (plan value, or lot's mean terrain elevation) vs DEM grid → cut m³, fill m³, net; project totals; optional $ at the §4D earthwork rate. *Acceptance: totals are labeled estimates — 1 m DEM, not a survey.*
- **F9 Measure:** click two points → distance in ft/m.
- **F10 Share:** orbit screenshot export + one-page PDF summary (aerial image, phase table, headline profit/peak cash in) — the thing Brent can send a partner or buyer.

## 8. Stack (recommended, with reason)

- **Browser app, Three.js** — matches what Jarred's video shows (runs in a browser tab), opens from a link, no install for partners/buyers. Terrain via heightmap displacement; homes/trees instanced for performance.
- **Offline prep in Python + QGIS/GDAL** — DEM clipping, georeferencing, cut/fill cross-checks. Done once per project, by whoever sets the project up.
- **One `project.json` per development** — no database in the MVP.
- Not Blender/Unreal for the MVP: Brent's existing Blender/Unreal skill is for the home model and a later photoreal render pass, not the shareable tool.

## 9. Data model (project.json, sketch)

```json
{
  "project": {"name": "", "location": {"lat": 0, "lon": 0, "catastro": ""}},
  "terrain": {"dem_heightmap": "heightmap.png", "extent_m": [0, 0], "satellite": "sat.jpg"},
  "home_design": {"model": "home.glb", "footprint_m": [0, 0], "stories": 0},
  "lots": [{"id": "1", "phase": 1, "polygon": [[0,0]], "area_m2": 0, "pad_elev_m": null}],
  "roads": [{"polygon": [[0,0]]}],
  "assumptions": {"land_cost": 0, "paper_lot": 0, "pad": 0, "vertical": 0,
                  "soft_costs": 0, "sale_price": 0, "earthwork_per_m3": 0}
}
```

## 10. Build order

1. Terrain for the supplied location, satellite-draped, correct scale (F1)
2. Lot plan georeferenced; lots clickable with real data (F2)
3. Home model placed; view presets + layer toggles (F3–F5)
4. Money engine + phases, validated against Brent's own numbers (F6–F7)
5. Cut/fill + measure (F8–F9)
6. Screenshot + one-page summary export (F10)

Each step is demoable on its own; stop after any step and the tool is still useful.

## 11. Risks / unknowns (stated, not hidden)

- DEM vintage: LiDAR may predate recent grading on the site; pad elevations from Brent's plan override it.
- Georeferencing error is the #1 accuracy risk — mitigated by the human check in step 2 of the pipeline.
- Flood layers for PR include advisory data; flags are screening, not a determination.
- Jarred's actual stack is unknown and doesn't matter — this spec copies the *behavior* seen in the video, not his code.
- Utility data only exists if Brent's plan shows it.

## 12. Kickoff checklist — what to send

1. Location: address/pin + catastro number if you have it
2. Lot plan file (PDF / DWG / DXF / image) + phase order
3. Home design: 3D model if you have one, else plan + elevation PDFs and footprint size
4. The §4D money numbers, even rough — land, paper lot, pad, vertical, soft costs, sale price

With those four, build step 1–2 can start.
