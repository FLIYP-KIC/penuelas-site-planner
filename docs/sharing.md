# Sharing the Peñuelas site planner

## Two links

The private viewer is for people the owner approves by email. It contains the full planning model, the Money tab, lot economics, drawing sheets and source PDFs. Manage its viewer list in the private site's access settings. A forwarded URL still requires an approved sign-in. Keep the visitor list outside Git.

The public site is a separate build for anyone with its link. It uses the main viewer’s stylesheet, floating camera toolbar, Overview and Data panels, layer groups and lot cards. Aerial, Entrance, Street level, Orbit and north-up Plan view work with the public geography. The sheet drawer, adjustable plan overlay, PNG export, measurement tool and printable summary are generated locally from the public model. Satellite, shaded terrain and elevation use the reviewed public assets. Layers cover homes, lots, lot numbers, streets, the parcel, the park, play area, retention basin, sanitary sewer and storm drainage. Visitors can also see phase labels, survey controls and lot area agreement. Overview explains both phases, the drainage split and the permit review status. Data shows lot areas, grading, concept home placement, pipe lengths and structures, and the measured western potable-water quantities. The water drawing fits only part of the site, so its routes are not mapped.

The layout comes from sheet 3 registered to the 2013 survey, sewer from sheet 17, storm drainage from sheet 12 and western water quantities from sheet 18. Map geometry is approximate. The basemap uses USDA / USGS aerial imagery (Puerto Rico, 2018) exported at 1200 × 1400 pixels in WGS84 for the same extent as the terrain, from 66.7385° W to 66.7265° W and 18.0595° N to 18.0735° N. The reviewed image ships inside the public page. [USGS National Map imagery service](https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer)

## Release plan

1. Build the private viewer with `python scripts/build.py`. Publish its output only to the email-restricted site.
2. Build the public viewer with `python scripts/build_public.py` in a separate directory. Use an explicit list of geometry, engineering fields and assets. The public package excludes workbooks, prices, profits, loans, financial source data, original drawings and PDFs. Hiding controls in the full viewer would still send the underlying records.
3. Run the public content checks, verify all 178 lot IDs and inspect both views at 1440, 1024, 768 and 375 px. Check camera and basemap combinations, layer switches, lot selection and data tables before publication.
4. Publish the verified public package to its own site. Check public access there and verify the private site still uses its email list. Keep both published addresses stable when releasing updates. Use the normal feature-branch and PR workflow for changes.

The sites are hosted independently of the private GitHub repository and Anita's PC. In Sites, the owner can restrict the public site's audience again or remove a private viewer's access.

## Step 6 release candidate

Open the public build with `#lot=53&lang=es` to see lot 53 in Spanish. **Share this lot** copies the link with the current language. **Tour** frames the PR-132 entrance, the 27 Phase 1 homes and the 151 Phase 2 lots. **Show drainage routes** frames the basin route and both Phase 2 outfalls. The selected lot has a printable summary in the current language.

- Lot boundaries still use sheet 3 aligned to the 2013 survey. The public builder now takes the Kahlua outlines, saved positions and turns, and nearest-boundary clearances from `src/data/kahlua_homes.json`. The 3D asset contains the exterior mesh and materials. Blender metadata, interiors and drawings stay in the private build.
- The tour frames the southern end of the registered Avenida Valdivieso centreline for the entrance and each phase's registered lot extents for the two phase stops. Coordinates use viewer metres, X east and Z south. Camera framing and terrain seating are for presentation.
- The drainage toggle groups the pipe runs by sheet 12 outfalls 22, 23 and 24. The route to 22 is the basin route. Outfalls 23 and 24 are west and central. The legend carries the drawing and field-verification limits in English and Spanish.
- The release package is the standalone `work/public-site/index.html`. `python scripts/build_public.py --check` reproduces it byte for byte. `tests/test_public_viewer.py` checks the exact geometry field list and the exterior payload. It checks for private bids, schedules, financing, source drawings and invite identifiers.
- Local release checks used signed-out Chrome on an Apple M4 Mac mini at widths of 1440, 1024, 768 and 375 px, including touch emulation at 375 px. The link, language switch, browser history, clipboard, three stops, drainage legend, PNG export, print and invalid-link recovery were exercised. The north-up fallback was checked with WebGL disabled. The existing restricted viewer returned HTTP 401 for signed-out requests to its page and permit PDF routes.

The release still needs a physical phone and laptop pass and post-publish verification at the public address. This candidate uses the existing 2018 aerial imagery. Dated owner-approved ground photos can be added when available.
