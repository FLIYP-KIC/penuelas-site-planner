# Utility layers

Started November 19, 2026 for step 3 of the [roadmap](roadmap.md) (issue #7). The goal is to put the sewer, storm drainage, water, electrical and easement networks on the map from the engineer's sheets, with sizes, slopes and inverts where the sheets print them.

## 1. Registering the utility sheets

Each utility plan repeats the lotification sheet's base plan. `scripts/register_utility_sheets.py` matches each sheet's line ends to sheet 3:

1. It finds the single shift most line ends agree on, the method step 2 used for the grading sheet.
2. It refines that fit with scale and rotation.

Sheet 3 is already tied to the survey (see the [registration review](sheet3-registration-review.md)), so any point on these sheets reaches the ground through it. One page point is 0.353 m on the ground. Results are in `scripts/data/utility-sheet-registration.json`, and `tests/test_register_utility_sheets.py` pins them.

| Sheet | Title | Scale against sheet 3 | Line ends matched | Fit | Matches cover |
|---|---|---:|---:|---:|---|
| 5 | Streets | 1.000000 | 1,578 | 0.04 pt, 1 cm | 75% × 88% of the sheet |
| 12 | Stormwater | 1.000000 | 1,479 | 0.09 pt, 3 cm | 75% × 88% |
| 17 | Sanitary sewer | 1.000008 | 1,040 | 0.15 pt, 5 cm | 75% × 88% |
| 18 | Potable water | 0.999349 | 100 | 0.16 pt, 6 cm | **34% × 54%** |
| 26 | Primary electrical | 0.999372 | 398 | 0.15 pt, 5 cm | 75% × 86% |
| 27 | Secondary electrical | 0.999370 | 619 | 0.15 pt, 5 cm | 75% × 86% |
| 30 | Electrical easements | 0.999370 | 616 | 0.15 pt, 5 cm | 75% × 86% |

- **The electrical and easement sheets are drawn 0.063% smaller than sheet 3**, about 0.6 pt (22 cm) across a sheet. A shift alone matched less than half as many points on them.
- **The water sheet's scale agrees with the electrical sheets', but its matches cover only part of the sheet**, because its base plan is sparser. Check its fit across the sheet before reading the water lines.
- The profile and detail sheets (13, 14 and 19) are not plan views and are not registered here.

These figures measure how well the drawings agree with each other. They are not field accuracy. The sheet 3 survey registration carries its own 4.6 cm document agreement, and no field check is available.

### Potable water fit and quantities (sheet 18)

Sheet 18 is PS102, *Plano de Distribución de Agua Potable*, dated February 2014. The 100 line ends used by the fit lie at x = 690.48–1541.04 pt and y = 483.84–1366.32 pt on the upright sheet. They cover part of the west section, with none in the east section across Avenida Valdivieso. A visual comparison with the March 2014 lotification sheet (3) also shows differences along the outside of the west section, including the north edge around lot 75. The 0.158 pt RMS measures agreement at the matched points. The fit supports a partial comparison with sheet 3, and the takeoff below uses sheet 18's own plan and scale.

`scripts/read_water_sheet.py` follows the 4-inch SDR-14 main along the streets serving lots 1–151, using the vector strokes in PS102 at its printed 1:1000 scale. Where a valve or tee interrupts a stroke, the trace connects the adjacent main ends. The local sheet coordinates and source stroke numbers are saved in `scripts/data/water-network.json`. The drawing shows:

| Scope | 4-inch main | Hydrants |
|---|---:|---:|
| Phase 2 west section | 1,781.9 m | 11 |
| Shared approach from the west/east tee to the PR-132 connection | 112.7 m | — |
| East section | Serves Phase 1 and the east lots outside the deal | 4 |
| Printed materials table for the whole sheet | 2,661.0 m | 13 |

The hydrant count uses the larger crossed-ring symbol in the legend. Fifteen such symbols are drawn across the two sections, two more than the printed total. The west takeoff uses the 11 identifiable west-side assemblies. The shared approach has its own quantity because both sections use it. Main lengths cover the street main centerline. Individual 1/2-inch copper service lines and the short hydrant stems are separate drawing features. These are quantities read from the February 2014 design.

## 2. Checking the existing sewer traces

Sheet 17 is PS101, Plano de Distribución Sanitaria, dated February 2014, with case numbers OGPe 2013-210390 and AAA-RS-13-57-0002. It has no text layer: every line and label is a vector shape.

- **Manholes** are filled rings about 9.1–9.4 pt across, each with a centre dot. There are **48 on the sheet**.
- **Thirteen smaller 7.4 pt rings** along PR-132 at the bottom of the sheet are a different symbol and are not counted.

Placed on the ground through the registration, **47 of the 48 manholes sit within 1.4 m of the existing sewer traces, with a median of 0.79 m.** The remaining one is at the PR-132 tie-in, 72 m away, where the traces stop short. The traces re-aligned in step 1 follow the drawn mains to about a metre. They do not carry the design data.

## 3. The sewer network from sheet 17

`scripts/read_sewer_sheet.py` reads the sheet into `scripts/data/sewer-network.json`, and `tests/test_read_sewer_sheet.py` pins the results.

**Labels.** The labels are drawn as pen strokes. Each character is stood upright and matched against templates averaged from this sheet (`scripts/data/sheet17-character-templates.json`). The characters were clustered by shape and each cluster was named by eye, as for sheets 3 and 4. Where labels overlap other linework on the drawing, they are left unread rather than guessed.

**Network.** A run is a straight line between two manholes that the heavy main linework covers for at least 85% of its length, with no other manhole on it. Sewer pipes run straight between manholes, so this finds the mains without tracing them.

**Pairing.** A printed length or slope belongs to a run only when that run is clearly the nearest one parallel to it. Each manhole's label block (number, top T and invert I) is paired with a manhole by distance and by how closely T matches the grading sheet's elevations nearby. All 31 paired blocks with grades nearby agree within 0.4 m.

| Result | Count |
|---|---:|
| Manholes | 48 |
| Runs (drawn main) | 48 (2,527 m) |
| Runs with a printed length | 47 |
| … within 0.5 m of the measured length | **45** |
| Runs with a printed slope | 44 |
| Manholes with T and I read | 26 |
| Manholes with their number read | 14 |

The **length check** confirms both the sheet alignment and the reading: the median difference between printed and measured length is 0.00 m. Three runs stand out:

- A printed 60.00 m against 60.98 m measured.
- A printed 57.00 m against 59.01 m measured. This number was printed without its "D=", so it may belong to something else.
- A 12.7 m link with no label. It closes a loop in the network and may be a drawing feature rather than a pipe.

The **slope check** compares each run's slope × length with the fall between the inverts at its two ends. It is possible for 15 runs:

| Result | Runs | Reading |
|---|---:|---|
| Consistent within 5 cm | 5 | The labels, pairing and inverts agree |
| Inverts fall 0.5–1.3 m more than the slope | 6 | Typical of a drop manhole, where the incoming pipe enters above the outlet. The engineer should confirm |
| Inverts fall less than the slope | 2 | Short by 5 cm and 21 cm |
| Printed slope implausible | 2 | Both print `S=.1924`, 19%, which would be a 13.9 m fall over 72.5 m. For one, the inverts give 0.0193, which suggests a missing zero (`.01924`). For the other they give 0.0291 |

## 4. The sewer layer on the map

In the survey-aligned view, **Sanitary routes** now draws the network read from sheet 17 in place of the earlier traces. The original layout keeps the inherited traces for comparison.

- **Runs** are 1.2 m ribbons between their manholes. They are **pink**, or **amber** when a run needs review: no length label, a printed length that differs from the drawn run, or a slope check that is not consistent. 13 runs are amber.
- **Manholes** are discs: **white** where the number or invert was read, **grey** where it was not (17).
- **The Data tab** has a **Sanitary sewer · sheet 17** section. It gives the summary and one row per run: the manholes at each end (by number, or by invert where the number is unread), printed and drawn length, slope and the review code, with flagged runs first.

The layer is the planned network as drawn, at the ground surface, not at pipe depth. `src/sewer.js` turns `scripts/data/sewer-network.json` into map features and table rows, and `tests/sewer.test.cjs` covers it.

## Limits

- Elevations and slopes are as printed on the February 2014 sheet. None is field verified.
- **Unread labels:** 22 manholes have no T or I read, and 34 have no number. Their labels overlap other linework.
- **Pipe diameter is not printed per run.** It belongs in the sheet's general notes or the profile sheets (19 onward), which are not read yet.
- Which invert a manhole's `I` refers to (inlet or outlet) is not stated on the plan. The drop manhole reading assumes it is the outlet.

## Next

1. Read the profile sheets for diameters and to confirm the drop manholes and the `.1924` labels.
2. Storm drainage (sheet 12), whose registration is as strong as the sewer sheet's.
3. Read the electrical (26 and 27) and easement (30) sheets. Carry the Phase 2 water takeoff into the site estimate.
