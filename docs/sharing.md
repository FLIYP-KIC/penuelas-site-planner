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
