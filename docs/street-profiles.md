# House-to-street review for all 178 homes

November 26, 2026. In the private survey-aligned viewer, choose **Overview → Inspect a lot → House to street**. The map and section use the same three points. A is the front of the concept carport, B is the property boundary and C is the nearest point on the recovered street trace. **Printable lot sheet** adds space for a field crew to record readings. The street-profile button opens the original drawing for the selected frontage.

## Streets and drawing coverage

The Calle 4 pilot covered lots 53 and 54. Lots 51 and 55 complete that street. The 57 Calle 3 homes bring the subtotal to 61. Each of the other 117 homes also has a named street profile. Frontage follows the saved aligned home placement, including on corner lots.

| Frontage street | Homes | Street profile |
| --- | ---: | --- |
| Avenida Valdivieso | 25 | Sheet 6 · SI301 |
| Calle 1 | 17 | Sheet 7 · SI302 |
| Calle 2 | 12 | Sheet 7 · SI302 |
| Calle 3 | 57 | Sheet 7 · SI302 |
| Calle 4 | 4 | Sheet 7 · SI302 |
| Calle 5 | 15 | Sheet 8 · SI303 |
| Calle 6 | 6 | Sheet 8 · SI303 |
| Calle 7 | 15 | Sheet 8 · SI303 |
| Calle 8 | 2 | Sheet 8 · SI303 |
| Calle 11 | 17 | Sheet 9 · SI304 |
| Calle 12 | 8 | Sheet 9 · SI304 |
| **Total** | **178** | **11 frontage streets** |

## How to read a worksheet

- **Ground.** The brown line samples the USGS 3DEP 1 m terrain along A–B–C at intervals of up to 0.5 m. The catalog gives March 20, 2025 as the acquisition date.
- **Proposed lot surface.** The green line uses the same sheet 4 SI101 grading model as the whole-lot cut and fill, and ends at B. The shaded part between B and C needs a design grade through the road reserve. The model pad is the lot surface at the home centre. The finished carport slab requires a reading.
- **Street reference.** The table gives the published design-axis and historical ground elevations at the two stations bracketing the approach on its named street. The street drawings date from February 2014. Sheets 8 and 9 identify Phase 1 level revisions dated March 2, 2016. Historical ground at a junction is kept as printed on each named profile.
- **Distance to the street axis.** C is on the recovered street trace. Its perpendicular or endpoint offset from the profile axis is reported where the station can be estimated. At the turnaround on Calle 4, for example, lots 53 and 54 are more than 4 m from station 0+00. A street-axis level alone cannot establish the curb level at the driveway.
- **Field record.** Record the actual curb location, slab, property-line and curb elevations, horizontal run, benchmark, date and reviewer. USGS reports NAVD 88. The drawing datum and its relationship to the field benchmark still require confirmation. Driveway slopes remain open for all 178 homes.

## Station matching and the Calle 5 discrepancy

The source transcription associates 62 named station records with 47 distinct sheet 5 SI103 station dots. Intersecting streets can share a dot. The coordinates use unrotated PDF points registered through sheet 3 into the Puerto Rico survey grid (EPSG:32161). Street straights connect adjacent dots. Curves marked PC–PT use the incoming tangent and the printed endpoints. The generator compares each reconstructed length with the printed station interval. It then projects C onto the nearest segment of the home's own street and scales that distance to its printed interval. The drawing and registration limit the accuracy of these estimates. [Station coordinates, elevations and drawing references](../scripts/data/street-profile-sources.json)

**Lots 73, 74 and 75 on Calle 5.** From station 1+07.14 to 1+46.14, the drawing's dots are approximately 39.85 m apart in the survey grid. The printed stations imply 39.00 m. The worksheets show both published stations and their elevations, with a request to confirm the terminal station and tie-in. They withhold an individual station estimate. All other reconstructed spans agree with their printed intervals to within 0.13 m. There are 175 estimated stations and three unresolved matches. That comparison measures agreement between drawings and says nothing about field placement.

## Build and handoff

Run `python scripts/lot_profiles.py --check` to verify the sections against the original PDF, drawings, saved homes, earthwork and terrain. Run `python scripts/build.py` to embed the profiles in the private viewer. Automated tests cover the 178-lot roster, both turn directions on curves, interval discrepancies, drawing references and worksheet content.

Browser checks covered seven lots at widths from 375 to 1440 px and opened all four street-profile sheets. Four worksheets, including lots 53 and 73 with extra review notes, printed from the viewer on one landscape A4 page each. The full 178-page field packet was checked for lot order, source references and space for field readings on every page.

Anita’s sheet 30 easements and utility records for 178 lots are in PR 27, based on electrical PR 24. A local build combining the two feature branches opened the utility card, easement map and house-to-street worksheet for lots 53, 54, 187 and 188. The combined viewer has 15 scripts. When integrating these branches, reconcile the script counts in `tests/test_project.py` and `tests/validate-viewer.cjs` and retain the latter’s dynamically reported count. The combined build integrity and triangulation checks pass with that count. Recorded easement references, seven electrical endpoints and the Calle 4 drainage path remain open in the utility review. [Utility evidence (PR 27)](https://github.com/FLIYP-KIC/penuelas-site-planner/pull/27) · [Development roadmap](roadmap.md)
