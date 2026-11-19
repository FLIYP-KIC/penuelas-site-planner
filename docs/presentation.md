# Presentation

Started November 19, 2026 for step 5 of the [roadmap](roadmap.md) (issue #9). The aim is to make the viewer easier to present to investors and partners on a laptop or projector without hiding where each figure comes from.

The owner agreed the split on November 19, 2026:

| Item | Where |
|---|---|
| 1. North-up plan view with a north arrow and scale bar | PR 16 |
| 3–4. Summary/PDF for the reviewed geometry, with step 4's financial outputs, and the Money panel at 375 px | Next PR |
| 2. Simpler layer navigation | anita6483, alongside step 3's remaining layers, which use the same panel files |
| Sewer run table scrolling sideways at 375 px | Step 3 |

## 1. North-up plan view

**Plan view** in the top bar shows the map from straight above at one scale everywhere, with north at the top. A key in the bottom right holds a north arrow and a scale bar. The bar is the longest 1, 2 or 5 × 10ⁿ m length that fits in 120 px (80 px on phones), labelled in metres and feet. It is redrawn as you zoom, so it stays true.

- **Moving around.** Drag to pan, and scroll or pinch to zoom. The map can't tilt or turn. Clicking a lot inspects it as before. Choosing a lot from the list centres the plan on it.
- **Leaving.** Aerial, Entrance, Street level and Orbit return to the 3D camera, as does pressing Plan view again. Elevation colours can be shown in plan view.
- **Saving.** Screenshot PNG and the survey-aligned Summary/PDF image, taken in plan view, include the north arrow, the scale bar and the note "North-up plan view · scale true for horizontal distances · document-based, not field verified".
- **Layout.** The key sits clear of the readout, the lot card, both panels and the Money tab's bottom bar at 320, 375, 768, 1024 and 1440 px, and in short windows such as 1024 × 560. On phones it is hidden under the full-width Money panel, which covers the map there anyway.

### Method

An orthographic camera looks straight down from 5,000 m above the orbit controls' target. Its visible height is what the 55° perspective camera sees at the target from the same distance, 2 × distance × tan 27.5°. Zooming therefore feels the same in both views, and lot numbers appear at the same zoom as before. Metres per pixel is that visible height divided by the view's height in CSS pixels.

An orthographic view draws every point straight down, so terrain height and vertical exaggeration don't move anything in plan. The scale holds across the whole view, not only at ground level.

The helpers are in `src/plan-view.js`; `src/viewer.js` switches the camera and controls.

### Source and accuracy

- **Direction.** The viewer frame (`src/data/meta.json`) is linear in longitude and latitude, with x east and z south, so up on screen is true north. Grid north in EPSG:32161, the coordinate system of the registered lots, differs by 0.094° at the site.
- **Scale.** North-south, the frame uses 110,681.14 m per degree, matching the WGS84 ellipsoid at the site's latitude. East-west, it uses 105,831.13 m per degree against the ellipsoid's 105,865.22, so east-west distances read 0.032% short: 3 cm per 100 m. This is smaller than the 5 cm registration of sheet 3 and far smaller than the 1 m imagery pixels. These figures were computed with pyproj.
- **Check against a printed dimension.** On sheet 3, lot 197 prints 13.50 × 27.00 m. Its recovered shape measures 13.515 m and 26.981 m in the plan view, under 2 cm from the print. The scale bar gives the same lengths to the millimetre.
- **What the plan shows.** It shows the same document-based geometry as the 3D view: lots from sheet 3 (March 2014) registered to the 2013 survey on sheet 2, conceptual homes, and traced streets. It is not a survey or staking plan, and nothing in it is field verified. The plan view changes no geometry, homes, earthwork or money figures.

### Tests

- `tests/plan-view.test.cjs` (18 tests) covers:
  - Scale-bar lengths and labels.
  - North-up orientation, for both the plan camera and the 3D camera the controls pan with.
  - The bar matching on-screen distances in both directions, with the key and the camera sharing one scale.
  - Height having no effect on plan position.
  - Fitting the parcel on wide and tall screens.
  - The image key.
- `tests/test_project.py` checks:
  - The 11 viewer scripts, with the helpers loaded before the viewer.
  - Plan view's pressed state.
  - That rendering and lot picking use the active camera.
